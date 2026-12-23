"""Optional evidence-checked, two-round model assistance for the advisory board."""

from concurrent.futures import ThreadPoolExecutor
from typing import Literal, TypedDict

from pydantic import BaseModel, ConfigDict, Field

from .boardroom import ROLES, review
from .engine import now
from .gateway import LLMGateway


class Citation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    source: str = Field(min_length=2, max_length=20)
    quote: str = Field(min_length=3, max_length=500)


class Observation(Citation):
    observation: str = Field(min_length=3, max_length=700)
    challenge: str = Field(min_length=3, max_length=400)


class Reply(Citation):
    answer: str = Field(min_length=3, max_length=700)
    recommendation: Literal["Revise", "Review"]


class Session(TypedDict, total=False):
    round_one: dict
    round_two: dict


def validate(item, sources):
    if not item.quote.strip() or item.quote not in sources.get(item.source, ""):
        raise ValueError("Unsupported board citation")
    return item.model_dump()


def assisted_review(p, checkpoint, events):
    from langgraph.graph import END, START, StateGraph

    sources = {s["id"]: s["text"] for s in p["sources"] + p["answers"]}
    prior = {(e["stage"], e["role"]): e["data"] for e in events}
    roles = list(ROLES)
    gateway = LLMGateway()

    def run_round(state, first):
        label = "Model assessment" if first else "Model response"
        schema = Observation if first else Reply

        def one(role):
            data = {"proposal": p["draft"], "sources": sources}
            instruction = f"You are the {role}. Review {', '.join(ROLES[role])}. Cite one exact source quote and its ID. "
            if first:
                instruction += (
                    "Give a concrete observation and a challenge for the next reviewer, "
                    + roles[(roles.index(role) + 1) % 7]
                    + "."
                )
            else:
                data["own"] = state["round_one"][role]
                data["peer"] = state["round_one"][roles[roles.index(role) - 1]]
                instruction += "Answer the peer challenge from your role. If evidence is insufficient, say so and recommend Revise."
            if (label, role) in prior:
                stored = prior[label, role]
                item = schema.model_validate(stored["item"])
                tokens = stored["tokens"]
            else:
                item, tokens = gateway.generate(schema, instruction, data)
            row = {"item": validate(item, sources), "tokens": tokens}
            if (label, role) not in prior:
                checkpoint({"stage": label, "role": role, "data": row, "at": now()})
            return role, row

        with ThreadPoolExecutor(max_workers=3) as pool:
            return {"round_one" if first else "round_two": dict(pool.map(one, roles))}

    graph = StateGraph(Session)
    graph.add_node("assess", lambda s: run_round(s, True))
    graph.add_node("respond", lambda s: run_round(s, False))
    graph.add_edge(START, "assess")
    graph.add_edge("assess", "respond")
    graph.add_edge("respond", END)
    result = graph.compile().invoke({"round_one": {}})
    board = review(p, checkpoint)
    board["mode"] = "Gemini assisted"
    board["tokens"] = sum(
        r["tokens"] for group in result.values() for r in group.values()
    )
    for r in board["reviews"]:
        r["advice"] = result["round_one"][r["role"]]["item"]
        r["reply"] = result["round_two"][r["role"]]["item"]
        if r["reply"]["recommendation"] == "Revise":
            board["verdict"] = "Revise"
    board["events"][-1]["data"] = board["verdict"]
    checkpoint(
        {
            "stage": "Consolidated verdict",
            "role": "Supervisor",
            "data": board["verdict"],
            "at": now(),
        }
    )
    return board
