# import os
# import uuid
# from flask import Flask, request, jsonify
# from flask_cors import CORS
# import requests
# from backend.src.app.graph_workflow import build_graph


# def create_app():
#     app = Flask(__name__)
#     CORS(app)

#     # uploads_dir = os.path.join(os.path.dirname(__file__), "..", "..", "uploads")
#     # uploads_dir = os.path.abspath(uploads_dir)
#     uploads_dir = "/shared/uploads"
#     os.makedirs(uploads_dir, exist_ok=True)

#     runs = {}

#     @app.get("/health")
#     def health():
#         return jsonify({"status": "ok"})

#     @app.post("/upload")
#     def upload():
#         if "file" not in request.files:
#             return jsonify({"error": "missing file field"}), 400

#         f = request.files["file"]
#         if f.filename == "":
#             return jsonify({"error": "empty filename"}), 400

#         doc_id = str(uuid.uuid4())
#         ext = os.path.splitext(f.filename)[1].lower() or ".png"
#         save_path = os.path.join(uploads_dir, f"{doc_id}{ext}")
#         f.save(save_path)

#         return jsonify({"document_id": doc_id, "path": save_path})

#     @app.post("/workflows/start")
#     def start_workflow():
#         data = request.get_json(force=True, silent=True) or {}
#         document_id = data.get("document_id")

#         if not document_id:
#             return jsonify({"error": "missing document_id"}), 400

#         run_id = str(uuid.uuid4())

#         # Shared uploads directory (must match docker-compose volume)
#         uploads_dir = "/shared/uploads"

#         # Locate uploaded file
#         file_path = None
#         for filename in os.listdir(uploads_dir):
#             if filename.startswith(document_id):
#                 file_path = os.path.join(uploads_dir, filename)
#                 break

#         if not file_path:
#             return jsonify({"error": "document file not found for document_id"}), 404

#         # --- Agentic step 1: Perception (VLM) ---
#         vlm_payload = {
#             "document_id": document_id,
#             "image_path": file_path,
#         }

#         try:
#             vlm_resp = requests.post(
#                 "http://vlm:9000/extract",
#                 json=vlm_payload,
#                 timeout=60,
#             )
#             vlm_resp.raise_for_status()
#             vlm_data = vlm_resp.json()
#         except Exception as e:
#             runs[run_id] = {
#                 "run_id": run_id,
#                 "status": "failed",
#                 "document_id": document_id,
#                 "error": f"VLM extraction failed: {str(e)}",
#             }
#             return jsonify({"run_id": run_id}), 200

#         # --- Agentic step 2: Reasoning + action (mocked for MVP) ---
#         runs[run_id] = {
#             "run_id": run_id,
#             "status": "completed",
#             "document_id": document_id,
#             "result": {
#                 "message": "Workflow complete (VLM extraction integrated).",
#                 "vlm_extraction": vlm_data,
#                 "extracted_fields": {
#                     "supplier": "mock supplier",
#                     "delivery_note": "DN123",
#                     "items": [
#                         {"part_no": "P1001", "qty": 10},
#                         {"part_no": "P2002", "qty": 5},
#                     ],
#                 },
#                 "validation": {
#                     "within_tolerance": True,
#                     "mismatches": [],
#                 },
#                 "action": {
#                     "type": "inventory_update",
#                     "status": "applied",
#                 },
#             },
#         }

#         return jsonify({"run_id": run_id})


#     @app.get("/workflows/<run_id>")
#     def get_workflow(run_id: str):
#         run = runs.get(run_id)
#         if not run:
#             return jsonify({"error": "run not found"}), 404
#         return jsonify(run)

#     return app

# if __name__ == "__main__":
#     app = create_app()
#     app.run(host="0.0.0.0", port=8000, debug=True)
# import os
# import uuid
# import requests
# from flask import Flask, request, jsonify
# from flask_cors import CORS

# from graph_workflow import build_graph  # ✅ FIXED IMPORT


# def create_app():
#     app = Flask(__name__)
#     CORS(app)

#     uploads_dir = "/shared/uploads"
#     os.makedirs(uploads_dir, exist_ok=True)

#     runs = {}

#     # Build LangGraph ONCE
#     graph = build_graph()

#     @app.get("/health")
#     def health():
#         return jsonify({"status": "ok"})

#     @app.post("/upload")
#     def upload():
#         if "file" not in request.files:
#             return jsonify({"error": "missing file field"}), 400

#         f = request.files["file"]
#         if f.filename == "":
#             return jsonify({"error": "empty filename"}), 400

#         doc_id = str(uuid.uuid4())
#         ext = os.path.splitext(f.filename)[1].lower() or ".png"
#         save_path = os.path.join(uploads_dir, f"{doc_id}{ext}")
#         f.save(save_path)

#         return jsonify({"document_id": doc_id})

#     @app.post("/workflows/start")
#     def start_workflow():
#         data = request.get_json(force=True, silent=True) or {}
#         document_id = data.get("document_id")

#         if not document_id:
#             return jsonify({"error": "missing document_id"}), 400

#         run_id = str(uuid.uuid4())

#         file_path = None
#         for name in os.listdir(uploads_dir):
#             if name.startswith(document_id):
#                 file_path = os.path.join(uploads_dir, name)
#                 break

#         if not file_path:
#             return jsonify({"error": "document file not found"}), 404

#         # ---- VLM perception ----
#         try:
#             vlm_resp = requests.post(
#                 "http://vlm:9000/extract",
#                 json={"document_id": document_id, "image_path": file_path},
#                 timeout=60,
#             )
#             vlm_resp.raise_for_status()
#             vlm_data = vlm_resp.json()
#         except Exception as e:
#             runs[run_id] = {
#                 "run_id": run_id,
#                 "status": "failed",
#                 "error": f"VLM extraction failed: {str(e)}",
#             }
#             return jsonify({"run_id": run_id})

#         raw_text = str(vlm_data.get("extraction", ""))

#         # ---- LangGraph reasoning ----
#         graph_out = graph.invoke({
#             "document_id": document_id,
#             "raw_text": raw_text,
#         })

#         runs[run_id] = {
#             "run_id": run_id,
#             "status": "completed",
#             "document_id": document_id,
#             "result": graph_out,
#         }

#         return jsonify({"run_id": run_id})

#     @app.get("/workflows/<run_id>")
#     def get_workflow(run_id):
#         run = runs.get(run_id)
#         if not run:
#             return jsonify({"error": "run not found"}), 404
#         return jsonify(run)

#     return app


# if __name__ == "__main__":
#     app = create_app()
#     app.run(host="0.0.0.0", port=8000, debug=True)
import os
import uuid
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS

from graph_workflow import build_graph


def create_app():
    app = Flask(__name__)
    CORS(app)

    uploads_dir = "/shared/uploads"
    os.makedirs(uploads_dir, exist_ok=True)

    runs = {}

    # Build LangGraph ONCE at startup
    graph = build_graph()

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.post("/upload")
    def upload():
        if "file" not in request.files:
            return jsonify({"error": "missing file field"}), 400

        f = request.files["file"]
        if not f or f.filename == "":
            return jsonify({"error": "empty filename"}), 400

        doc_id = str(uuid.uuid4())
        ext = os.path.splitext(f.filename)[1].lower() or ".png"
        save_path = os.path.join(uploads_dir, f"{doc_id}{ext}")
        f.save(save_path)

        return jsonify({"document_id": doc_id})

    @app.post("/workflows/start")
    def start_workflow():
        data = request.get_json(force=True, silent=True) or {}
        document_id = data.get("document_id")

        if not document_id:
            return jsonify({"error": "missing document_id"}), 400

        run_id = str(uuid.uuid4())

        # locate uploaded file
        file_path = None
        for name in os.listdir(uploads_dir):
            if name.startswith(document_id):
                file_path = os.path.join(uploads_dir, name)
                break

        if not file_path or not os.path.exists(file_path):
            runs[run_id] = {
                "run_id": run_id,
                "status": "failed",
                "error": "document file not found",
            }
            return jsonify({"run_id": run_id}), 200

        # ---- Step 1: VLM perception ----
        try:
            vlm_resp = requests.post(
                "http://vlm:9000/extract",
                json={
                    "document_id": document_id,
                    "image_path": file_path,
                },
                timeout=60,
            )
            vlm_resp.raise_for_status()
            vlm_data = vlm_resp.json()
        except Exception as e:
            runs[run_id] = {
                "run_id": run_id,
                "status": "failed",
                "error": f"VLM extraction failed: {str(e)}",
            }
            return jsonify({"run_id": run_id}), 200

        raw_text = str(vlm_data.get("extraction", ""))
        confidence = float(vlm_data.get("confidence", 1.0))

        # ---- Step 2: LangGraph reasoning ----
        try:
            graph_out = graph.invoke(
                {
                    "document_id": document_id,
                    "image_path": file_path,
                    "raw_text": raw_text,
                    "confidence": confidence,
                }
            )
        except Exception as e:
            runs[run_id] = {
                "run_id": run_id,
                "status": "failed",
                "error": f"LangGraph invoke failed: {str(e)}",
            }
            return jsonify({"run_id": run_id}), 200

        # ---- Step 3: Store full graph state for resume ----
        runs[run_id] = {
            "run_id": run_id,
            "status": "completed",
            "document_id": document_id,
            "result": {
                "vlm_extraction": vlm_data,
                "agentic_result": graph_out.get("result"),
                "flags": graph_out.get("flags", []),
                "audit": graph_out.get("audit", []),
                "required_fields": graph_out.get("required_fields", []),
                "questions": graph_out.get("questions", []),
                "raw_graph_state": graph_out,  # 👈 THIS IS IMPORTANT
            },
        }

        return jsonify({"run_id": run_id})
    
    
    @app.post("/workflows/<run_id>/answer")
    def answer_workflow(run_id: str):
        run = runs.get(run_id)
        if not run:
            return jsonify({"error": "run not found"}), 404

        body = request.get_json(force=True, silent=True) or {}

        # Accept both shapes:
        # 1) { "location": "jurong" }
        # 2) { "inputs": { "location": "jurong" } }
        data = body.get("inputs") if isinstance(body.get("inputs"), dict) else body

        prev_result = run.get("result") or {}
        prev_state = prev_result.get("raw_graph_state") or {}

        if not prev_state:
            return jsonify({"error": "no saved graph state"}), 400

        merged_state = dict(prev_state)

        # Merge user answers
        if "location" in data and data["location"] is not None:
            merged_state["location"] = str(data["location"]).strip()

        if "supplier" in data and data["supplier"] is not None:
            merged_state["supplier"] = str(data["supplier"]).strip()

        # Re run graph
        graph_out = graph.invoke(merged_state)

        # Overwrite stored run result in the same UI friendly format
        run["status"] = "completed"
        run["result"] = {
            "vlm_extraction": prev_result.get("vlm_extraction"),
            "agentic_result": graph_out.get("result"),
            "flags": graph_out.get("flags", []),
            "audit": graph_out.get("audit", []),
            "required_fields": graph_out.get("required_fields", []),
            "questions": graph_out.get("questions", []),
            "raw_graph_state": graph_out,
        }
        runs[run_id] = run

        return jsonify(run)

    # @app.post("/workflows/<run_id>/answer")
    # def answer_workflow(run_id: str):
    #     run = runs.get(run_id)
    #     if not run:
    #         return jsonify({"error": "run not found"}), 404

    #     data = request.get_json(force=True, silent=True) or {}

    #     prev_result = run.get("result") or {}
    #     prev_state = prev_result.get("raw_graph_state") or {}

    #     if not prev_state:
    #         return jsonify({"error": "no saved graph state"}), 400

    #     # merge user answers into previous graph state
    #     merged_state = dict(prev_state)

    #     if "location" in data:
    #         merged_state["location"] = str(data["location"]).strip()

    #     if "supplier" in data:
    #         merged_state["supplier"] = str(data["supplier"]).strip()

    #     # re run graph
    #     graph_out = graph.invoke(merged_state)

    #     run["status"] = "completed"
    #     run["result"] = {
    #         "vlm_extraction": prev_result.get("vlm_extraction"),
    #         "agentic_result": graph_out.get("result"),
    #         "flags": graph_out.get("flags", []),
    #         "audit": graph_out.get("audit", []),
    #         "required_fields": graph_out.get("required_fields", []),
    #         "questions": graph_out.get("questions", []),
    #         "raw_graph_state": graph_out,
    #     }
    #     runs[run_id] = run

    #     return jsonify(run)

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
