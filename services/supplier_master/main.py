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
