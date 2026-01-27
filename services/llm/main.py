import os
import json
from flask import Flask, request, jsonify
from flask_cors import CORS
from openai import OpenAI

MODEL_NAME = os.getenv("LLM_MODEL", "z-ai/glm4.7")
NVIDIA_BASE_URL = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")

client = OpenAI(
    base_url=NVIDIA_BASE_URL,
    api_key=NVIDIA_API_KEY,
)

app = Flask(__name__)
CORS(app)


def _safe_json_load(s: str):
    """
    Accept plain JSON OR JSON wrapped in markdown fences like:
    ```json
    {...}
    ```
    """
    if not s:
        return None

    t = s.strip()

    # Strip ```json ... ``` or ``` ... ```
    if t.startswith("```"):
        # remove first fence line
        lines = t.splitlines()
        if len(lines) >= 2 and lines[0].startswith("```"):
            lines = lines[1:]
        # remove last fence line if present
        if len(lines) >= 1 and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        t = "\n".join(lines).strip()

    try:
        return json.loads(t)
    except Exception:
        return None



@app.get("/health")
def health():
    ok = True if NVIDIA_API_KEY else False
    return jsonify({"status": "ok", "has_api_key": ok, "model": MODEL_NAME})


@app.post("/understand")
def understand():
    data = request.get_json(force=True, silent=True) or {}
    raw_text = str(data.get("raw_text", ""))

    system = (
        "You are a document understanding component for enterprise ingestion. "
        "Extract fields from the provided text. "
        "Return only strict JSON, no markdown, no code fences."
    )

    user = f"""
Extract these fields from the text:

doc_type: one of ["purchase_order","delivery_receipt","inventory_movement","unknown"]
supplier: string
location: string
items: list of objects with keys ["desc","qty"] where qty is an integer if possible
language: short code like "en", "zh", "ms", or "unknown"
confidence: number 0 to 1 overall confidence
missing_fields: list containing any of ["supplier","location","items"] that are missing

Rules:
1. If you are unsure, put empty string for supplier or location.
2. If items cannot be found, return items as [] and include "items" in missing_fields.
3. Output must be valid JSON only.

TEXT:
{raw_text}
""".strip()

    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.2,
            top_p=1,
            max_tokens=1200,
        )
        content = resp.choices[0].message.content or ""
    except Exception as e:
        return jsonify({"error": f"llm_call_failed: {str(e)}"}), 500

    parsed = _safe_json_load(content)
    if not parsed:
        return jsonify({"error": "llm_returned_non_json", "raw": content[:500]}), 500

    return jsonify(parsed)


@app.post("/decide")
def decide():
    """
    LLM orchestrator decision.
    Input: the current workflow state AFTER tools and policy checks.
    Output: strict JSON decision object.
    """
    data = request.get_json(force=True, silent=True) or {}

    doc_type = str(data.get("doc_type", "unknown"))
    supplier = str(data.get("supplier", ""))
    location = str(data.get("location", ""))
    items = data.get("items", []) or []
    language = str(data.get("language", "unknown"))
    confidence = float(data.get("confidence", 0.5))

    flags = data.get("flags", []) or []
    required_fields = data.get("required_fields", []) or []
    questions = data.get("questions", []) or []

    allowed_locations = data.get("allowed_locations", []) or []
    max_qty_per_line = int(data.get("max_qty_per_line", 100))

    system = (
        "You are an enterprise workflow orchestrator for document ingestion. "
        "You decide the next route and user action using the provided state. "
        "You must NOT invent new facts, suppliers, locations, or quantities. "
        "You must ONLY output strict JSON, no markdown, no code fences."
    )

    user = f"""
        You are given a parsed document state plus tool and policy results.

        State:
        doc_type: {doc_type}
        supplier: {supplier}
        location: {location}
        language: {language}
        confidence: {confidence}
        items: {json.dumps(items, ensure_ascii=False)}

        Flags (from tools or policy checks): {json.dumps(flags, ensure_ascii=False)}
        Required_fields (already computed): {json.dumps(required_fields, ensure_ascii=False)}
        Questions (already computed): {json.dumps(questions, ensure_ascii=False)}

        Policy:
        allowed_locations: {json.dumps(allowed_locations, ensure_ascii=False)}
        max_qty_per_line: {max_qty_per_line}

        Decide an outcome:
        route must be one of ["approve","review","reject","clarify"]

        Mapping rules:
        1. If required_fields is non empty, route must be "clarify"
        2. Else if "supplier_not_found" in flags, route must be "reject"
        3. Else if flags is non empty, route must be "review"
        4. Else route must be "approve"

        Also return:
        decision must be one of ["approved","needs_review","rejected"]
        action:
        * approve: {{ "type":"inventory_update", "status":"applied" }}
        * review:  {{ "type":"human_review", "status":"queued" }}
        * reject:  {{ "type":"block_processing", "status":"stopped" }}
        * clarify: {{ "type":"request_user_input", "status":"waiting" }}

        Translation requirement:
        If language is not "en", add:
        translation: {{
        "supplier_en": string,
        "location_en": string,
        "items_en": [{{"desc_en": string, "qty": number}}]
        }}
        If language is "en", set translation to null.

        Output JSON schema exactly:
        {{
        "route": "...",
        "decision": "...",
        "reasons": [ ... use flags and or required_fields ... ],
        "required_fields": [ ... ],
        "questions": [ ... ],
        "action": {{ "type": "...", "status": "..." }},
        "translation": null or object
        }}

        Do not add extra keys.
        """.strip()

    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.1,
            top_p=1,
            max_tokens=900,
        )
        content = resp.choices[0].message.content or ""
    except Exception:
        return jsonify({"error": "llm_call_failed"}), 500

    parsed = _safe_json_load(content)
    if not parsed:
        return jsonify({"error": "llm_returned_non_json", "raw": content[:800]}), 500

    return jsonify(parsed)


@app.post("/explain")
def explain():
    data = request.get_json(force=True, silent=True) or {}
    decision = str(data.get("decision", "needs_review"))
    flags = data.get("flags", []) or []
    doc_type = str(data.get("doc_type", ""))
    supplier = str(data.get("supplier", ""))
    location = str(data.get("location", ""))
    items = data.get("items", []) or []

    system = (
        "You write short enterprise audit explanations. "
        "Do not invent facts. "
        "Keep it concise, 2 to 4 sentences."
    )

    user = f"""
Decision: {decision}
Doc type: {doc_type}
Supplier: {supplier}
Location: {location}
Flags: {flags}
Items: {items}

Write an explanation for an audit log:
1. Why this decision happened
2. What the user should do next if action is waiting
Return JSON only: {{"explanation": "."}}
""".strip()

    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.2,
            top_p=1,
            max_tokens=400,
        )
        content = resp.choices[0].message.content or ""
    except Exception:
        return jsonify({"explanation": ""})

    parsed = _safe_json_load(content)
    if not parsed or "explanation" not in parsed:
        return jsonify({"explanation": ""})

    return jsonify({"explanation": str(parsed["explanation"]).strip()})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9200, debug=True)
