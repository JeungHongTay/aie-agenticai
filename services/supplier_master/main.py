import json
import os
import re
from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

SUPPLIERS_PATH = os.environ.get("SUPPLIERS_JSON", "/app/suppliers.json")

SUPPLIERS = {}
LOAD_ERROR = None


def normalize_name(s: str) -> str:
    if not s:
        return ""
    s = s.strip().lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def load_suppliers():
    global SUPPLIERS, LOAD_ERROR

    try:
        with open(SUPPLIERS_PATH, "r", encoding="utf-8") as f:
            raw = json.load(f)

        suppliers = raw.get("suppliers", raw)

        normalized = {}
        for k, v in suppliers.items():
            nk = normalize_name(k)
            if not nk:
                continue
            normalized[nk] = v

            aliases = v.get("aliases", [])
            for a in aliases:
                na = normalize_name(a)
                if na:
                    normalized[na] = v

        SUPPLIERS = normalized
        LOAD_ERROR = None

    except Exception as e:
        SUPPLIERS = {}
        LOAD_ERROR = f"{type(e).__name__}: {e}"


load_suppliers()


@app.get("/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "suppliers_json": SUPPLIERS_PATH,
            "supplier_count": len(SUPPLIERS),
            "load_error": LOAD_ERROR,
        }
    )


@app.get("/suppliers/<name>")
def get_supplier(name: str):
    key = normalize_name(name)
    data = SUPPLIERS.get(key)

    if not data:
        return jsonify({"exists": False, "approved": False, "risk": "unknown"}), 200

    return jsonify({"exists": True, **data}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9100, debug=True)

# import json
# import os
# from typing import Any, Dict

# from flask import Flask, jsonify, request
# from flask_cors import CORS

# app = Flask(__name__)
# CORS(app)

# # Option A
# # Supplier Master is the authority and loads suppliers from a JSON file.
# #
# # Default path expects you to mount the backend policies folder into this container
# # for example mount: ./backend/src/app/policies -> /app/policies
# SUPPLIERS_JSON_PATH = os.getenv("SUPPLIERS_JSON", "/app/suppliers.json")

# SUPPLIERS: Dict[str, Dict[str, Any]] = {}
# LOAD_ERROR: str | None = None


# def _norm_name(s: str) -> str:
#     return (s or "").strip().lower()


# def load_suppliers() -> None:
#     global SUPPLIERS, LOAD_ERROR
#     LOAD_ERROR = None
#     SUPPLIERS = {}

#     try:
#         with open(SUPPLIERS_JSON_PATH, "r", encoding="utf-8") as f:
#             data = json.load(f)

#         # Accept either of these shapes:
#         # A) { "abc metals": { "approved": true, "risk": "...", "country": "..." }, ... }
#         # B) { "suppliers": { "abc metals": {...}, ... } }
#         if isinstance(data, dict) and "suppliers" in data and isinstance(data["suppliers"], dict):
#             data = data["suppliers"]

#         if not isinstance(data, dict):
#             raise ValueError("suppliers.json must be a JSON object mapping supplier_name -> info")

#         for name, info in data.items():
#             key = _norm_name(str(name))
#             if not key:
#                 continue
#             if not isinstance(info, dict):
#                 info = {}

#             approved = bool(info.get("approved", False))
#             risk = str(info.get("risk", "unknown")).strip().lower() or "unknown"
#             country = str(info.get("country", "unknown")).strip().lower() or "unknown"

#             SUPPLIERS[key] = {
#                 "approved": approved,
#                 "risk": risk,
#                 "country": country,
#                 "canonical_name": str(info.get("canonical_name", name)).strip() or str(name).strip(),
#             }

#     except Exception as e:
#         LOAD_ERROR = f"failed_to_load_suppliers_json: {type(e).__name__}: {e}"
#         # Keep SUPPLIERS empty, service still runs, but lookups will return exists=false


# # Load once at startup
# load_suppliers()


# @app.get("/health")
# def health():
#     return jsonify(
#         {
#             "status": "ok",
#             "suppliers_json": SUPPLIERS_JSON_PATH,
#             "supplier_count": len(SUPPLIERS),
#             "load_error": LOAD_ERROR,
#         }
#     )


# @app.post("/reload")
# def reload_data():
#     # Helpful for dev, you can remove in final demo if you want
#     load_suppliers()
#     return jsonify(
#         {
#             "status": "ok",
#             "supplier_count": len(SUPPLIERS),
#             "load_error": LOAD_ERROR,
#         }
#     )


# @app.get("/suppliers/<name>")
# def get_supplier(name: str):
#     key = _norm_name(name)
#     data = SUPPLIERS.get(key)

#     if not data:
#         return jsonify({"exists": False, "approved": False, "risk": "unknown"}), 200

#     return jsonify({"exists": True, **data}), 200


# @app.get("/suppliers")
# def list_suppliers():
#     # Optional helper endpoint so you can verify what loaded
#     limit = int(request.args.get("limit", "200"))
#     out = []
#     for k, v in list(SUPPLIERS.items())[:limit]:
#         out.append({"key": k, **v})
#     return jsonify({"count": len(SUPPLIERS), "suppliers": out})


# if __name__ == "__main__":
#     app.run(host="0.0.0.0", port=9100, debug=True)
