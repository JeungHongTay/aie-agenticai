# from typing import TypedDict, List, Dict, Any
# import os
# import requests
# from langgraph.graph import StateGraph, END

# MAX_QTY_PER_LINE = 100
# ALLOWED_LOCATIONS = {"singapore", "malaysia", "jurong", "penang"}

# LLM_URL = os.getenv("LLM_URL", "http://llm:9200")


# class State(TypedDict, total=False):
#     document_id: str
#     image_path: str
#     raw_text: str
#     confidence: float

#     doc_type: str
#     supplier: str
#     location: str
#     items: List[Dict[str, Any]]
#     language: str

#     flags: List[str]
#     route: str
#     result: Dict[str, Any]
#     audit: List[str]

#     required_fields: List[str]
#     questions: List[Dict[str, Any]]


# def llm_understanding(state: State) -> State:
#     audit = state.get("audit", [])
#     audit.append("llm_understanding")

#     flags = state.get("flags", [])
#     raw_text = state.get("raw_text") or ""

#     try:
#         r = requests.post(
#             f"{LLM_URL}/understand",
#             json={"raw_text": raw_text},
#             timeout=60,
#         )
#         r.raise_for_status()
#         data = r.json()
#     except Exception:
#         flags.append("llm_understanding_failed")
#         state["flags"] = flags
#         state["audit"] = audit
#         return state

#     state["doc_type"] = str(data.get("doc_type", "unknown"))
#     state["supplier"] = str(data.get("supplier", "")).strip()
#     state["location"] = str(data.get("location", "")).strip()
#     state["items"] = data.get("items", []) or []
#     state["language"] = str(data.get("language", "unknown"))

#     try:
#         state["confidence"] = float(data.get("confidence", 0.5))
#     except Exception:
#         state["confidence"] = 0.5

#     missing_fields = data.get("missing_fields", []) or []

#     required_fields: List[str] = []
#     questions: List[Dict[str, Any]] = []

#     if "supplier" in missing_fields:
#         required_fields.append("supplier")
#         questions.append(
#             {"field": "supplier", "type": "text", "prompt": "Enter supplier name"}
#         )

#     if "location" in missing_fields:
#         required_fields.append("location")
#         questions.append(
#             {
#                 "field": "location",
#                 "type": "select",
#                 "prompt": "Select delivery location",
#                 "options": sorted(list(ALLOWED_LOCATIONS)),
#             }
#         )

#     if "items" in missing_fields:
#         flags.append("no_items_detected")

#     state["required_fields"] = required_fields
#     state["questions"] = questions
#     state["flags"] = flags
#     state["audit"] = audit
#     return state


# def supplier_lookup_tool(state: State) -> State:
#     audit = state.get("audit", [])
#     audit.append("supplier_lookup_tool")

#     flags = state.get("flags", [])
#     supplier = (state.get("supplier") or "").strip()

#     if not supplier:
#         flags.append("missing_supplier")
#         state["flags"] = flags
#         state["audit"] = audit
#         return state

#     try:
#         r = requests.get(
#             f"http://supplier_master:9100/suppliers/{supplier}",
#             timeout=10,
#         )
#         data = r.json()
#     except Exception:
#         flags.append("supplier_lookup_failed")
#         state["flags"] = flags
#         state["audit"] = audit
#         return state

#     if not data.get("exists"):
#         flags.append("supplier_not_found")
#     elif not data.get("approved"):
#         flags.append("supplier_not_approved")

#     state["flags"] = flags
#     state["audit"] = audit
#     return state


# def policy_checks(state: State) -> State:
#     audit = state.get("audit", [])
#     audit.append("policy_checks")

#     flags = state.get("flags", [])

#     conf = float(state.get("confidence", 1.0))
#     if conf < 0.90 and "low_confidence" not in flags:
#         flags.append("low_confidence")

#     loc = (state.get("location") or "").strip().lower()
#     if not loc:
#         if "missing_location" not in flags:
#             flags.append("missing_location")
#     else:
#         allowed_lower = {x.lower() for x in ALLOWED_LOCATIONS}
#         if loc not in allowed_lower and "invalid_location" not in flags:
#             flags.append("invalid_location")
#         if "missing_location" in flags:
#             flags = [f for f in flags if f != "missing_location"]

#     items = state.get("items") or []
#     if not items and "no_items_detected" not in flags:
#         flags.append("no_items_detected")
#     else:
#         for it in items:
#             try:
#                 if int(it.get("qty", 0)) > MAX_QTY_PER_LINE:
#                     if "qty_exceeds_policy_limit" not in flags:
#                         flags.append("qty_exceeds_policy_limit")
#                     break
#             except Exception:
#                 continue

#     required_fields = state.get("required_fields", []) or []
#     questions = state.get("questions", []) or []

#     if "missing_location" in flags and "location" not in required_fields:
#         required_fields.append("location")
#         questions.append(
#             {
#                 "field": "location",
#                 "type": "select",
#                 "prompt": "Select delivery location",
#                 "options": sorted(list(ALLOWED_LOCATIONS)),
#             }
#         )

#     if "missing_supplier" in flags and "supplier" not in required_fields:
#         required_fields.append("supplier")
#         questions.append(
#             {"field": "supplier", "type": "text", "prompt": "Enter supplier name"}
#         )

#     state["required_fields"] = required_fields
#     state["questions"] = questions
#     state["flags"] = flags
#     state["audit"] = audit
#     return state


# def decide_route(state: State) -> State:
#     audit = state.get("audit", [])
#     audit.append("decide_route")

#     flags = state.get("flags", [])
#     required_fields = state.get("required_fields", [])

#     if required_fields:
#         state["route"] = "clarify"
#         state["audit"] = audit
#         return state

#     if "supplier_not_found" in flags:
#         state["route"] = "reject"
#     elif any(
#         f in flags
#         for f in [
#             "supplier_not_approved",
#             "qty_exceeds_policy_limit",
#             "low_confidence",
#             "invalid_location",
#             "missing_supplier",
#             "supplier_lookup_failed",
#             "no_items_detected",
#             "llm_understanding_failed",
#         ]
#     ):
#         state["route"] = "review"
#     else:
#         state["route"] = "approve"

#     state["audit"] = audit
#     return state


# def router(state: State) -> str:
#     return state.get("route", "review")


# def approve_path(state: State) -> State:
#     state["result"] = {
#         "decision": "approved",
#         "reasons": ["all checks passed"],
#         "action": {"type": "inventory_update", "status": "applied"},
#     }
#     return state


# def review_path(state: State) -> State:
#     state["result"] = {
#         "decision": "needs_review",
#         "reasons": state.get("flags", []),
#         "action": {"type": "human_review", "status": "queued"},
#     }
#     return state


# def reject_path(state: State) -> State:
#     state["result"] = {
#         "decision": "rejected",
#         "reasons": state.get("flags", []),
#         "action": {"type": "block_processing", "status": "stopped"},
#     }
#     return state


# def clarify_path(state: State) -> State:
#     state["result"] = {
#         "decision": "needs_review",
#         "reasons": state.get("flags", []),
#         "required_fields": state.get("required_fields", []),
#         "questions": state.get("questions", []),
#         "action": {"type": "request_user_input", "status": "waiting"},
#     }
#     return state


# def llm_explanation(state: State) -> State:
#     audit = state.get("audit", [])
#     audit.append("llm_explanation")

#     result = state.get("result") or {}
#     decision = result.get("decision", "needs_review")

#     try:
#         r = requests.post(
#             f"{LLM_URL}/explain",
#             json={
#                 "decision": decision,
#                 "flags": state.get("flags", []),
#                 "doc_type": state.get("doc_type", ""),
#                 "supplier": state.get("supplier", ""),
#                 "location": state.get("location", ""),
#                 "items": state.get("items", []),
#             },
#             timeout=30,
#         )
#         r.raise_for_status()
#         data = r.json()
#         explanation = str(data.get("explanation", "")).strip()
#     except Exception:
#         explanation = ""

#     if explanation:
#         result["explanation"] = explanation
#         state["result"] = result

#     state["audit"] = audit
#     return state


# def build_graph():
#     g = StateGraph(State)

#     g.add_node("llm_understanding", llm_understanding)
#     g.add_node("supplier_lookup_tool", supplier_lookup_tool)
#     g.add_node("policy_checks", policy_checks)
#     g.add_node("decide_route", decide_route)

#     g.add_node("approve_path", approve_path)
#     g.add_node("review_path", review_path)
#     g.add_node("reject_path", reject_path)
#     g.add_node("clarify_path", clarify_path)

#     g.add_node("llm_explanation", llm_explanation)

#     g.set_entry_point("llm_understanding")
#     g.add_edge("llm_understanding", "supplier_lookup_tool")
#     g.add_edge("supplier_lookup_tool", "policy_checks")
#     g.add_edge("policy_checks", "decide_route")

#     g.add_conditional_edges(
#         "decide_route",
#         router,
#         {
#             "approve": "approve_path",
#             "review": "review_path",
#             "reject": "reject_path",
#             "clarify": "clarify_path",
#         },
#     )

#     g.add_edge("approve_path", "llm_explanation")
#     g.add_edge("review_path", "llm_explanation")
#     g.add_edge("reject_path", "llm_explanation")
#     g.add_edge("clarify_path", "llm_explanation")
#     g.add_edge("llm_explanation", END)

#     return g.compile()


from typing import TypedDict, List, Dict, Any
import requests
from langgraph.graph import StateGraph, END

MAX_QTY_PER_LINE = 100
ALLOWED_LOCATIONS = {"singapore", "malaysia", "jurong", "penang"}

LLM_URL = "http://llm:9200"


class State(TypedDict, total=False):
    document_id: str
    image_path: str
    raw_text: str
    confidence: float

    doc_type: str
    supplier: str
    location: str
    items: List[Dict[str, Any]]

    flags: List[str]
    route: str
    result: Dict[str, Any]
    audit: List[str]

    required_fields: List[str]
    questions: List[Dict[str, Any]]


def llm_understanding(state: State) -> State:
    audit = state.get("audit", [])
    audit.append("llm_understanding")

    flags = state.get("flags", [])
    raw_text = state.get("raw_text") or ""

    try:
        r = requests.post(
            f"{LLM_URL}/understand",
            json={"raw_text": raw_text},
            timeout=(5, 180),
        )
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        flags.append("llm_understanding_failed")
        state["flags"] = flags
        state["audit"] = audit
        state["result"] = {
            "decision": "needs_review",
            "reasons": ["llm_understanding_failed"],
            "action": {"type": "human_review", "status": "queued"},
        }
        state["doc_type"] = "unknown"
        state["supplier"] = ""
        state["location"] = ""
        state["items"] = []
        return state

    state["doc_type"] = str(data.get("doc_type", "unknown"))
    state["supplier"] = str(data.get("supplier", "")).strip()
    state["location"] = str(data.get("location", "")).strip()
    state["items"] = data.get("items", []) or []

    missing_fields = data.get("missing_fields", []) or []
    if "supplier" in missing_fields and "missing_supplier" not in flags:
        flags.append("missing_supplier")
    if "location" in missing_fields and "missing_location" not in flags:
        flags.append("missing_location")
    if "items" in missing_fields and "no_items_detected" not in flags:
        flags.append("no_items_detected")

    state["flags"] = flags
    state["audit"] = audit
    return state


def supplier_lookup_tool(state: State) -> State:
    audit = state.get("audit", [])
    audit.append("supplier_lookup_tool")

    flags = state.get("flags", [])
    supplier = (state.get("supplier") or "").strip()

    if not supplier:
        flags.append("missing_supplier")
        state["flags"] = flags
        state["audit"] = audit
        return state

    try:
        r = requests.get(f"http://supplier_master:9100/suppliers/{supplier}", timeout=(3, 15))
        data = r.json()
    except Exception:
        flags.append("supplier_lookup_failed")
        state["flags"] = flags
        state["audit"] = audit
        return state

    if data.get("exists") is False:
        flags.append("supplier_not_found")
    elif data.get("approved") is False:
        flags.append("supplier_not_approved")

    state["flags"] = flags
    state["audit"] = audit
    return state


def policy_checks(state: State) -> State:
    audit = state.get("audit", [])
    audit.append("policy_checks")

    flags = state.get("flags", [])

    conf = float(state.get("confidence", 1.0))
    if conf < 0.90 and "low_confidence" not in flags:
        flags.append("low_confidence")

    loc = (state.get("location") or "").strip().lower()
    if not loc:
        if "missing_location" not in flags:
            flags.append("missing_location")
    elif loc not in {x.lower() for x in ALLOWED_LOCATIONS}:
        if "invalid_location" not in flags:
            flags.append("invalid_location")

    items = state.get("items") or []
    if not items:
        if "no_items_detected" not in flags:
            flags.append("no_items_detected")
    else:
        for it in items:
            try:
                if int(it.get("qty", 0)) > MAX_QTY_PER_LINE:
                    if "qty_exceeds_policy_limit" not in flags:
                        flags.append("qty_exceeds_policy_limit")
                    break
            except Exception:
                pass

    required_fields = state.get("required_fields", []) or []
    questions = state.get("questions", []) or []

    if "missing_location" in flags and "location" not in required_fields:
        required_fields.append("location")
        questions.append(
            {
                "field": "location",
                "type": "select",
                "prompt": "Select delivery location",
                "options": sorted(list(ALLOWED_LOCATIONS)),
            }
        )

    if "missing_supplier" in flags and "supplier" not in required_fields:
        required_fields.append("supplier")
        questions.append({"field": "supplier", "type": "text", "prompt": "Enter supplier name"})

    state["required_fields"] = required_fields
    state["questions"] = questions
    state["flags"] = flags
    state["audit"] = audit
    return state


def decide_route(state: State) -> State:
    audit = state.get("audit", [])
    audit.append("decide_route")

    flags = state.get("flags", [])
    required_fields = state.get("required_fields", [])

    if required_fields:
        state["route"] = "clarify"
        state["audit"] = audit
        return state

    if "supplier_not_found" in flags:
        state["route"] = "reject"
    elif any(
        f in flags
        for f in [
            "supplier_not_approved",
            "qty_exceeds_policy_limit",
            "low_confidence",
            "invalid_location",
            "missing_supplier",
            "supplier_lookup_failed",
            "no_items_detected",
            "llm_understanding_failed",
        ]
    ):
        state["route"] = "review"
    else:
        state["route"] = "approve"

    state["audit"] = audit
    return state


def router(state: State) -> str:
    return state.get("route", "review")


def approve_path(state: State) -> State:
    state["result"] = {
        "decision": "approved",
        "reasons": ["all checks passed"],
        "action": {"type": "inventory_update", "status": "applied"},
    }
    return state


def review_path(state: State) -> State:
    state["result"] = {
        "decision": "needs_review",
        "reasons": state.get("flags", []),
        "action": {"type": "human_review", "status": "queued"},
    }
    return state


def reject_path(state: State) -> State:
    state["result"] = {
        "decision": "rejected",
        "reasons": state.get("flags", []),
        "action": {"type": "block_processing", "status": "stopped"},
    }
    return state


def clarify_path(state: State) -> State:
    state["result"] = {
        "decision": "needs_review",
        "reasons": state.get("flags", []),
        "required_fields": state.get("required_fields", []),
        "questions": state.get("questions", []),
        "action": {"type": "request_user_input", "status": "waiting"},
    }
    return state


def llm_explanation(state: State) -> State:
    audit = state.get("audit", [])
    audit.append("llm_explanation")

    result = state.get("result") or {}
    decision = result.get("decision", "needs_review")

    explanation = ""
    try:
        r = requests.post(
            f"{LLM_URL}/explain",
            json={
                "decision": decision,
                "flags": state.get("flags", []),
                "doc_type": state.get("doc_type", ""),
                "supplier": state.get("supplier", ""),
                "location": state.get("location", ""),
                "items": state.get("items", []),
            },
            timeout=(5, 120),
        )
        r.raise_for_status()
        data = r.json()
        explanation = str(data.get("explanation", "")).strip()
    except Exception:
        explanation = ""

    if explanation:
        result["explanation"] = explanation
        state["result"] = result

    state["audit"] = audit
    return state


def build_graph():
    g = StateGraph(State)

    g.add_node("llm_understanding", llm_understanding)
    g.add_node("supplier_lookup_tool", supplier_lookup_tool)
    g.add_node("policy_checks", policy_checks)
    g.add_node("decide_route", decide_route)

    g.add_node("approve_path", approve_path)
    g.add_node("review_path", review_path)
    g.add_node("reject_path", reject_path)
    g.add_node("clarify_path", clarify_path)

    g.add_node("llm_explanation", llm_explanation)

    g.set_entry_point("llm_understanding")
    g.add_edge("llm_understanding", "supplier_lookup_tool")
    g.add_edge("supplier_lookup_tool", "policy_checks")
    g.add_edge("policy_checks", "decide_route")

    g.add_conditional_edges(
        "decide_route",
        router,
        {
            "approve": "approve_path",
            "review": "review_path",
            "reject": "reject_path",
            "clarify": "clarify_path",
        },
    )

    g.add_edge("approve_path", "llm_explanation")
    g.add_edge("review_path", "llm_explanation")
    g.add_edge("reject_path", "llm_explanation")
    g.add_edge("clarify_path", "llm_explanation")
    g.add_edge("llm_explanation", END)

    return g.compile()
