from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Mock master data
SUPPLIERS = {
    "nick cotton": {"approved": False, "risk": "high", "country": "uk"},
    "abc metals": {"approved": True, "risk": "low", "country": "sg"},
    "malaysia fasteners": {"approved": True, "risk": "medium", "country": "my"},
}

@app.get("/health")
def health():
    return jsonify({"status": "ok"})

@app.get("/suppliers/<name>")
def get_supplier(name: str):
    key = name.strip().lower()
    data = SUPPLIERS.get(key)
    if not data:
        return jsonify({"exists": False, "approved": False, "risk": "unknown"}), 200
    return jsonify({"exists": True, **data}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9100, debug=True)
