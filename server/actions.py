from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .boardroom import review
from .engine import (
    DOMAINS,
    add_req,
    digest,
    impact,
    now,
    proposal,
    quality,
    questions,
    record,
    uid,
    vague,
    verify,
)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class Project(Input):
    name: str = Field(min_length=2, max_length=100)
    domain: str
    level: Literal["Plain", "Technical"] = "Plain"


class Action(Input):
    action: Literal[
        "ingest",
        "answer",
        "decision",
        "change",
        "criterion",
        "generate",
        "edit",
        "board",
        "approve",
        "invite",
        "revoke",
        "simulate",
        "analyse",
    ]
    key: str = Field(min_length=12, max_length=100)
    version: int = Field(ge=1)
    text: str = Field(default="", max_length=10000)
    target: str = Field(default="", max_length=150)
    status: str = Field(default="", max_length=60)
    filename: str = Field(default="", max_length=120)
    depends: list[str] = Field(default_factory=list, max_length=50)


def check(condition, msg, code=422):
    if not condition:
        raise HTTPException(code, msg)


def create(data, user):
    check(data.domain in DOMAINS, "Choose a supported domain.")
    p = dict(
        _id=uid(),
        **data.model_dump(),
        owner=user,
        access=[user],
        members={user: "Owner"},
        sources=[],
        answers=[],
        requirements=[],
        versions=[],
        draft={},
        edits={},
        boards=[],
        ledger=[],
        version=0,
        approval=None,
        changes=[],
        invites=[],
    )
    record(p, user, "create", data.name, uid())
    return p


def view(p, user):
    check(user in p["members"], "Project not found", 404)
    return {
        **{k: v for k, v in p.items() if k not in ("members", "invites")},
        "role": p["members"][user],
        "pendingInvites": [
            {
                "role": v["role"],
                "id": v.get("id", digest(v["hash"])),
                "expires": v.get("expires"),
            }
            for v in p["invites"]
            if not v.get("expires")
            or datetime.fromisoformat(v["expires"]) > datetime.now(UTC)
        ]
        if user == p["owner"]
        else [],
        "questions": questions(p),
        "quality": quality(p),
        "verified": verify(p),
    }


def apply(p, a, user, ai=None, board_run=review):
    role = p["members"].get(user)
    check(role, "Project not found", 404)
    check(verify(p), "Ledger integrity check failed. Writes paused.", 409)
    kind = a.action
    check(
        role == "Owner"
        or (role == "Client" and kind in ("answer", "decision", "approve")),
        "Role cannot do that",
        403,
    )
    signature = digest([user, a.model_dump()])
    for event in p["ledger"]:
        if event["key"] == a.key:
            check(
                event["details"].get("signature") == signature,
                "Retry key already used",
                409,
            )
            return False
    check(a.version == p["version"], "Project changed. Refresh and retry.", 409)
    t = a.text
    rid = a.target
    details = {"signature": signature, "target": rid, "status": a.status, "text": t}
    if kind in (
        "ingest",
        "answer",
        "edit",
        "change",
        "criterion",
        "simulate",
        "approve",
        "invite",
    ):
        check(len(t) >= 2, "Enter a meaningful value.")
    if kind in (
        "ingest",
        "answer",
        "decision",
        "change",
        "criterion",
        "analyse",
        "generate",
    ):
        if p["draft"]:
            p["versions"].append(
                {
                    "version": p["version"],
                    "sections": p["draft"],
                    "approval": p["approval"],
                }
            )
        p["draft"] = {}
        p["approval"] = None
    if kind == "ingest":
        check(
            not any(s["text"] == t for s in p["sources"]),
            "Conversation already recorded",
            409,
        )
        if a.filename:
            import re

            check(
                re.fullmatch(r"[\w .()-]+\.(?:txt|md)", a.filename, re.I)
                and not any(ord(c) < 32 and c not in "\t\n\r" for c in t),
                "Only plain text or Markdown is supported.",
            )
        sid = "S" + str(len(p["sources"]) + 1)
        p["sources"].append(
            {"id": sid, "text": t, "at": now(), "actor": user, "filename": a.filename}
        )
        import re

        for sentence in re.split(r"(?<=[.!?])\s+|\n+", t):
            if sentence.strip():
                add_req(p, sentence, sid, sentence.strip())
    elif kind == "analyse":
        check(ai is not None, "Analysis unavailable", 503)
        for x in ai:
            add_req(p, x.text, x.source, x.quote, suggest=True)
    elif kind == "answer":
        qs = questions(p)
        check(rid in qs, "Question no longer open", 409)
        check(not vague(t), "Please give a specific answer or leave this open.")
        sid = "A" + str(len(p["answers"]) + 1)
        p["answers"].append(
            {
                "id": sid,
                "topic": rid,
                "question": qs[rid],
                "text": t,
                "actor": user,
                "at": now(),
            }
        )
        if rid.startswith("R"):
            r = next(r for r in p["requirements"] if r["id"] == rid)
            r["history"].append({k: v for k, v in r.items() if k != "history"})
            r.pop("conflict", None)
            r.update(text=t, source=sid, quote=t, status="Suggested", criterion="")
        else:
            add_req(p, t, sid, t, topic=rid)
    elif kind in ("decision", "change", "criterion", "simulate"):
        byid = {r["id"]: r for r in p["requirements"]}
        check(rid in byid, "Unknown requirement")
        r = byid[rid]
        affected = impact(p, rid)
        if kind in ("simulate", "change"):
            check(
                all(i in byid and i not in affected for i in a.depends),
                "Unknown or cyclic dependency",
            )
        if kind == "simulate":
            return {
                "before": r["text"],
                "after": t,
                "added": sorted(set(a.depends) - set(r["depends"])),
                "removed": sorted(set(r["depends"]) - set(a.depends)),
                "affected": affected,
                "deliverables": [byid[i]["text"] for i in affected],
                "risk": "Cross-requirement review"
                if len(affected) > 1
                else "Local review",
                "timeline": "Re-estimate "
                + str(len(affected))
                + " item(s) before committing dates.",
                "reviewers": [
                    "Project Manager",
                    "Technical Architect",
                    "Quality Assurance Specialist",
                ],
            }
        r["history"].append({k: v for k, v in r.items() if k != "history"})
        if kind == "decision":
            check(a.status in ("Confirmed", "Rejected", "Deferred"), "Invalid decision")
            check(
                a.status != "Confirmed"
                or (not vague(r["text"]) and not r.get("conflict")),
                "Clarify first.",
            )
            if a.status == "Confirmed":
                check(
                    all(byid[i]["status"] == "Confirmed" for i in r["depends"]),
                    "Confirm dependencies first",
                )
            r.update(status=a.status, reviewer=user)
        elif kind == "criterion":
            check(len(t) >= 12 and not vague(t), "Enter a specific testable outcome.")
            r["criterion"] = t
        else:
            check(
                all(i in byid and i not in affected for i in a.depends),
                "Unknown or cyclic dependency",
            )
            p["changes"].append(
                {
                    "id": rid,
                    "before": r["text"],
                    "after": t,
                    "affected": affected,
                    "at": now(),
                    "actor": user,
                }
            )
            r.pop("conflict", None)
            r.update(
                text=t,
                status="Unclear" if vague(t) else "Suggested",
                depends=sorted(set(a.depends)),
                criterion="",
                editor=user,
            )
        if kind == "change" or (kind == "decision" and a.status != "Confirmed"):
            for i in affected:
                if i != rid and byid[i]["status"] == "Confirmed":
                    byid[i]["status"] = "Suggested"
    elif kind == "generate":
        check(p["sources"], "Add a conversation first.")
        p["draft"] = proposal(p)
        p["draft"].update(p["edits"])
    elif kind == "edit":
        check(rid in list(p["draft"])[:-2], "Select an editable section")
        p["versions"].append(
            {
                "version": p["version"],
                "sections": p["draft"].copy(),
                "approval": p["approval"],
            }
        )
        p["draft"][rid] = t
        if rid in (
            "Objectives",
            "Project overview",
            "Architecture recommendations",
            "Technical recommendations",
            "Client responsibilities",
            "Definition of done",
        ):
            p["edits"][rid] = t
        p["draft"]["Virtual Boardroom results"] = "Awaiting review"
        p["draft"]["Human approval status"] = "Pending"
        p["approval"] = None
    elif kind == "board":
        check(p["draft"] and not p["approval"], "Generate an unsigned proposal first.")
        board = board_run(p)
        p["boards"].append(board)
        p["draft"]["Virtual Boardroom results"] = board["verdict"] + " · " + board["id"]
    elif kind == "approve":
        check(
            p["draft"]
            and not p["approval"]
            and p["boards"]
            and p["boards"][-1]["id"] in p["draft"]["Virtual Boardroom results"],
            "Review this version first.",
            409,
        )
        check(
            not questions(p)
            and any(r["status"] == "Confirmed" for r in p["requirements"])
            and all(
                r["status"] in ("Confirmed", "Deferred", "Rejected")
                for r in p["requirements"]
            ),
            "Resolve questions and pending decisions first.",
        )
        check(
            all(x["reviewed"] for x in quality(p)), "Review acceptance criteria first."
        )
        p["approval"] = {
            "actor": user,
            "at": now(),
            "note": t,
            "version": p["version"] + 1,
        }
        p["draft"]["Human approval status"] = "Approved by " + user + " · " + t
    elif kind == "invite":
        check(a.status in ("Viewer", "Client"), "Invalid role")
        check(
            not any(v["hash"] == digest(t) for v in p["invites"]),
            "Code already issued",
            409,
        )
        p["invites"].append(
            {
                "id": uid(),
                "hash": digest(t),
                "role": a.status,
                "expires": (datetime.now(UTC) + timedelta(hours=24)).isoformat(),
            }
        )
        details.pop("text")
    elif kind == "revoke":
        invite = next(
            (v for v in p["invites"] if v.get("id", digest(v["hash"])) == rid), None
        )
        check(invite, "Invitation no longer available", 404)
        p["invites"].remove(invite)
    check(len(p["requirements"]) <= 200, "Split this project into smaller scopes.")
    record(p, user, kind, details, a.key)
    return True
