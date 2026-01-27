# import os
# import json
# from flask import Flask, request, jsonify
# from flask_cors import CORS
# from openai import OpenAI

# app = Flask(__name__)
# CORS(app)

# NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
# NVIDIA_BASE_URL = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
# LLM_MODEL = os.getenv("LLM_MODEL", "z-ai/glm4.7")

# client = OpenAI(
#     base_url=NVIDIA_BASE_URL,
#     api_key=NVIDIA_API_KEY,
# )

# SYSTEM_UNDERSTAND = """
# You extract structured fields from messy OCR or VLM text of logistics documents.

# Return ONLY valid JSON, no markdown, no code fences, no extra text.

# Schema:
# {
#   "doc_type": "purchase_order" | "delivery_receipt" | "inventory_movement" | "unknown",
#   "supplier": string,
#   "location": string,
#   "items": [{"desc": string, "qty": number}],
#   "language": string,
#   "confidence": number,
#   "missing_fields": string[]
# }

# Rules:
# 1. If location is not clearly present, set location to "" and include "location" in missing_fields.
# 2. If supplier is not clearly present, set supplier to "" and include "supplier" in missing_fields.
# 3. If items cannot be found, return [] and include "items" in missing_fields.
# 4. confidence is 0 to 1, be conservative.
# """

# SYSTEM_EXPLAIN = """
# You write short business explanations for workflow decisions.
# Be concise, 3 to 6 lines.
# """

# def llm_json(messages, temperature=0.2, max_tokens=800):
#     resp = client.chat.completions.create(
#         model=LLM_MODEL,
#         messages=messages,
#         temperature=temperature,
#         top_p=1,
#         max_tokens=max_tokens,
#         extra_body={"chat_template_kwargs": {"enable_thinking": True, "clear_thinking": False}},
#     )
#     content = resp.choices[0].message.content or ""
#     return content

# @app.get("/health")
# def health():
#     return jsonify({"status": "ok", "model": LLM_MODEL})

# @app.post("/understand")
# def understand():
#     data = request.get_json(force=True, silent=True) or {}
#     raw_text = str(data.get("raw_text", ""))

#     messages = [
#         {"role": "system", "content": SYSTEM_UNDERSTAND},
#         {"role": "user", "content": raw_text},
#     ]

#     try:
#         content = llm_json(messages)
#         obj = json.loads(content)

#         # minimal safety checks to avoid frontend explosions
#         obj.setdefault("doc_type", "unknown")
#         obj.setdefault("supplier", "")
#         obj.setdefault("location", "")
#         obj.setdefault("items", [])
#         obj.setdefault("language", "unknown")
#         obj.setdefault("confidence", 0.5)
#         obj.setdefault("missing_fields", [])

#         return jsonify(obj)
#     except Exception as e:
#         return jsonify({"error": f"understand_failed: {str(e)}"}), 500

# @app.post("/explain")
# def explain():
#     data = request.get_json(force=True, silent=True) or {}
#     decision = str(data.get("decision", "needs_review"))
#     flags = data.get("flags", [])
#     supplier = str(data.get("supplier", ""))
#     location = str(data.get("location", ""))
#     items = data.get("items", [])

#     prompt = {
#         "decision": decision,
#         "flags": flags,
#         "supplier": supplier,
#         "location": location,
#         "items": items,
#     }

#     messages = [
#         {"role": "system", "content": SYSTEM_EXPLAIN},
#         {"role": "user", "content": f"Explain this workflow outcome:\n{json.dumps(prompt)}"},
#     ]

#     try:
#         text = llm_json(messages, temperature=0.3, max_tokens=300)
#         return jsonify({"explanation": text.strip()})
#     except Exception as e:
#         return jsonify({"error": f"explain_failed: {str(e)}"}), 500

import os
import json
import re
from flask import Flask, request, jsonify
from openai import OpenAI

NVIDIA_BASE_URL = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
MODEL_NAME = os.getenv("LLM_MODEL", "mistralai/mistral-nemotron")

client = OpenAI(
    base_url=NVIDIA_BASE_URL,
    api_key=NVIDIA_API_KEY,
)

app = Flask(__name__)

def _extract_json(text: str):
    """
    Robustly pull a JSON object from model output.
    Handles cases where the model wraps JSON in text or code fences.
    """
    if not text:
        return None

    cleaned = text.strip()

    # Remove code fences if present
    cleaned = re.sub(r"^```(json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    # Try parse whole thing
    try:
        return json.loads(cleaned)
    except Exception:
        pass

    # Try find first JSON object substring
    m = re.search(r"\{.*\}", cleaned, flags=re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None

@app.get("/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "has_api_key": bool(NVIDIA_API_KEY),
            "model": MODEL_NAME,
        }
    )

@app.post("/understand")
def understand():
    body = request.get_json(force=True, silent=True) or {}
    raw_text = str(body.get("raw_text", ""))

    system = (
        "You extract structured fields from messy OCR or VLM text.\n"
        "Return ONLY valid JSON.\n"
        "Schema:\n"
        "{\n"
        '  "doc_type": "purchase_order|delivery_receipt|inventory_movement|unknown",\n'
        '  "supplier": "string",\n'
        '  "location": "string",\n'
        '  "items": [{"desc":"string","qty": number}],\n'
        '  "language": "string",\n'
        '  "missing_fields": ["supplier"|"location"|"items"],\n'
        '  "confidence": number\n'
        "}\n"
        "Rules:\n"
        "If a field is not found, use empty string for supplier or location.\n"
        "If items cannot be found, items must be [].\n"
        "missing_fields must include any missing required field.\n"
        "confidence must be a number between 0 and 1.\n"
    )

    user = (
        "Extract the fields from this text.\n"
        "Return ONLY JSON.\n\n"
        f"TEXT:\n{raw_text}"
    )

    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0,
            top_p=1,
            max_tokens=350,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        )
        text = (resp.choices[0].message.content or "").strip()
        data = _extract_json(text)
        if not isinstance(data, dict):
            return jsonify({"error": "model_returned_non_json", "raw": text}), 502

        # Minimal normalization
        data.setdefault("doc_type", "unknown")
        data.setdefault("supplier", "")
        data.setdefault("location", "")
        data.setdefault("items", [])
        data.setdefault("language", "unknown")
        data.setdefault("missing_fields", [])
        data.setdefault("confidence", 0.5)

        return jsonify(data)

    except Exception as e:
        return jsonify({"error": "llm_call_failed", "detail": str(e)}), 502

@app.post("/explain")
def explain():
    body = request.get_json(force=True, silent=True) or {}

    decision = str(body.get("decision", "needs_review"))
    flags = body.get("flags", [])
    supplier = str(body.get("supplier", ""))
    location = str(body.get("location", ""))
    items = body.get("items", [])

    system = (
        "You write short business explanations for an audit trail.\n"
        "Return ONLY JSON with schema:\n"
        '{ "explanation": "string" }\n'
        "Keep it under 80 words.\n"
    )

    user = (
        "Write an explanation for this decision.\n"
        f"Decision: {decision}\n"
        f"Flags: {flags}\n"
        f"Supplier: {supplier}\n"
        f"Location: {location}\n"
        f"Items: {items}\n"
        "Return ONLY JSON.\n"
    )

    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.2,
            top_p=1,
            max_tokens=200,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        )
        text = (resp.choices[0].message.content or "").strip()
        data = _extract_json(text)
        if not isinstance(data, dict) or "explanation" not in data:
            return jsonify({"explanation": text[:500]})

        return jsonify({"explanation": str(data["explanation"]).strip()})

    except Exception as e:
        return jsonify({"error": "llm_call_failed", "detail": str(e)}), 502

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9200, debug=True)


# import os
# import json
# import time
# from typing import Any, Dict, List

# import requests
# from flask import Flask, jsonify, request

# app = Flask(__name__)

# NVIDIA_BASE_URL = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
# NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "").strip()
# MODEL = os.getenv("LLM_MODEL", "z-ai/glm4.7")

# # Keep these modest so your demo does not hang
# UNDERSTAND_TIMEOUT_SEC = int(os.getenv("UNDERSTAND_TIMEOUT_SEC", "45"))
# EXPLAIN_TIMEOUT_SEC = int(os.getenv("EXPLAIN_TIMEOUT_SEC", "30"))

# ALLOWED_LOCATIONS = ["singapore", "malaysia", "jurong", "penang"]

# def _nvidia_headers() -> Dict[str, str]:
#     return {
#         "Authorization": f"Bearer {NVIDIA_API_KEY}",
#         "Content-Type": "application/json",
#         "Accept": "application/json",
#     }

# def _post_chat(messages: List[Dict[str, str]], timeout_sec: int) -> str:
#     """
#     Calls NVIDIA compatible chat completions endpoint.
#     Returns assistant content text.
#     """
#     if not NVIDIA_API_KEY:
#         raise RuntimeError("Missing NVIDIA_API_KEY")

#     payload = {
#         "model": MODEL,
#         "messages": messages,
#         "temperature": 0.2,
#         "top_p": 0.9,
#         "max_tokens": 1200,
#         "stream": False,
#     }

#     r = requests.post(
#         f"{NVIDIA_BASE_URL}/chat/completions",
#         headers=_nvidia_headers(),
#         json=payload,
#         timeout=timeout_sec,
#     )
#     r.raise_for_status()
#     data = r.json()
#     content = data["choices"][0]["message"].get("content", "")
#     return content

# def _safe_json_loads(text: str) -> Dict[str, Any]:
#     """
#     LLM sometimes wraps JSON in markdown fences. Strip and parse.
#     """
#     t = (text or "").strip()

#     # Remove markdown fences if present
#     if t.startswith("```"):
#         # Try to remove first fence line and last fence
#         lines = t.splitlines()
#         if len(lines) >= 3 and lines[0].startswith("```") and lines[-1].startswith("```"):
#             t = "\n".join(lines[1:-1]).strip()

#     # If it still contains leading json label
#     if t.lower().startswith("json"):
#         t = t[4:].strip()

#     return json.loads(t)

# @app.get("/health")
# def health():
#     return jsonify(
#         {
#             "status": "ok",
#             "has_api_key": bool(NVIDIA_API_KEY),
#             "model": MODEL,
#         }
#     )

# @app.post("/understand")
# def understand():
#     """
#     Input: { "raw_text": "..." }
#     Output strict JSON:
#     {
#       "doc_type": "purchase_order" | "delivery_receipt" | "inventory_movement" | "unknown",
#       "supplier": "...",
#       "location": "...",
#       "items": [{"desc":"...", "qty": 1}],
#       "language": "en|zh|ms|ta|unknown",
#       "missing_fields": ["supplier","location","items"],
#       "confidence": 0.0 to 1.0
#     }
#     """
#     t0 = time.time()
#     body = request.get_json(force=True, silent=True) or {}
#     raw_text = str(body.get("raw_text", ""))

#     print("[LLM] /understand called")
#     print("[LLM] raw_text_preview:", raw_text[:300].replace("\n", " "))

#     system = (
#         "You are a document understanding engine for supply chain paperwork. "
#         "You must output only valid JSON with the exact keys requested. "
#         "No markdown. No extra text."
#     )

#     user = f"""
# Extract structured fields from this OCR text.

# Return JSON with keys:
# doc_type, supplier, location, items, language, missing_fields, confidence

# Rules:
# 1. doc_type must be one of: purchase_order, delivery_receipt, inventory_movement, unknown
# 2. location should be one of these if possible: {ALLOWED_LOCATIONS}
# 3. items is a list of objects, each has desc string and qty integer
# 4. missing_fields must include any of supplier, location, items that are missing or empty
# 5. confidence is your confidence from 0 to 1

# OCR text:
# {raw_text}
# """.strip()

#     # Default fallback, in case LLM fails
#     fallback = {
#         "doc_type": "unknown",
#         "supplier": "",
#         "location": "",
#         "items": [],
#         "language": "unknown",
#         "missing_fields": ["supplier", "location", "items"],
#         "confidence": 0.4,
#     }

#     try:
#         content = _post_chat(
#             [
#                 {"role": "system", "content": system},
#                 {"role": "user", "content": user},
#             ],
#             timeout_sec=UNDERSTAND_TIMEOUT_SEC,
#         )

#         parsed = _safe_json_loads(content)

#         # Normalize and validate lightly
#         doc_type = str(parsed.get("doc_type", "unknown")).strip()
#         supplier = str(parsed.get("supplier", "")).strip()
#         location = str(parsed.get("location", "")).strip()
#         language = str(parsed.get("language", "unknown")).strip()

#         items = parsed.get("items", [])
#         if not isinstance(items, list):
#             items = []

#         fixed_items = []
#         for it in items:
#             if not isinstance(it, dict):
#                 continue
#             desc = str(it.get("desc", "")).strip()
#             qty_raw = it.get("qty", 0)
#             try:
#                 qty = int(qty_raw)
#             except Exception:
#                 qty = 0
#             if desc:
#                 fixed_items.append({"desc": desc, "qty": qty})

#         missing_fields = parsed.get("missing_fields", [])
#         if not isinstance(missing_fields, list):
#             missing_fields = []

#         # If missing_fields not trustworthy, recompute
#         recomputed = []
#         if not supplier:
#             recomputed.append("supplier")
#         if not location:
#             recomputed.append("location")
#         if not fixed_items:
#             recomputed.append("items")

#         conf_raw = parsed.get("confidence", 0.5)
#         try:
#             confidence = float(conf_raw)
#         except Exception:
#             confidence = 0.5
#         confidence = max(0.0, min(1.0, confidence))

#         out = {
#             "doc_type": doc_type if doc_type else "unknown",
#             "supplier": supplier,
#             "location": location,
#             "items": fixed_items,
#             "language": language if language else "unknown",
#             "missing_fields": recomputed,
#             "confidence": confidence,
#         }

#         dt = time.time() - t0
#         print("[LLM] /understand ok in_sec:", round(dt, 2))
#         print("[LLM] extracted:", out)

#         return jsonify(out)

#     except Exception as e:
#         dt = time.time() - t0
#         print("[LLM] /understand FAILED in_sec:", round(dt, 2), "err:", repr(e))
#         return jsonify(fallback)

# @app.post("/explain")
# def explain():
#     """
#     Input:
#     {
#       "decision": "...",
#       "flags": [...],
#       "supplier": "...",
#       "location": "...",
#       "items": [...]
#     }
#     Output:
#     { "explanation": "..." }
#     """
#     t0 = time.time()
#     body = request.get_json(force=True, silent=True) or {}

#     decision = str(body.get("decision", "needs_review"))
#     flags = body.get("flags", [])
#     supplier = str(body.get("supplier", ""))
#     location = str(body.get("location", ""))
#     items = body.get("items", [])

#     print("[LLM] /explain called decision:", decision, "flags:", flags)

#     system = (
#         "You write short business explanations for audit trails. "
#         "Be concise, professional, and specific. "
#         "Do not invent facts."
#     )

#     user = f"""
# Generate a short explanation for this workflow decision.

# Decision: {decision}
# Flags: {flags}
# Supplier: {supplier}
# Location: {location}
# Items: {items}

# Return plain text only, no markdown.
# """.strip()

#     try:
#         content = _post_chat(
#             [
#                 {"role": "system", "content": system},
#                 {"role": "user", "content": user},
#             ],
#             timeout_sec=EXPLAIN_TIMEOUT_SEC,
#         )
#         explanation = (content or "").strip()
#         if not explanation:
#             explanation = "No explanation available."

#         dt = time.time() - t0
#         print("[LLM] /explain ok in_sec:", round(dt, 2))
#         return jsonify({"explanation": explanation})

#     except Exception as e:
#         dt = time.time() - t0
#         print("[LLM] /explain FAILED in_sec:", round(dt, 2), "err:", repr(e))
#         return jsonify({"explanation": ""})

# if __name__ == "__main__":
#     # Use Flask dev server only if you run it outside gunicorn
#     app.run(host="0.0.0.0", port=9200, debug=True)
