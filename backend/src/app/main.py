import os
import uuid
from flask import Flask, request, jsonify
from flask_cors import CORS
import requests

def create_app():
    app = Flask(__name__)
    CORS(app)

    # uploads_dir = os.path.join(os.path.dirname(__file__), "..", "..", "uploads")
    # uploads_dir = os.path.abspath(uploads_dir)
    uploads_dir = "/shared/uploads"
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

    # @app.post("/workflows/start")
    # def start_workflow():
    #     data = request.get_json(force=True, silent=True) or {}
    #     document_id = data.get("document_id")
    #     if not document_id:
    #         return jsonify({"error": "missing document_id"}), 400

    #     run_id = str(uuid.uuid4())

    #     # Find the uploaded file by document_id (simple MVP approach)
    #     # This assumes filenames are "{document_id}{ext}" in uploads_dir.
    #     file_path = None
    #     for name in os.listdir(uploads_dir):
    #         if name.startswith(document_id):
    #             file_path = os.path.join(uploads_dir, name)
    #             break

    #     if not file_path:
    #         return jsonify({"error": "document file not found for document_id"}), 404

    #     # Call VLM service (stub for now)
    #     vlm_payload = {"document_id": document_id, "image_path": file_path}

    #     try:
    #         vlm_resp = requests.post("http://vlm:9000/extract", json=vlm_payload, timeout=30)
    #         vlm_resp.raise_for_status()
    #         vlm_data = vlm_resp.json()
    #     except Exception as e:
    #         runs[run_id] = {
    #             "run_id": run_id,
    #             "status": "failed",
    #             "document_id": document_id,
    #             "error": f"VLM extract failed: {str(e)}",
    #         }
    #         return jsonify({"run_id": run_id}), 200

    #     # Build workflow result using VLM output
    #     runs[run_id] = {
    #         "run_id": run_id,
    #         "status": "completed",
    #         "document_id": document_id,
    #         "result": {
    #             "message": "Workflow complete (VLM extraction integrated).",
    #             "vlm_extraction": vlm_data,
    #             "extracted_fields": {
    #                 "supplier": "mock supplier",
    #                 "delivery_note": "DN123",
    #                 "items": [
    #                     {"part_no": "P1001", "qty": 10},
    #                     {"part_no": "P2002", "qty": 5},
    #                 ],
    #             },
    #             "validation": {
    #                 "within_tolerance": True,
    #                 "mismatches": [],
    #             },
    #             "action": {
    #                 "type": "inventory_update",
    #                 "status": "applied",
    #             },
    #         },
    #     }
    @app.post("/workflows/start")
    def start_workflow():
        data = request.get_json(force=True, silent=True) or {}
        document_id = data.get("document_id")

        if not document_id:
            return jsonify({"error": "missing document_id"}), 400

        run_id = str(uuid.uuid4())

        # Shared uploads directory (must match docker-compose volume)
        uploads_dir = "/shared/uploads"

        # Locate uploaded file
        file_path = None
        for filename in os.listdir(uploads_dir):
            if filename.startswith(document_id):
                file_path = os.path.join(uploads_dir, filename)
                break

        if not file_path:
            return jsonify({"error": "document file not found for document_id"}), 404

        # --- Agentic step 1: Perception (VLM) ---
        vlm_payload = {
            "document_id": document_id,
            "image_path": file_path,
        }

        try:
            vlm_resp = requests.post(
                "http://vlm:9000/extract",
                json=vlm_payload,
                timeout=60,
            )
            vlm_resp.raise_for_status()
            vlm_data = vlm_resp.json()
        except Exception as e:
            runs[run_id] = {
                "run_id": run_id,
                "status": "failed",
                "document_id": document_id,
                "error": f"VLM extraction failed: {str(e)}",
            }
            return jsonify({"run_id": run_id}), 200

        # --- Agentic step 2: Reasoning + action (mocked for MVP) ---
        runs[run_id] = {
            "run_id": run_id,
            "status": "completed",
            "document_id": document_id,
            "result": {
                "message": "Workflow complete (VLM extraction integrated).",
                "vlm_extraction": vlm_data,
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


    #     return jsonify({"run_id": run_id})



    # this was the original that was working ===================================== [ MOCK WORKFLOW HARDCODED WITHOUT VLM]

    # @app.post("/workflows/start")
    # def start_workflow():
    #     data = request.get_json(force=True, silent=True) or {}
    #     document_id = data.get("document_id")
    #     if not document_id:
    #         return jsonify({"error": "missing document_id"}), 400

    #     run_id = str(uuid.uuid4())

    #     runs[run_id] = {
    #         "run_id": run_id,
    #         "status": "completed",
    #         "document_id": document_id,
    #         "result": {
    #             "message": "Mock workflow complete. Replace this with LangGraph later.",
    #             "extracted_fields": {
    #                 "supplier": "mock supplier",
    #                 "delivery_note": "DN123",
    #                 "items": [
    #                     {"part_no": "P1001", "qty": 10},
    #                     {"part_no": "P2002", "qty": 5},
    #                 ],
    #             },
    #             "validation": {
    #                 "within_tolerance": True,
    #                 "mismatches": [],
    #             },
    #             "action": {
    #                 "type": "inventory_update",
    #                 "status": "applied",
    #             },
    #         },
    #     }

    #     return jsonify({"run_id": run_id})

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
