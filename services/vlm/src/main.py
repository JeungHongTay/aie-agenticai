# import os
# import base64
# import requests
# from flask import Flask, request, jsonify
# from flask_cors import CORS

# NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY")
# NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"

# app = Flask(__name__)
# CORS(app)

# def image_to_data_url(path: str) -> str:
#     with open(path, "rb") as f:
#         b64 = base64.b64encode(f.read()).decode("utf-8")
#     return f"data:image/png;base64,{b64}"

# @app.post("/extract")
# def extract():
#     data = request.get_json()
#     image_path = data.get("image_path")

#     if not image_path or not os.path.exists(image_path):
#         return jsonify({"error": "invalid image_path"}), 400

#     image_url = image_to_data_url(image_path)

#     payload = {
#         "model": "mistralai/ministral-14b-instruct-2512",
#         "messages": [
#             {
#                 "role": "user",
#                 "content": [
#                     {"type": "text", "text": "Extract all handwritten text and return JSON."},
#                     {"type": "image_url", "image_url": {"url": image_url}},
#                 ],
#             }
#         ],
#         "temperature": 0.0,
#         "max_tokens": 512,
#     }

#     headers = {
#         "Authorization": f"Bearer {NVIDIA_API_KEY}",
#         "Content-Type": "application/json",
#     }

#     r = requests.post(NVIDIA_URL, headers=headers, json=payload, timeout=60)
#     r.raise_for_status()

#     return jsonify(r.json())

# if __name__ == "__main__":
#     app.run(host="0.0.0.0", port=9000, debug=True)

import os
import base64
import mimetypes
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS

NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY")
NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"

app = Flask(__name__)
CORS(app)

def image_to_data_url(path: str) -> str:
    mime, _ = mimetypes.guess_type(path)
    if mime is None:
        mime = "image/png"
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    return f"data:{mime};base64,{b64}"

@app.get("/health")
def health():
    return jsonify({"status": "ok"})

@app.post("/extract")
def extract():
    if not NVIDIA_API_KEY:
        return jsonify({"error": "missing NVIDIA_API_KEY env var"}), 500

    data = request.get_json(force=True, silent=True) or {}
    image_path = data.get("image_path")
    document_id = data.get("document_id")

    if not image_path or not os.path.exists(image_path):
        return jsonify({"error": "invalid image_path"}), 400

    image_url = image_to_data_url(image_path)

    # Keep prompt strict so you get predictable output for your workflow
    prompt = (
        "You are extracting information from a handwritten logistics document. "
        "Return ONLY valid JSON with keys: raw_text, language, confidence. "
        "confidence must be a number between 0 and 1."
    )

    payload = {
        "model": "mistralai/ministral-14b-instruct-2512",
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": image_url}},
                ],
            }
        ],
        "temperature": 0.0,
        "max_tokens": 512,
        "stream": False,
    }

    headers = {
        "Authorization": f"Bearer {NVIDIA_API_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    try:
        r = requests.post(NVIDIA_URL, headers=headers, json=payload, timeout=90)
        r.raise_for_status()
        resp = r.json()
    except Exception as e:
        return jsonify({"error": f"nvidia_call_failed: {str(e)}"}), 502

    # OpenAI style response: take the assistant content
    try:
        content = resp["choices"][0]["message"]["content"]
    except Exception:
        return jsonify({"error": "unexpected_response_format", "raw": resp}), 502

    # We asked for JSON only. Return it as a string, or you can json.loads it later.
    return jsonify({
        "document_id": document_id,
        "image_path": image_path,
        "model": payload["model"],
        "extraction": content
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9000, debug=True)
