import os
import uuid
from flask import Flask, request, jsonify
from flask_cors import CORS

def create_app():
    app = Flask(__name__)
    CORS(app)

    uploads_dir = os.path.join(os.path.dirname(__file__), "..", "..", "uploads")
    uploads_dir = os.path.abspath(uploads_dir)
    os.makedirs(uploads_dir, exist_ok=True)

    runs = {}

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.post("/upload")
    def upload():
        if "file" not in request.files:
            return jsonify({"error": "missing file field"}), 400

        f = request.files["file"]
        if f.filename == "":
            return jsonify({"error": "empty filename"}), 400

        doc_id = str(uuid.uuid4())
        ext = os.path.splitext(f.filename)[1].lower() or ".png"
        save_path = os.path.join(uploads_dir, f"{doc_id}{ext}")
        f.save(save_path)

        return jsonify({"document_id": doc_id, "path": save_path})

    @app.post("/workflows/start")
    def start_workflow():
        data = request.get_json(force=True, silent=True) or {}
        document_id = data.get("document_id")
        if not document_id:
            return jsonify({"error": "missing document_id"}), 400

        run_id = str(uuid.uuid4())

        runs[run_id] = {
            "run_id": run_id,
            "status": "completed",
            "document_id": document_id,
            "result": {
                "message": "Mock workflow complete. Replace this with LangGraph later.",
                "extracted_fields": {
                    "supplier": "mock supplier",
                    "delivery_note": "DN123",
                    "items": [
                        {"part_no": "P1001", "qty": 10},
                        {"part_no": "P2002", "qty": 5},
                    ],
                },
                "validation": {
                    "within_tolerance": True,
                    "mismatches": [],
                },
                "action": {
                    "type": "inventory_update",
                    "status": "applied",
                },
            },
        }

        return jsonify({"run_id": run_id})

    @app.get("/workflows/<run_id>")
    def get_workflow(run_id: str):
        run = runs.get(run_id)
        if not run:
            return jsonify({"error": "run not found"}), 404
        return jsonify(run)

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=8000, debug=True)
