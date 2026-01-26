# from typing import TypedDict, List, Dict, Any
# from langgraph.graph import StateGraph, END


# class State(TypedDict, total=False):
#     document_id: str
#     image_path: str

#     raw_text: str
#     confidence: float

#     flags: List[str]
#     route: str

#     result: Dict[str, Any]


# def policy_gate(state: State) -> State:
#     text = (state.get("raw_text") or "").lower()

#     flags = []
#     suspicious_keywords = ["cocaine", "drug", "weapon", "explosive"]
#     if any(k in text for k in suspicious_keywords):
#         flags.append("policy_violation_suspected")

#     state["flags"] = flags
#     state["route"] = "needs_review" if flags else "ok"
#     return state


# def ok_path(state: State) -> State:
#     state["result"] = {
#         "decision": "approved",
#         "reason": "no policy flags detected",
#         "action": {
#             "type": "inventory_update",
#             "status": "applied",
#         },
#     }
#     return state


# def review_path(state: State) -> State:
#     state["result"] = {
#         "decision": "needs_review",
#         "reason": "policy flags detected",
#         "flags": state.get("flags", []),
#         "action": {
#             "type": "create_review_ticket",
#             "status": "queued",
#         },
#     }
#     return state


# def router(state: State) -> str:
#     return state.get("route", "ok")


# def build_graph():
#     g = StateGraph(State)

#     g.add_node("policy_gate", policy_gate)
#     g.add_node("ok_path", ok_path)
#     g.add_node("review_path", review_path)

#     g.set_entry_point("policy_gate")

#     g.add_conditional_edges(
#         "policy_gate",
#         router,
#         {
#             "ok": "ok_path",
#             "needs_review": "review_path",
#         },
#     )

#     g.add_edge("ok_path", END)
#     g.add_edge("review_path", END)

#     return g.compile()

from typing import TypedDict, List, Dict, Any
import re
import requests
from langgraph.graph import StateGraph, END

MAX_QTY_PER_LINE = 100
ALLOWED_LOCATIONS = {"singapore", "malaysia", "jurong", "penang"}

class State(TypedDict, total=False):
    document_id: str
    image_path: str
    raw_text: str
    confidence: float

    supplier: str
    location: str
    items: List[Dict[str, Any]]

    flags: List[str]
    route: str
    result: Dict[str, Any]
    audit: List[str]

    required_fields: List[str]
    questions: List[Dict[str, Any]]

def parse_fields(state: State) -> State:
    audit = state.get("audit", [])
    audit.append("parse_fields")

    text = state.get("raw_text") or ""

    # If user already provided values (from /answer), do NOT overwrite them.
    existing_supplier = (state.get("supplier") or "").strip()
    existing_location = (state.get("location") or "").strip()
    existing_items = state.get("items") or []

    # Supplier parsing only if missing
    supplier = existing_supplier
    if not supplier:
        m = re.search(r"SUPPLIER OR PAYEE\s*(.*)", text, re.IGNORECASE)
        if m:
            supplier = m.group(1).strip().split("\n")[0].strip()
        if not supplier:
            m2 = re.search(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b", text)
            supplier = m2.group(1).strip() if m2 else ""

    # Location parsing only if missing
    location = existing_location
    if not location:
        for loc in ALLOWED_LOCATIONS:
            if loc.lower() in text.lower():
                location = loc
                break

    # Items parsing only if missing
    items = existing_items
    if not items:
        items = []
        for line in text.splitlines():
            qty_match = re.search(r"\b(\d{1,4})\b", line)
            if qty_match and ("ordered" in line.lower() or "qty" in line.lower()):
                qty = int(qty_match.group(1))
                items.append({"desc": line.strip(), "qty": qty})

    state["supplier"] = supplier
    state["location"] = location
    state["items"] = items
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

    # You are calling supplier_master here.
    # If you do not have that service running, this will always fail.
    # For MVP you can replace it with reading a JSON file later.
    try:
        r = requests.get(f"http://supplier_master:9100/suppliers/{supplier}", timeout=10)
        data = r.json()
    except Exception:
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
    return state

# def policy_checks(state: State) -> State:
#     audit = state.get("audit", [])
#     audit.append("policy_checks")

#     flags = state.get("flags", [])
#     required_fields = state.get("required_fields", [])
#     questions = state.get("questions", [])

#     conf = float(state.get("confidence", 1.0))
#     if conf < 0.90:
#         flags.append("low_confidence")

#     loc = (state.get("location") or "").strip().lower()
#     if not loc:
#         flags.append("missing_location")
#         if "location" not in required_fields:
#             required_fields.append("location")
#             questions.append({
#                 "field": "location",
#                 "type": "select",
#                 "options": sorted(list(ALLOWED_LOCATIONS)),
#                 "prompt": "Select delivery location"
#             })
#     elif loc not in {x.lower() for x in ALLOWED_LOCATIONS}:
#         flags.append("invalid_location")

#     items = state.get("items") or []
#     if not items:
#         flags.append("no_items_detected")
#     else:
#         for it in items:
#             if int(it.get("qty", 0)) > MAX_QTY_PER_LINE:
#                 flags.append("qty_exceeds_policy_limit")
#                 break

#     state["flags"] = flags
#     state["required_fields"] = required_fields
#     state["questions"] = questions
#     state["audit"] = audit
#     return state
def policy_checks(state: State) -> State:
    audit = state.get("audit", [])
    audit.append("policy_checks")

    # Re compute fresh each run so old flags do not stick
    flags: List[str] = []
    required_fields: List[str] = []
    questions: List[Dict[str, Any]] = []

    # Confidence gate
    conf = float(state.get("confidence", 1.0))
    if conf < 0.90:
        flags.append("low_confidence")

    # Location check
    loc = (state.get("location") or "").strip().lower()
    if not loc:
        flags.append("missing_location")
        required_fields.append("location")
        questions.append({
            "field": "location",
            "type": "select",
            "options": sorted(list(ALLOWED_LOCATIONS)),
            "prompt": "Select delivery location",
        })
    elif loc not in {x.lower() for x in ALLOWED_LOCATIONS}:
        flags.append("invalid_location")

    # Quantity policy
    items = state.get("items") or []
    if not items:
        flags.append("no_items_detected")
    else:
        for it in items:
            if int(it.get("qty", 0)) > MAX_QTY_PER_LINE:
                flags.append("qty_exceeds_policy_limit")
                break

    state["flags"] = flags
    state["required_fields"] = required_fields
    state["questions"] = questions
    state["audit"] = audit
    return state



def decide_route(state: State) -> State:
    audit = state.get("audit", [])
    audit.append("decide_route")

    flags = state.get("flags", [])
    required_fields = state.get("required_fields", [])

    # New: if we are missing required slots, ask user instead of just review
    if required_fields:
        state["route"] = "clarify"
        state["audit"] = audit
        return state

    if "supplier_not_found" in flags:
        state["route"] = "reject"
    elif any(f in flags for f in [
        "supplier_not_approved",
        "qty_exceeds_policy_limit",
        "low_confidence",
        "invalid_location",
        "missing_supplier",
        "missing_location",
        "supplier_lookup_failed",
        "no_items_detected",
    ]):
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
    # This is the Moveworks style behavior:
    # Agent returns what it still needs from the user
    state["result"] = {
        "decision": "needs_review",
        "reasons": state.get("flags", []),
        "required_fields": state.get("required_fields", []),
        "questions": state.get("questions", []),
        "action": {"type": "request_user_input", "status": "waiting"},
    }
    return state

def build_graph():
    g = StateGraph(State)

    g.add_node("parse_fields", parse_fields)
    g.add_node("supplier_lookup_tool", supplier_lookup_tool)
    g.add_node("policy_checks", policy_checks)
    g.add_node("decide_route", decide_route)

    g.add_node("approve_path", approve_path)
    g.add_node("review_path", review_path)
    g.add_node("reject_path", reject_path)
    g.add_node("clarify_path", clarify_path)

    g.set_entry_point("parse_fields")
    g.add_edge("parse_fields", "supplier_lookup_tool")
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

    g.add_edge("approve_path", END)
    g.add_edge("review_path", END)
    g.add_edge("reject_path", END)
    g.add_edge("clarify_path", END)

    return g.compile()


# from typing import TypedDict, List, Dict, Any
# import re
# import requests
# from langgraph.graph import StateGraph, END

# MAX_QTY_PER_LINE = 100
# ALLOWED_LOCATIONS = {"singapore", "malaysia", "jurong", "penang"}

# class State(TypedDict, total=False):
#     document_id: str
#     image_path: str
#     raw_text: str
#     confidence: float

#     supplier: str
#     location: str
#     items: List[Dict[str, Any]]

#     flags: List[str]
#     route: str
#     result: Dict[str, Any]
#     audit: List[str]

# def parse_fields(state: State) -> State:
#     audit = state.get("audit", [])
#     audit.append("parse_fields")

#     text = state.get("raw_text") or ""

#     # Minimal heuristic parsing for demo
#     # Supplier: try detect "SUPPLIER OR PAYEE" line or fallback to a name-like phrase
#     supplier = ""
#     m = re.search(r"SUPPLIER OR PAYEE\s*(.*)", text, re.IGNORECASE)
#     if m:
#         supplier = m.group(1).strip().split("\n")[0].strip()
#     if not supplier:
#         # fallback: look for "Nick Cotton" style
#         m2 = re.search(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b", text)
#         supplier = m2.group(1).strip() if m2 else ""

#     # Location: very simple extraction
#     location = ""
#     for loc in ALLOWED_LOCATIONS:
#         if loc.lower() in text.lower():
#             location = loc
#             break

#     # Items: detect lines with qty pattern like "ORDERED 2 Kilo's ..."
#     items = []
#     for line in text.splitlines():
#         qty_match = re.search(r"\b(\d{1,4})\b", line)
#         if qty_match and ("ordered" in line.lower() or "qty" in line.lower()):
#             qty = int(qty_match.group(1))
#             items.append({"desc": line.strip(), "qty": qty})

#     state["supplier"] = supplier
#     state["location"] = location
#     state["items"] = items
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
#         r = requests.get(f"http://supplier_master:9100/suppliers/{supplier}", timeout=10)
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

#     # Confidence gate
#     conf = float(state.get("confidence", 1.0))
#     if conf < 0.90:
#         flags.append("low_confidence")

#     # Location check
#     loc = (state.get("location") or "").strip().lower()
#     if not loc:
#         flags.append("missing_location")
#     elif loc not in {x.lower() for x in ALLOWED_LOCATIONS}:
#         flags.append("invalid_location")

#     # Quantity policy
#     items = state.get("items") or []
#     if not items:
#         flags.append("no_items_detected")
#     else:
#         for it in items:
#             if int(it.get("qty", 0)) > MAX_QTY_PER_LINE:
#                 flags.append("qty_exceeds_policy_limit")
#                 break

#     state["flags"] = flags
#     state["audit"] = audit
#     return state

# def decide_route(state: State) -> State:
#     audit = state.get("audit", [])
#     audit.append("decide_route")

#     flags = state.get("flags", [])

#     # Reject if supplier not found
#     if "supplier_not_found" in flags:
#         state["route"] = "reject"
#     # Review if any serious flags
#     elif any(f in flags for f in ["supplier_not_approved", "qty_exceeds_policy_limit", "low_confidence", "invalid_location", "missing_supplier", "missing_location"]):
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

# def build_graph():
#     g = StateGraph(State)

#     g.add_node("parse_fields", parse_fields)
#     g.add_node("supplier_lookup_tool", supplier_lookup_tool)
#     g.add_node("policy_checks", policy_checks)
#     g.add_node("decide_route", decide_route)
#     g.add_node("approve_path", approve_path)
#     g.add_node("review_path", review_path)
#     g.add_node("reject_path", reject_path)

#     g.set_entry_point("parse_fields")
#     g.add_edge("parse_fields", "supplier_lookup_tool")
#     g.add_edge("supplier_lookup_tool", "policy_checks")
#     g.add_edge("policy_checks", "decide_route")

#     g.add_conditional_edges(
#         "decide_route",
#         router,
#         {"approve": "approve_path", "review": "review_path", "reject": "reject_path"},
#     )

#     g.add_edge("approve_path", END)
#     g.add_edge("review_path", END)
#     g.add_edge("reject_path", END)

#     return g.compile()
