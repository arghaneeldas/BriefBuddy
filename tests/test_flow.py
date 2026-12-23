"""Exercise the real ASGI routes with isolated in-memory test storage."""

import asyncio
import json
import os
import unittest
from copy import deepcopy
from uuid import uuid4

from server.engine import verify
from server.gateway import Candidate, audit
from server.main import build


class Memory:
    def __init__(self):
        self.tables = {"users": {}, "projects": {}, "sessions": {}}

    def add(self, t, obj):
        self.tables[t][obj["_id"]] = deepcopy(obj)

    def get(self, t, k):
        return deepcopy(self.tables[t].get(k))

    def save(self, p, v):
        if self.get("projects", p["_id"])["version"] != v:
            return False
        self.add("projects", p)
        return True

    def remove(self, k):
        self.tables["sessions"].pop(k, None)

    def list(self, u):
        return [
            deepcopy(p) for p in self.tables["projects"].values() if u in p["access"]
        ]


class Client:
    def __init__(self, app):
        self.app = app
        self.cookie = ""

    async def send(self, path, data=None, code=200, origin=None):
        headers = [
            (
                b"origin",
                (origin or os.getenv("APP_ORIGIN", "http://localhost:8000")).encode(),
            ),
            (b"content-type", b"application/json"),
            (b"cookie", self.cookie.encode()),
        ]
        headers.append(
            (b"content-length", str(len(json.dumps(data or {}).encode())).encode())
        )
        path, _, query = path.partition("?")
        scope = {
            "type": "http",
            "method": "GET" if data is None else "POST",
            "path": "/api/" + path,
            "headers": headers,
            "query_string": query.encode(),
            "scheme": "http",
            "http_version": "1.1",
            "server": ("localhost", 8000),
            "client": ("test", 1),
            "root_path": "",
        }
        output = []
        sent = False

        async def receive():
            nonlocal sent
            if sent:
                await asyncio.Event().wait()
            sent = True
            return {
                "type": "http.request",
                "body": json.dumps(data).encode() if data else b"{}",
            }

        async def emit(m):
            output.append(m)

        await self.app(scope, receive, emit)
        head = output[0]
        raw = b"".join(m["body"] for m in output[1:])
        assert head["status"] == code, (path, head["status"], raw[:180])
        for k, v in head["headers"]:
            if k == b"set-cookie":
                self.cookie = v.decode().split(";")[0]
        return raw if raw.startswith(b"%PDF") else json.loads(raw)


class Flow(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        async def pulse():
            while True:
                await asyncio.sleep(0.003)

        self.pulse = asyncio.create_task(pulse())
        self.db = Memory()
        app = build(self.db)
        self.c = Client(app)
        self.other = Client(app)
        self.creds = {"email": "owner@example.test", "password": "synthetic pass 123"}
        await self.c.send("auth/register", self.creds)
        self.p = await self.c.send(
            "projects", {"name": "Studio booking", "domain": "Booking"}
        )
        self.url = "projects/" + self.p["_id"]

    async def act(self, kind, code=200, **kw):
        payload = dict(action=kind, key=uuid4().hex, version=self.p["version"], **kw)
        value = await self.c.send(self.url, payload, code)
        if code == 200 and kind != "simulate":
            self.p = value
        return value

    async def test_full_signoff_and_pdf(self):
        await self.act(
            "ingest", text="Customers can book appointments. Pages should be fast."
        )
        await self.act("approve", 409, text="No review")
        answers = {
            "R2": "Pages load within 2 seconds",
            "users": "Customers book, staff can reschedule",
            "booking": "Hold the slot for the first customer",
            "expiry": "Release after 10 minutes",
            "success": "95 of 100 booking attempts succeed",
            "privacy": "Delete emails after 30 days",
            "integration": "Use calendar API",
            "timeline": "30 September",
            "budget": "INR 25000",
        }
        while self.p["questions"]:
            q = next(iter(self.p["questions"]))
            await self.act("answer", target=q, text=answers.pop(q))
        self.assertFalse(answers)
        for r in self.p["requirements"]:
            await self.act("decision", target=r["id"], status="Confirmed")
            await self.act(
                "criterion", target=r["id"], text="Verify one instance of " + r["text"]
            )
        await self.act("generate")
        self.assertEqual(len(self.p["draft"]), 24)
        await self.act("board")
        self.assertEqual(len(self.p["boards"][0]["reviews"]), 7)
        self.assertIsNone(self.p["approval"])
        await self.act("approve", text="Evidence reviewed")
        self.assertTrue(self.p["verified"])
        pdf = await self.c.send(self.url + "/pdf")
        self.assertTrue(pdf.startswith(b"%PDF"))
        if os.getenv("TEST_PDF"):
            with open(os.environ["TEST_PDF"], "wb") as f:
                f.write(pdf)
        await self.act("edit", target="Objectives", text="Keep 98 percent success")
        self.assertIsNone(self.p["approval"])
        self.assertIsNotNone(self.p["versions"][-1]["approval"])
        await self.act("approve", 409, text="Stale signoff")

    async def test_access(self):
        await self.other.send(self.url, None, 401)
        await self.other.send(
            "auth/register", dict(self.creds, email="visitor@example.test")
        )
        await self.other.send(self.url, None, 404)
        await self.other.send(self.url + "/pdf", None, 404)
        await self.c.send("projects", {}, 403, "https://evil.invalid")
        token = uuid4().hex
        await self.act("invite", text=token, status="Viewer")
        joined = await self.other.send(
            "join", {"project": self.p["_id"], "token": token}
        )
        self.assertEqual(joined["role"], "Viewer")
        self.assertNotIn(token, json.dumps(joined))
        await self.other.send(
            self.url,
            {
                "action": "ingest",
                "key": uuid4().hex,
                "text": "private",
                "version": joined["version"],
            },
            403,
        )
        await self.c.send("logout", {})
        await self.c.send("projects", None, 401)
        await self.c.send(
            "auth/login", dict(self.creds, password="incorrect password"), 401
        )
        await self.c.send("auth/login", self.creds)
        self.assertEqual(len((await self.c.send("projects"))["projects"]), 1)

    async def test_idempotency_and_tamper(self):
        data = {
            "action": "ingest",
            "key": uuid4().hex,
            "text": "Allow booking.",
            "version": 1,
        }
        p = await self.c.send(self.url, data)
        self.assertEqual(p, await self.c.send(self.url, data))
        await self.c.send(self.url, dict(data, text="Different content"), 409)
        await self.c.send(self.url, dict(data, key=uuid4().hex), 409)
        raw = self.db.tables["projects"][p["_id"]]
        raw["sources"][0]["text"] = "altered"
        self.assertFalse(verify(raw))
        await self.c.send(self.url, data, 409)

    async def test_dependency_cycle_and_preview(self):
        await self.act(
            "ingest", text="Create orders. Process payments. Issue receipts."
        )
        await self.act("change", target="R2", text="Process payments", depends=["R1"])
        await self.act("change", target="R3", text="Issue receipts", depends=["R2"])
        sim = await self.act("simulate", target="R1", text="Edit orders")
        self.assertEqual(sim["affected"], ["R1", "R2", "R3"])
        await self.act("change", 422, target="R1", text="Create orders", depends=["R3"])
        await self.act("answer", 422, target="budget", text="not sure")

    async def test_unsupported_evidence(self):
        with self.assertRaises(ValueError):
            audit(
                {
                    "sources": {"S1": "Book a room"},
                    "items": [Candidate(source="S1", text="Pay now", quote="pay now")],
                }
            )

    async def test_shop(self):
        self.p = await self.c.send(
            "projects", {"name": "Orchard market", "domain": "E-commerce"}
        )
        self.url = "projects/" + self.p["_id"]
        await self.act(
            "ingest", text="Customers can browse products. Checkout must be fast."
        )
        await self.act("ingest", 422, text="invalid", filename="notes.exe")
        await self.act(
            "ingest",
            text="Allow guest orders. Do not allow guest orders.",
            filename="scope.md",
        )
        self.assertEqual(self.p["requirements"][3]["status"], "Contradictory")
        await self.act("decision", target="R3", status="Rejected")
        answers = {
            "R2": "Checkout responds in under 2 seconds",
            "R4": "Require sign-in for all orders",
            "users": "Shoppers browse and staff manage listings",
            "checkout": "Card via Stripe",
            "refund": "Refund to original payment method within 7 days",
            "success": "95 percent checkout completion",
            "privacy": "Remove inactive accounts after 180 days",
            "integration": "Stripe payment API",
            "timeline": "Release in 12 weeks",
            "budget": "INR 80000",
        }
        while self.p["questions"]:
            k = next(iter(self.p["questions"]))
            await self.act("answer", target=k, text=answers.pop(k))
        self.assertFalse(answers)
        await self.act("generate")
        await self.act("board")
        self.assertEqual(self.p["boards"][-1]["verdict"], "Revise")
        await self.act(
            "edit", target="Objectives", text="Reach 95 percent checkout completion"
        )
        await self.act(
            "simulate",
            target="R2",
            text="Complete checkout within 1 second",
            depends=["R1"],
        )
        await self.act(
            "change",
            target="R2",
            text="Complete checkout within 1 second",
            depends=["R1"],
        )
        for r in self.p["requirements"]:
            if r["status"] == "Rejected":
                continue
            await self.act("decision", target=r["id"], status="Confirmed")
            await self.act(
                "criterion",
                target=r["id"],
                text="Verify the following in one purchase flow: " + r["text"],
            )
        await self.act("generate")
        await self.act("board")
        b = self.p["boards"][-1]
        self.assertEqual(len(b["events"]), 29)
        self.assertEqual(b["verdict"], "Ready for human review")
        await self.act("approve", text="Synthetic demo reviewed")
        self.assertTrue(self.p["verified"])
        for suffix in ("", "?board=true"):
            pdf = await self.c.send(self.url + "/pdf" + suffix)
            self.assertTrue(pdf.startswith(b"%PDF"))
            if os.getenv("TEST_PDF"):
                with open(
                    "/tmp/shop" + ("board" if suffix else "") + ".pdf", "wb"
                ) as f:
                    f.write(pdf)

    async def test_limits_and_validation(self):
        await self.c.send(
            "projects", {"name": "Demo", "domain": "Booking", "owner": "fake"}, 422
        )
        await self.c.send(self.url, {"text": "a" * 67000}, 413)
        for _ in range(11):
            await self.c.send("auth/login", {}, 422)
        await self.c.send("auth/login", {}, 429)

    async def test_ledger_change_and_invalid_provenance(self):
        await self.act("ingest", text="The portal must be fast.")
        await self.act("decision", target="R1", status="Deferred")
        await self.act("decision", 422, target="R1", status="Confirmed")
        raw = self.db.tables["projects"][self.p["_id"]]
        raw["ledger"][0]["actor"] = "another user"
        self.assertFalse(verify(raw))

    async def test_ai_disabled_and_queue_offline(self):
        from unittest.mock import patch

        with patch.dict(os.environ, {"REDIS_URL": "", "BB_SYNTHETIC_AI": ""}):
            await self.act("ingest", text="Users can log in.")
            await self.act("analyse", 503, status="synthetic")
            await self.c.send(
                self.url + "/jobs",
                {"action": "board", "key": uuid4().hex, "version": self.p["version"]},
                503,
            )

    async def test_board_citations(self):
        from pydantic import ValidationError

        from server.assisted import Observation, validate

        item = Observation(
            source="S1",
            quote="Pay by card",
            observation="Confirm card support",
            challenge="Check refunds",
        )
        self.assertEqual(validate(item, {"S1": "Pay by card."})["source"], "S1")
        with self.assertRaises(ValueError):
            validate(item, {"S1": "Pay cash."})
        with self.assertRaises(ValidationError):
            Observation.model_validate({**item.model_dump(), "approval": "Approved"})
        await self.act("board", 503, status="synthetic")

    async def test_dashboard_summary(self):
        await self.act("ingest", text="Sell apples. Offer gift cards.")
        await self.act("decision", target="R1", status="Confirmed")
        listing = (await self.c.send("projects"))["projects"][0]
        self.assertEqual(
            (listing["stage"], listing["confirmed"], listing["total"]),
            ("Discovery", 1, 2),
        )
        self.assertNotIn("sources", listing)
        self.assertNotIn("ledger", listing)
        await self.act("generate")
        self.assertEqual(
            (await self.c.send("projects"))["projects"][0]["stage"], "Draft"
        )

    async def test_revoke_and_invite_privacy(self):
        await self.other.send(
            "auth/register", dict(self.creds, email="read@example.test")
        )
        code = uuid4().hex
        await self.act("invite", text=code, status="Client")
        first = self.p["pendingInvites"][0]["id"]
        await self.act("revoke", target=first)
        self.assertEqual(self.p["pendingInvites"], [])
        await self.other.send("join", {"project": self.p["_id"], "token": code}, 404)
        code = uuid4().hex
        await self.act("invite", text=code, status="Viewer")
        await self.act("invite", text=uuid4().hex, status="Client")
        target = self.p["pendingInvites"][-1]["id"]
        joined = await self.other.send(
            "join", {"project": self.p["_id"], "token": code}
        )
        self.assertEqual(joined["pendingInvites"], [])
        await self.other.send(
            self.url,
            {
                "action": "revoke",
                "key": uuid4().hex,
                "target": target,
                "version": joined["version"],
            },
            403,
        )

    async def test_expired_invite(self):
        from datetime import UTC, datetime, timedelta
        from unittest.mock import patch

        await self.other.send(
            "auth/register", dict(self.creds, email="late@example.test")
        )
        code = uuid4().hex
        with patch("server.actions.datetime") as clock:
            clock.now.return_value = datetime.now(UTC) - timedelta(days=2)
            clock.fromisoformat.side_effect = datetime.fromisoformat
            await self.act("invite", text=code, status="Viewer")
        await self.other.send("join", {"project": self.p["_id"], "token": code}, 404)
