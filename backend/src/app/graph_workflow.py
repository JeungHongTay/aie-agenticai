from typing import TypedDict, List, Dict, Any, Optional
import os
import json
import re
import requests
from langgraph.graph import StateGraph, END

MAX_QTY_PER_LINE = int(os.getenv("MAX_QTY_PER_LINE", "20"))
ALLOWED_LOCATIONS = {
    x.strip().lower()
    for x in os.getenv("ALLOWED_LOCATIONS", "singapore,malaysia,jurong,penang").split(",")
    if x.strip()
}

LLM_URL = os.getenv("LLM_URL", "http://llm:9200")
TRACE = os.getenv("TRACE", "1") == "1"


class State(TypedDict, total=False):
    document_id: str
    image_path: str
    raw_text: str
    confidence: float

    doc_type: str
    supplier: str
    location: str
    items: List[Dict[str, Any]]
    language: str

    flags: List[str]
    route: str
    result: Dict[str, Any]
    audit: List[str]

    required_fields: List[str]
    questions: List[Dict[str, Any]]

    translation: Dict[str, Any]


def _log(msg: str):
    if TRACE:
        print(msg, flush=True)


def _strip_code_fences(s: str) -> str:
    s = (s or "").strip()
    if s.startswith("```"):
        s = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", s)
        s = re.sub(r"\s*```$", "", s)
    return s.strip()


def _safe_post_json(url: str, payload: Dict[str, Any], timeout: int) -> Optional[Dict[str, Any]]:
    try:
        r = requests.post(url, json=payload, timeout=timeout)
        r.raise_for_status()
        data = r.json()
        return data if isinstance(data, dict) else None
    except Exception as e:
        _log(f"[http] POST {url} failed: {repr(e)}")
        return None


def llm_understanding(state: State) -> State:
    audit = state.get("audit", [])
    audit.append("llm_understanding")

    flags = state.get("flags", [])
    raw_text = state.get("raw_text") or ""

    _log("\n[node] llm_understanding")
    _log(f"[node] raw_text_preview: {(raw_text[:300] + '...') if len(raw_text) > 300 else raw_text}")

    data = _safe_post_json(
        f"{LLM_URL}/understand",
        {"raw_text": raw_text},
        timeout=120,
    )

    if not data:
        flags.append("llm_understanding_failed")
        state["flags"] = flags
        state["audit"] = audit
        return state

    state["doc_type"] = str(data.get("doc_type", "unknown"))
    # state["supplier"] = str(data.get("supplier", "")).strip()
    # state["location"] = str(data.get("location", "")).strip()
    if not (state.get("supplier") or "").strip():
        state["supplier"] = str(data.get("supplier", "")).strip()

    if not (state.get("location") or "").strip():
        state["location"] = str(data.get("location", "")).strip()

    state["language"] = str(data.get("language", "unknown"))
    state["items"] = data.get("items", []) or []

    llm_conf = data.get("confidence", state.get("confidence", 1.0))
    try:
        state["confidence"] = float(llm_conf)
    except Exception:
        state["confidence"] = float(state.get("confidence", 1.0))

    missing_fields = data.get("missing_fields", []) or []
    required_fields: List[str] = []
    questions: List[Dict[str, Any]] = []

    if "supplier" in missing_fields or (not state.get("supplier")):
        required_fields.append("supplier")
        questions.append(
            {
                "field": "supplier",
                "type": "text",
                "prompt": "Enter supplier name",
            }
        )

    if "location" in missing_fields or (not state.get("location")):
        required_fields.append("location")
        questions.append(
            {
                "field": "location",
                "type": "select",
                "prompt": "Select delivery location",
                "options": sorted(list(ALLOWED_LOCATIONS)),
            }
        )

    if "items" in missing_fields or not state.get("items"):
        flags.append("no_items_detected")

    state["required_fields"] = required_fields
    state["questions"] = questions
    state["flags"] = flags
    state["audit"] = audit

    _log(f"[node] understood doc_type: {state.get('doc_type')}")
    _log(f"[node] understood supplier: {state.get('supplier')}")
    _log(f"[node] understood location: {state.get('location')}")
    _log(f"[node] items_count: {len(state.get('items') or [])}")
    _log(f"[node] required_fields: {required_fields}")

    return state


def supplier_lookup_tool(state: State) -> State:
    audit = state.get("audit", [])
    audit.append("supplier_lookup_tool")

    flags = state.get("flags", [])
    supplier = (state.get("supplier") or "").strip()

    _log("\n[node] supplier_lookup_tool")
    _log(f"[node] supplier: {supplier}")

    if not supplier:
        if "missing_supplier" not in flags:
            flags.append("missing_supplier")
        state["flags"] = flags
        state["audit"] = audit
        return state

    try:
        r = requests.get(f"http://supplier_master:9100/suppliers/{supplier}", timeout=10)
        data = r.json()
    except Exception as e:
        _log(f"[http] supplier_master lookup failed: {repr(e)}")
        flags.append("supplier_lookup_failed")
        state["flags"] = flags
        state["audit"] = audit
        return state

    if not data.get("exists"):
        flags.append("supplier_not_found")
    elif not data.get("approved"):
        flags.append("supplier_not_approved")

    state["flags"] = flags
    state["audit"] = audit
    _log(f"[node] supplier_master result: {data}")

    return state


def policy_checks(state: State) -> State:
    audit = state.get("audit", [])
    audit.append("policy_checks")

    flags = state.get("flags", [])

    _log("\n[node] policy_checks")

    conf = float(state.get("confidence", 1.0))
    if conf < 0.90:
        flags.append("low_confidence")

    loc = (state.get("location") or "").strip().lower()
    if not loc:
        flags.append("missing_location")
    elif loc not in ALLOWED_LOCATIONS:
        flags.append("invalid_location")

    items = state.get("items") or []
    if not items:
        if "no_items_detected" not in flags:
            flags.append("no_items_detected")
    else:
        for it in items:
            try:
                if int(it.get("qty", 0)) > MAX_QTY_PER_LINE:
                    flags.append("qty_exceeds_policy_limit")
                    break
            except Exception:
                continue

    required_fields = state.get("required_fields", [])
    questions = state.get("questions", [])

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
        questions.append(
            {
                "field": "supplier",
                "type": "text",
                "prompt": "Enter supplier name",
            }
        )

    state["required_fields"] = required_fields
    state["questions"] = questions
    state["flags"] = flags
    state["audit"] = audit

    _log(f"[node] flags: {flags}")
    _log(f"[node] required_fields: {required_fields}")

    return state


def llm_decision(state: State) -> State:
    audit = state.get("audit", [])
    audit.append("llm_decision")

    _log("\n[node] llm_decision")

    payload = {
        "doc_type": state.get("doc_type", "unknown"),
        "supplier": state.get("supplier", ""),
        "location": state.get("location", ""),
        "language": state.get("language", "unknown"),
        "confidence": state.get("confidence", 1.0),
        "items": state.get("items", []),
        "flags": state.get("flags", []),
        "required_fields": state.get("required_fields", []),
        "questions": state.get("questions", []),
        "allowed_locations": sorted(list(ALLOWED_LOCATIONS)),
        "max_qty_per_line": MAX_QTY_PER_LINE,
    }

    data = _safe_post_json(f"{LLM_URL}/decide", payload, timeout=120)
    if not data:
        # fallback deterministic route
        flags = state.get("flags", [])
        if state.get("required_fields"):
            state["route"] = "clarify"
        elif "supplier_not_found" in flags:
            state["route"] = "reject"
        elif flags:
            state["route"] = "review"
        else:
            state["route"] = "approve"
        state["audit"] = audit
        return state

    state["route"] = str(data.get("route", "review"))
    result = {
        "decision": data.get("decision", "needs_review"),
        "reasons": data.get("reasons", state.get("flags", [])),
        "required_fields": data.get("required_fields", state.get("required_fields", [])),
        "questions": data.get("questions", state.get("questions", [])),
        "action": data.get("action", {"type": "human_review", "status": "queued"}),
        "translation": data.get("translation"),
    }
    state["result"] = result
    state["translation"] = data.get("translation", {})
    state["audit"] = audit

    _log(f"[node] route: {state.get('route')}")
    _log(f"[node] decision: {result.get('decision')}")
    _log(f"[node] action: {result.get('action')}")
    _log(f"[node] translation_keys: {list((state.get('translation') or {}).keys())}")

    return state


def llm_explanation(state: State) -> State:
    audit = state.get("audit", [])
    audit.append("llm_explanation")

    _log("\n[node] llm_explanation")

    res = state.get("result") or {}
    decision = res.get("decision", "needs_review")

    data = _safe_post_json(
        f"{LLM_URL}/explain",
        {
            "decision": decision,
            "flags": state.get("flags", []),
            "supplier": state.get("supplier", ""),
            "location": state.get("location", ""),
            "items": state.get("items", []),
        },
        timeout=60,
    )

    if data and isinstance(data.get("explanation"), str) and data["explanation"].strip():
        res["explanation"] = data["explanation"].strip()
        state["result"] = res

    state["audit"] = audit
    _log(f"[node] explanation_present: {bool((state.get('result') or {}).get('explanation'))}")

    return state


def build_graph():
    g = StateGraph(State)

    g.add_node("llm_understanding", llm_understanding)
    g.add_node("supplier_lookup_tool", supplier_lookup_tool)
    g.add_node("policy_checks", policy_checks)
    g.add_node("llm_decision", llm_decision)
    g.add_node("llm_explanation", llm_explanation)

    g.set_entry_point("llm_understanding")

    g.add_edge("llm_understanding", "supplier_lookup_tool")
    g.add_edge("supplier_lookup_tool", "policy_checks")
    g.add_edge("policy_checks", "llm_decision")
    g.add_edge("llm_decision", "llm_explanation")
    g.add_edge("llm_explanation", END)

    return g.compile()

# from typing import TypedDict, List, Dict, Any
# import requests
# from langgraph.graph import StateGraph, END

# MAX_QTY_PER_LINE = 100
# ALLOWED_LOCATIONS = {"singapore", "malaysia", "jurong", "penang"}

# LLM_URL = "http://llm:9200"


# class State(TypedDict, total=False):
#     document_id: str
#     image_path: str
#     raw_text: str
#     confidence: float

#     doc_type: str
#     supplier: str
#     location: str
#     items: List[Dict[str, Any]]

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
#             timeout=(5, 180),
#         )
#         r.raise_for_status()
#         data = r.json()
#     except Exception as e:
#         flags.append("llm_understanding_failed")
#         state["flags"] = flags
#         state["audit"] = audit
#         state["result"] = {
#             "decision": "needs_review",
#             "reasons": ["llm_understanding_failed"],
#             "action": {"type": "human_review", "status": "queued"},
#         }
#         state["doc_type"] = "unknown"
#         state["supplier"] = ""
#         state["location"] = ""
#         state["items"] = []
#         return state

#     state["doc_type"] = str(data.get("doc_type", "unknown"))
#     state["supplier"] = str(data.get("supplier", "")).strip()
#     state["location"] = str(data.get("location", "")).strip()
#     state["items"] = data.get("items", []) or []

#     missing_fields = data.get("missing_fields", []) or []
#     if "supplier" in missing_fields and "missing_supplier" not in flags:
#         flags.append("missing_supplier")
#     if "location" in missing_fields and "missing_location" not in flags:
#         flags.append("missing_location")
#     if "items" in missing_fields and "no_items_detected" not in flags:
#         flags.append("no_items_detected")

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
#         r = requests.get(f"http://supplier_master:9100/suppliers/{supplier}", timeout=(3, 15))
#         data = r.json()
#     except Exception:
#         flags.append("supplier_lookup_failed")
#         state["flags"] = flags
#         state["audit"] = audit
#         return state

#     if data.get("exists") is False:
#         flags.append("supplier_not_found")
#     elif data.get("approved") is False:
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
#     elif loc not in {x.lower() for x in ALLOWED_LOCATIONS}:
#         if "invalid_location" not in flags:
#             flags.append("invalid_location")

#     items = state.get("items") or []
#     if not items:
#         if "no_items_detected" not in flags:
#             flags.append("no_items_detected")
#     else:
#         for it in items:
#             try:
#                 if int(it.get("qty", 0)) > MAX_QTY_PER_LINE:
#                     if "qty_exceeds_policy_limit" not in flags:
#                         flags.append("qty_exceeds_policy_limit")
#                     break
#             except Exception:
#                 pass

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
#         questions.append({"field": "supplier", "type": "text", "prompt": "Enter supplier name"})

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

#     explanation = ""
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
#             timeout=(5, 120),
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
