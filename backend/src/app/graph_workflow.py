from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, END


class State(TypedDict, total=False):
    document_id: str
    image_path: str

    raw_text: str
    confidence: float

    flags: List[str]
    route: str

    result: Dict[str, Any]


def policy_gate(state: State) -> State:
    text = (state.get("raw_text") or "").lower()

    flags = []
    suspicious_keywords = ["cocaine", "drug", "weapon", "explosive"]
    if any(k in text for k in suspicious_keywords):
        flags.append("policy_violation_suspected")

    state["flags"] = flags
    state["route"] = "needs_review" if flags else "ok"
    return state


def ok_path(state: State) -> State:
    state["result"] = {
        "decision": "approved",
        "reason": "no policy flags detected",
        "action": {
            "type": "inventory_update",
            "status": "applied",
        },
    }
    return state


def review_path(state: State) -> State:
    state["result"] = {
        "decision": "needs_review",
        "reason": "policy flags detected",
        "flags": state.get("flags", []),
        "action": {
            "type": "create_review_ticket",
            "status": "queued",
        },
    }
    return state


def router(state: State) -> str:
    return state.get("route", "ok")


def build_graph():
    g = StateGraph(State)

    g.add_node("policy_gate", policy_gate)
    g.add_node("ok_path", ok_path)
    g.add_node("review_path", review_path)

    g.set_entry_point("policy_gate")

    g.add_conditional_edges(
        "policy_gate",
        router,
        {
            "ok": "ok_path",
            "needs_review": "review_path",
        },
    )

    g.add_edge("ok_path", END)
    g.add_edge("review_path", END)

    return g.compile()
