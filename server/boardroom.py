"""Review a versioned, detached snapshot. Stakeholders never mutate project data."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from .engine import BASE, digest, now, quality, questions, uid

ROLES = {
    "Project Manager": ("timeline", "success"),
    "Technical Architect": ("integration", "tenants", "sync", "identity"),
    "Business and Financial Analyst": ("budget", "success"),
    "Security and Privacy Specialist": ("privacy", "identity"),
    "Quality Assurance Specialist": ("success",),
    "UX and End-User Representative": ("users", "offline"),
    "Client Representative": ("users", "budget", "timeline"),
}


class Snapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    version: int
    sections: dict[str, str]
    answers: dict[str, str]
    gaps: dict[str, str]
    untested: list[str]
    undecided: list[str]


def snapshot(p):
    return Snapshot(
        version=p["version"],
        sections=p["draft"].copy(),
        answers={a["topic"]: a["id"] for a in p["answers"]},
        gaps=questions(p),
        untested=[x["id"] for x in quality(p) if not x["reviewed"]],
        undecided=[
            r["id"]
            for r in p["requirements"]
            if r["status"] in ("Suggested", "Unclear", "Contradictory")
        ],
    )


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    role: str
    evidence: list[str]
    issues: list[str]
    strengths: list[str]
    initial: Literal["Needs input", "No rule flags"]


def evaluate(role, s):
    topics = ROLES[role]
    gaps = [s.gaps[k] for k in topics if k in s.gaps]
    keys = list(topics)
    if role == "Quality Assurance Specialist":
        gaps.extend("Validate criterion for " + x for x in s.untested)
    elif role == "Client Representative":
        gaps.extend("Resolve " + x for x in s.undecided)
    elif role == "Technical Architect":
        gaps.extend(
            v
            for k, v in s.gaps.items()
            if k not in BASE and not k.startswith("R") and k not in topics
        )
        keys.extend(k for k in s.answers if k not in BASE and not k.startswith("R"))
    elif role == "Security and Privacy Specialist" and "privacy" in s.answers:
        if s.answers["privacy"] not in s.sections["Security and privacy"]:
            gaps.append(
                "Restore the privacy evidence reference or obtain a revised answer."
            )
    elif role == "Project Manager" and "timeline" in s.answers:
        if s.answers["timeline"] not in s.sections["Timeline"]:
            gaps.append("Check the edited timeline against the original commitment.")
    evidence = sorted({s.answers[k] for k in keys if k in s.answers})
    return Finding(
        role=role,
        evidence=evidence,
        issues=gaps,
        strengths=["Direct clarification " + e for e in evidence],
        initial="Needs input" if gaps else "No rule flags",
    ).model_dump()


def review(p, checkpoint=None, resume=None):
    s = snapshot(p)
    saved = resume or {}
    events = []

    def emit(stage, role, data):
        event = {"stage": stage, "role": role, "data": data, "at": now()}
        events.append(event)
        if checkpoint:
            checkpoint(event)

    reviews = []
    for role in ROLES:
        item = (
            Finding.model_validate(saved[role]).model_dump()
            if role in saved
            else evaluate(role, s)
        )
        if item["role"] != role or not set(item["evidence"]).issubset(
            s.answers.values()
        ):
            raise ValueError("Invalid checkpoint")
        reviews.append(item)
        emit("Independent review", role, item.copy())
    for i, r in enumerate(reviews):
        peer = reviews[(i + 1) % len(reviews)]
        r["challenge"] = (
            peer["role"]
            + " requests evidence for "
            + (r["issues"][0] if r["issues"] else ", ".join(ROLES[r["role"]]))
        )
        emit("Challenge", peer["role"], r["challenge"])
        r["response"] = (
            "Available sources: " + ", ".join(r["evidence"])
            if r["evidence"]
            else "No linked clarification. Request human review."
        )
        emit("Response", r["role"], r["response"])
        r["assessment"] = (
            r["initial"] if r["issues"] or r["evidence"] else "Evidence needed"
        )
        emit("Re-evaluation", r["role"], r["assessment"])
    verdict = (
        "Revise"
        if s.gaps or any(r["assessment"] != "No rule flags" for r in reviews)
        else "Ready for human review"
    )
    emit("Verdict", "Supervisor", verdict)
    return {
        "id": uid(),
        "at": now(),
        "version": s.version,
        "reviews": reviews,
        "events": events,
        "proposal_hash": digest(s.sections),
        "verdict": verdict,
    }
