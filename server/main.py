import asyncio
import hashlib
import hmac
import os
import secrets
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response, WebSocket
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .actions import Action, Field, Input, Project, apply, check, create, view
from .engine import DOMAINS, digest, record, uid, verify
from .gateway import analyse
from .reports import render


class Mongo:
    def __init__(self):
        from pymongo import MongoClient

        self.client = MongoClient(
            os.environ["MONGODB_URI"], serverSelectionTimeoutMS=4000, tz_aware=True
        )
        self.db = self.client.briefbuddy
        self.db.sessions.create_index("expires", expireAfterSeconds=0)
        self.db.jobs.create_index("expires", expireAfterSeconds=0)
        self.db.projects.create_index("owner")
        self.db.projects.create_index("invites.hash")
        self.db.projects.create_index("access")

    def get(self, table, key):
        return self.db[table].find_one({"_id": key})

    def add(self, table, obj):
        from pymongo.errors import DuplicateKeyError

        try:
            self.db[table].insert_one(obj)
        except DuplicateKeyError:
            raise HTTPException(409, "Already exists")

    def save(self, p, version):
        return self.db.projects.replace_one(
            {"_id": p["_id"], "version": version}, p
        ).matched_count

    def list(self, user):
        return list(
            self.db.projects.find(
                {"access": user},
                {
                    "name": 1,
                    "domain": 1,
                    "version": 1,
                    "requirements.status": 1,
                    "approval.version": 1,
                    "draft.Human approval status": 1,
                },
            )
        )

    def remove(self, key):
        self.db.sessions.delete_one({"_id": key})

    def close(self):
        self.client.close()


def summary(p):
    rows = p["requirements"]
    return {
        **{k: p[k] for k in ("_id", "name", "domain", "version")},
        "total": len(rows),
        "confirmed": sum(r["status"] == "Confirmed" for r in rows),
        "stage": "Approved"
        if p.get("approval")
        else "Draft"
        if p.get("draft")
        else "Discovery",
    }


class Auth(Input):
    email: str = Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$", max_length=190)
    password: str = Field(min_length=10, max_length=128)


class Join(Input):
    project: str = Field(min_length=32, max_length=32)
    token: str = Field(min_length=30, max_length=100)


def password(s, salt):
    return hashlib.scrypt(
        s.encode(), salt=bytes.fromhex(salt), n=2**15, r=8, p=1, maxmem=64000000
    ).hex()


def build(db=None):
    @asynccontextmanager
    async def lifespan(app):
        nonlocal db
        if db is None:
            db = Mongo()
        yield
        db.close()

    api = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)
    origin = os.getenv("APP_ORIGIN", "http://localhost:8000")

    @api.exception_handler(RequestValidationError)
    async def invalid(req, err):
        return JSONResponse(
            {"detail": "Check the submitted fields and their lengths."}, 422
        )

    attempts = {}

    @api.middleware("http")
    async def guard(req: Request, call_next):
        if req.method != "GET" and (
            req.headers.get("origin") != origin
            or req.headers.get("content-type", "").split(";")[0] != "application/json"
        ):
            return JSONResponse(
                {"detail": "Use the configured application origin."}, 403
            )
        if req.url.path.startswith("/api/auth/"):
            ip = req.client.host if req.client else "unknown"
            cutoff = time.monotonic() - 60
            attempts[ip] = [ts for ts in attempts.get(ip, []) if ts > cutoff]
            if len(attempts[ip]) >= 12:
                return JSONResponse(
                    {"detail": "Too many attempts. Wait a minute."}, 429
                )
            attempts[ip].append(time.monotonic())
            if len(attempts) > 4096:
                for k in list(attempts):
                    if attempts[k][-1] < cutoff:
                        attempts.pop(k)
        if req.method == "POST":
            size = req.headers.get("content-length", "")
            if not size.isdigit() or len(size) > 6 or int(size) > 65536:
                return JSONResponse(
                    {"detail": "Send a body of at most 64 KiB with a content length."},
                    413,
                )
            if len(await req.body()) > 65536:
                return JSONResponse({"detail": "Request too large"}, 413)
        response = await call_next(req)
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
            }
        )
        return response

    def identity(cookie):
        session = db.get("sessions", digest(cookie or ""))
        check(
            session and session["expires"] > datetime.now(UTC),
            "Sign in to continue",
            401,
        )
        return session["user"]

    def actor(request: Request):
        return identity(request.cookies.get("bb"))

    def load(pid, user):
        p = db.get("projects", pid)
        check(p and user in p["members"], "Project not found", 404)
        return p

    def save(p, v):
        import json

        check(
            len(json.dumps(p).encode()) < 12000000,
            "Project storage limit reached.",
            413,
        )
        check(db.save(p, v), "Project changed. Refresh before saving.", 409)

    @api.post("/api/projects/{pid}/jobs")
    async def enqueue(pid: str, a: Action, user=Depends(actor)):
        check(os.getenv("REDIS_URL"), "Queue not configured", 503)
        p = await asyncio.to_thread(load, pid, user)
        check(
            p["owner"] == user and verify(p) and a.version == p["version"],
            "Refresh or check permissions",
            403,
        )
        check(
            (a.action == "board" and p["draft"] and not p["approval"])
            or (
                a.action == "analyse"
                and a.status == "synthetic"
                and p["sources"]
                and os.getenv("BB_SYNTHETIC_AI") == "enabled"
            ),
            "Invalid job",
        )
        from arq import create_pool
        from arq.connections import RedisSettings

        jid = digest([pid, user, a.key])
        job = {
            "_id": jid,
            "project": pid,
            "user": user,
            "action": a.model_dump(),
            "events": [],
            "state": "queued",
            "expires": datetime.now(UTC) + timedelta(hours=24),
        }
        old = await asyncio.to_thread(db.get, "jobs", jid)
        if old:
            check(old["action"] == job["action"], "Conflicting job", 409)
            return {"job": jid}
        await asyncio.to_thread(db.add, "jobs", job)
        try:
            pool = await create_pool(RedisSettings.from_dsn(os.environ["REDIS_URL"]))
            try:
                await pool.enqueue_job("process", jid, _job_id=jid)
            finally:
                await pool.aclose()
        except Exception:
            await asyncio.to_thread(
                db.db.jobs.update_one,
                {"_id": jid, "state": "queued"},
                {"$set": {"state": "failed"}},
            )
            raise HTTPException(
                503, "Queue unavailable. Check project state before retrying."
            )
        return {"job": jid}

    @api.get("/api/projects/{pid}/jobs/{jid}")
    def status(pid: str, jid: str, user=Depends(actor)):
        load(pid, user)
        job = db.get("jobs", jid)
        check(
            job and job["project"] == pid and job["user"] == user, "Job not found", 404
        )
        return {"state": job["state"], "events": job["events"]}

    @api.post("/api/auth/{mode}")
    def auth(mode: str, a: Auth, response: Response):
        email = a.email.casefold()
        check(mode in ("register", "login"), "Invalid action")
        u = db.get("users", email)
        salt = u["salt"] if u else secrets.token_hex(16)
        hashed = password(a.password, salt)
        if mode == "register":
            check(not u, "Account unavailable", 409)
            u = {"_id": email, "id": uid(), "salt": salt, "hash": hashed}
            db.add("users", u)
        check(u and hmac.compare_digest(hashed, u["hash"]), "Invalid credentials", 401)
        cookie = secrets.token_urlsafe(32)
        db.add(
            "sessions",
            {
                "_id": digest(cookie),
                "user": u["id"],
                "expires": datetime.now(UTC) + timedelta(hours=8),
            },
        )
        response.set_cookie(
            "bb",
            cookie,
            httponly=True,
            secure=origin.startswith("https:"),
            samesite="strict",
            max_age=28800,
        )
        return {"user": u["id"]}

    @api.post("/api/logout")
    def logout(req: Request, response: Response):
        db.remove(digest(req.cookies.get("bb", "")))
        response.delete_cookie("bb")
        return {}

    @api.get("/api/projects")
    def projects(user=Depends(actor)):
        return {
            "user": user,
            "projects": [summary(p) for p in db.list(user)],
            "domains": list(DOMAINS),
            "queue": bool(os.getenv("REDIS_URL")),
            "ai": os.getenv("BB_SYNTHETIC_AI") == "enabled"
            and bool(os.getenv("GEMINI_API_KEY")),
        }

    @api.post("/api/projects")
    def start(data: Project, user=Depends(actor)):
        p = create(data, user)
        db.add("projects", p)
        return view(p, user)

    @api.post("/api/join")
    def join(data: Join, user=Depends(actor)):
        p = db.get("projects", data.project)
        check(p and verify(p) and user not in p["members"], "Invalid invitation", 404)
        invite = next(
            (
                x
                for x in p["invites"]
                if hmac.compare_digest(x["hash"], digest(data.token))
            ),
            None,
        )
        check(
            invite
            and (
                not invite.get("expires")
                or datetime.fromisoformat(invite["expires"]) > datetime.now(UTC)
            ),
            "Invalid or expired invitation",
            404,
        )
        v = p["version"]
        p["invites"].remove(invite)
        p["members"][user] = invite["role"]
        p["access"].append(user)
        record(p, user, "join", invite["role"], uid())
        save(p, v)
        return view(p, user)

    @api.get("/api/projects/{pid}")
    def read(pid: str, user=Depends(actor)):
        return view(load(pid, user), user)

    @api.post("/api/projects/{pid}")
    def run(pid: str, a: Action, user=Depends(actor)):
        p = load(pid, user)
        ai = None
        if a.action == "analyse":
            check(
                p["owner"] == user
                and a.status == "synthetic"
                and p["sources"]
                and verify(p)
                and p["version"] == a.version,
                "Only owners can analyse confirmed synthetic examples.",
                403,
            )
            try:
                ai = analyse(p)
            except Exception:
                raise HTTPException(
                    503,
                    "Gemini disabled, unavailable or returned invalid evidence. No changes saved.",
                )
        if a.action == "invite":
            check(len(a.text) >= 30, "Use a secure random token.")
        check(
            a.action != "board" or a.status != "synthetic",
            "Assisted review requires a configured worker.",
            503,
        )
        result = apply(p, a, user, ai)
        if isinstance(result, dict):
            return result
        if result:
            save(p, a.version)
        return view(p, user)

    @api.get("/api/projects/{pid}/pdf")
    def pdf(pid: str, board: bool = False, user=Depends(actor)):
        p = load(pid, user)
        check(p["draft"] and verify(p), "Generate a valid proposal first", 409)
        check(not board or p["boards"], "Run a board review first.", 409)
        prefix = "Boardroom" if board else "BriefBuddy"
        return Response(
            render(p, board),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={prefix}-v{p['version']}.pdf"
            },
        )

    @api.websocket("/api/projects/{pid}/events")
    async def events(ws: WebSocket, pid: str):
        if ws.headers.get("origin") != origin:
            return await ws.close(code=1008)
        try:
            user = await asyncio.to_thread(identity, ws.cookies.get("bb"))
            await asyncio.to_thread(load, pid, user)
            await ws.accept()
            v = 0
            while True:
                user = await asyncio.to_thread(identity, ws.cookies.get("bb"))
                p = await asyncio.to_thread(load, pid, user)
                if os.getenv("REDIS_URL") and user == p["owner"]:
                    job = await asyncio.to_thread(
                        db.db.jobs.find_one,
                        {"project": pid, "user": user},
                        sort=[("expires", -1)],
                    )
                    if job and job["state"] in ("running", "queued"):
                        await ws.send_json(
                            {
                                "job": job["_id"],
                                "progress": len(job["events"]),
                                "state": job["state"],
                            }
                        )
                if p["version"] != v:
                    v = p["version"]
                    await ws.send_json(
                        {"version": v, "action": p["ledger"][-1]["action"]}
                    )
                try:
                    await asyncio.wait_for(ws.receive_text(), timeout=2)
                except TimeoutError:
                    pass
        except HTTPException:
            await ws.close(code=1008)
        except Exception:
            return

    dist = Path(__file__).resolve().parents[1] / "web/dist"
    if dist.is_dir():
        api.mount("/", StaticFiles(directory=dist, html=True))
    return api


app = build()
