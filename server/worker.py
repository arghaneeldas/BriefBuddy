"""Run using arq server.worker.WorkerSettings. Only opaque job IDs enter Redis."""

import asyncio
import os

from arq.connections import RedisSettings

from .actions import Action, apply
from .assisted import assisted_review
from .boardroom import review
from .engine import verify
from .gateway import analyse
from .main import Mongo


def execute(jid):
    db = Mongo()
    try:
        jobs = db.db.jobs
        job = jobs.find_one({"_id": jid, "state": {"$in": ["queued", "running"]}})
        if not job:
            return
        p = db.get("projects", job["project"])
        a = Action.model_validate(job["action"])
        if not p or not verify(p) or p["owner"] != job["user"]:
            raise ValueError()
        if any(
            e["key"] == a.key and e["actor"] == job["user"] and e["action"] == a.action
            for e in p["ledger"]
        ):
            jobs.update_one({"_id": jid}, {"$set": {"state": "complete"}})
            return
        if p["version"] != a.version:
            raise ValueError()
        jobs.update_one({"_id": jid}, {"$set": {"state": "running"}})

        def checkpoint(event):
            jobs.update_one({"_id": jid}, {"$push": {"events": event}})

        previous = {
            e["role"]: e["data"]
            for e in job["events"]
            if e["stage"] == "Independent review"
        }
        ai = analyse(p) if a.action == "analyse" else None

        def board_run(data):
            if a.status == "synthetic":
                return assisted_review(data, checkpoint, job["events"])
            return review(data, checkpoint, previous)

        apply(p, a, job["user"], ai, board_run)
        if not db.save(p, a.version):
            raise ValueError()
        jobs.update_one({"_id": jid}, {"$set": {"state": "complete"}})
    except Exception:
        db.db.jobs.update_one(
            {"_id": jid, "state": {"$ne": "complete"}}, {"$set": {"state": "failed"}}
        )
        raise RuntimeError(
            "Job failed. Review current project version and retry."
        ) from None
    finally:
        db.close()


async def process(ctx, jid):
    await asyncio.to_thread(execute, jid)


class WorkerSettings:
    functions = [process]
    redis_settings = RedisSettings.from_dsn(os.environ["REDIS_URL"])
    job_timeout = 330
    keep_result = 0
