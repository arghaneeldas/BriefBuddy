"""Deterministic, inspectable discovery and advisory review. Never infer consent."""

import hashlib
import json
import re
from datetime import UTC, datetime
from uuid import uuid4


def uid():
    return uuid4().hex


def now():
    return datetime.now(UTC).isoformat()


def digest(obj):
    return hashlib.sha256(
        json.dumps(
            obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def state_hash(p):
    return digest({k: v for k, v in p.items() if k != "ledger"})


def record(p, actor, action, details, key):
    p["version"] += 1
    row = {
        "version": p["version"],
        "actor": actor,
        "at": now(),
        "action": action,
        "details": details,
        "previous": p["ledger"][-1]["hash"] if p["ledger"] else "0" * 64,
        "state": state_hash(p),
        "key": key,
    }
    p["ledger"].append(dict(row, hash=digest(row)))


def verify(p):
    prev = "0" * 64
    for i, e in enumerate(p["ledger"], 1):
        if (
            e["previous"] != prev
            or e["version"] != i
            or digest({k: v for k, v in e.items() if k != "hash"}) != e["hash"]
        ):
            return False
        prev = e["hash"]
    return (
        bool(p["ledger"])
        and len(p["ledger"]) == p["version"]
        and p["ledger"][-1]["state"] == state_hash(p)
    )


DOMAINS = {
    "E-commerce": ("checkout", "Which payment methods should checkout support?"),
    "Booking": ("booking", "What happens when two people request the same slot?"),
    "SaaS": ("tenants", "Which teams must have separate workspaces?"),
    "Mobile application": (
        "offline",
        "What should work without an internet connection?",
    ),
    "Portfolio": ("publishing", "Who can publish or update portfolio items?"),
    "Enterprise": ("identity", "How should staff sign in?"),
    "Other": ("workflow", "What is the first task users should be able to finish?"),
}
BASE = {
    "users": "Who will use the product and what can each person do?",
    "success": "What measurable result will show that the project succeeded?",
    "privacy": "What personal information is needed and when must it be deleted?",
    "integration": "Which existing services must connect to the product?",
    "timeline": "When should the first usable version be ready?",
    "budget": "What spending limit and currency should guide the work?",
}
FOLLOW = {
    "checkout": (
        "refund",
        "How should paid orders be refunded?",
        r"card|upi|paypal|stripe",
    ),
    "offline": (
        "sync",
        "What if offline edits conflict when reconnecting?",
        r"yes|edit|write|create",
    ),
    "identity": (
        "sso",
        "Which identity provider should handle sign-in?",
        r"sso|single sign",
    ),
    "booking": (
        "expiry",
        "How long should an unpaid reservation last?",
        r"hold|reserve|lock",
    ),
}
VAGUE = r"\b(fast|soon|simple|cheap|easy|secure|maybe|unsure|tbd|unknown|scalable|quickly|user.friendly|not sure|don.t know)\b"


def vague(t):
    return bool(re.search(VAGUE, t, re.I))


def questions(p):
    answered = {a["topic"]: a["text"] for a in p["answers"]}
    topic, q = DOMAINS[p["domain"]]
    prompts = {"users": BASE["users"], topic: q, **BASE}
    if topic in FOLLOW:
        child, msg, pattern = FOLLOW[topic]
        if re.search(pattern, answered.get(topic, ""), re.I):
            prompts = {child: msg, **prompts}
    gaps = {}
    for r in p["requirements"]:
        if r["status"] in ("Unclear", "Contradictory"):
            gaps[r["id"]] = (
                "Please clarify “"
                + r["text"][:130]
                + "”. What exact behaviour or limit should we test?"
            )
        if r["status"] == "Confirmed" and r.get("topic"):
            prompts.pop(r["topic"], None)
    for k, msg in prompts.items():
        if k not in answered:
            gaps[k] = (
                msg
                if p["level"] == "Plain"
                else k.upper() + " · " + msg + " Specify constraints and edge cases."
            )
    return gaps


def add_req(p, t, source, quote, topic="", suggest=False):
    t = t.strip()
    if any(r["text"].casefold() == t.casefold() for r in p["requirements"]):
        return
    r = {
        "id": "R" + str(len(p["requirements"]) + 1),
        "text": t,
        "quote": quote,
        "source": source,
        "topic": topic,
        "status": "Suggested" if suggest or not vague(t) else "Unclear",
        "depends": [],
        "history": [],
    }

    def normalized(x):
        return re.sub(
            r"\b(not|never|must|should|shall|do|no)\b|[^a-z0-9]", "", x.lower()
        )

    for other in p["requirements"]:
        if normalized(t) == normalized(other["text"]) and bool(
            re.search(r"\b(no|never|not)\b", t, re.I)
        ) != bool(re.search(r"\b(no|never|not)\b", other["text"], re.I)):
            r["status"] = "Contradictory"
            r["conflict"] = other["id"]
    p["requirements"].append(r)


def impact(p, rid):
    seen = {rid}
    while True:
        new = seen | {
            r["id"] for r in p["requirements"] if seen.intersection(r["depends"])
        }
        if new == seen:
            return sorted(seen)
        seen = new


def quality(p):
    rows = []
    for r in p["requirements"]:
        if r["status"] in ("Rejected", "Deferred"):
            continue
        t = r["text"]
        criterion = (
            r.get("criterion")
            or "Given an authorised user and valid input, when the related workflow runs once, then verify: "
            + t
        )
        rows.append(
            {
                "id": r["id"],
                "criterion": criterion,
                "reviewed": bool(r.get("criterion")),
                "tests": [
                    "T-"
                    + r["id"]
                    + "-01 · Run the valid path and verify the outcome against “"
                    + criterion
                    + "”.",
                    "T-"
                    + r["id"]
                    + "-02 · Repeat with an unauthorised account. Expect access denied and zero protected writes.",
                ],
            }
        )
    return rows


def proposal(p):
    req = p["requirements"]
    facts = {a["topic"]: a["text"] + " [" + a["id"] + "]" for a in p["answers"]}
    confirmed = [r for r in req if r["status"] == "Confirmed"]

    def lines(seq):
        return "\n".join(seq) or "None recorded"

    def group(status):
        return lines(
            r["id"] + " · " + r["text"] + " [" + r["source"] + "]"
            for r in req
            if r["status"] == status
        )

    def fact(k):
        return facts.get(k, "Awaiting client input")

    guidance = {
        "E-commerce": "Use an idempotent checkout and reconcile payment callbacks before fulfilment.",
        "Booking": "Enforce slot uniqueness on the server and release expired holds.",
        "Mobile application": "Define local data expiry and conflict resolution for reconnects.",
        "Enterprise": "Map identity provider groups to least-privilege roles.",
        "SaaS": "Scope every query and unique index to a tenant.",
        "Portfolio": "Separate draft previews from public content.",
        "Other": "Validate input and enforce permissions on each write.",
    }
    return {
        "Executive summary": f"{p['name']} · {p['domain']} · {len(confirmed)} confirmed requirements, {len(questions(p))} open questions.",
        "Project overview": p["sources"][0]["text"][:800],
        "Objectives": fact("success"),
        "Target users": fact("users"),
        "Confirmed requirements": group("Confirmed"),
        "Unclear requirements": group("Unclear"),
        "Missing information": lines(questions(p).values()),
        "Contradictions": group("Contradictory"),
        "Technical recommendations": guidance[p["domain"]]
        + " Validate service boundaries and failure handling for "
        + fact("integration"),
        "Functional scope": group("Confirmed"),
        "Non-functional requirements": lines(
            r["text"]
            for r in confirmed
            if re.search(
                "latency|uptime|privacy|encrypt|seconds|availability", r["text"], re.I
            )
        ),
        "Architecture recommendations": "Evaluate a modular application with server-side access checks. Validate against "
        + p["domain"]
        + " constraints.",
        "Dependencies": lines(
            r["id"] + " requires " + ", ".join(r["depends"])
            for r in req
            if r["depends"]
        ),
        "Risks": lines("Unresolved · " + k for k in questions(p)),
        "Security and privacy": fact("privacy"),
        "Client responsibilities": "Resolve open questions and approve a version before delivery.",
        "Deliverables checklist": lines("[ ] " + r["text"] for r in confirmed),
        "Timeline": fact("timeline"),
        "Budget and cost assumptions": fact("budget"),
        "Acceptance criteria": lines(
            x["id"] + " · " + x["criterion"] for x in quality(p)
        ),
        "Definition of done": "All confirmed criteria pass, access checks pass, open conflicts resolved and sign-off recorded.",
        "Outstanding decisions": group("Suggested"),
        "Virtual Boardroom results": "Awaiting review",
        "Human approval status": "Pending",
    }
