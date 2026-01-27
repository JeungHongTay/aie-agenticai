# import os
# import uuid
# import requests
# from flask import Flask, request, jsonify
# from flask_cors import CORS

# from graph_workflow import build_graph


# def create_app():
#     app = Flask(__name__)
#     CORS(app)

#     uploads_dir = "/shared/uploads"
#     os.makedirs(uploads_dir, exist_ok=True)

#     runs = {}

#     # Build LangGraph ONCE at startup
#     graph = build_graph()

#     @app.get("/health")
#     def health():
#         return jsonify({"status": "ok"})

#     @app.post("/upload")
#     def upload():
#         if "file" not in request.files:
#             return jsonify({"error": "missing file field"}), 400

#         f = request.files["file"]
#         if not f or f.filename == "":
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

#         # locate uploaded file
#         file_path = None
#         for name in os.listdir(uploads_dir):
#             if name.startswith(document_id):
#                 file_path = os.path.join(uploads_dir, name)
#                 break

#         if not file_path or not os.path.exists(file_path):
#             runs[run_id] = {
#                 "run_id": run_id,
#                 "status": "failed",
#                 "error": "document file not found",
#             }
#             return jsonify({"run_id": run_id}), 200

#         # ---- Step 1: VLM perception ----
#         try:
#             vlm_resp = requests.post(
#                 "http://vlm:9000/extract",
#                 json={
#                     "document_id": document_id,
#                     "image_path": file_path,
#                 },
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
#             return jsonify({"run_id": run_id}), 200

#         raw_text = str(vlm_data.get("extraction", ""))
#         confidence = float(vlm_data.get("confidence", 1.0))

#         # ---- Step 2: LangGraph reasoning ----
#         try:
#             print("\n=== RUN START ===")
#             print("document_id:", document_id)
#             print("file_path:", file_path)
#             print("vlm_confidence:", confidence)
#             print("raw_text_preview:", (raw_text[:400] + "...") if len(raw_text) > 400 else raw_text)

#             graph_out = graph.invoke(
#                 {
#                     "document_id": document_id,
#                     "image_path": file_path,
#                     "raw_text": raw_text,
#                     "confidence": confidence,
#                 }
#             )

#             print("=== GRAPH OUT ===")
#             print("route:", graph_out.get("route"))
#             print("flags:", graph_out.get("flags", []))
#             print("required_fields:", graph_out.get("required_fields", []))
#             print("questions:", graph_out.get("questions", []))
#             res = graph_out.get("result") or {}
#             print("decision:", res.get("decision"))
#             print("explanation_preview:", (res.get("explanation","")[:300] + "...") if res.get("explanation") else "")
#             print("audit:", graph_out.get("audit", []))
#             print("=== RUN END ===\n")

#         except Exception as e:
#             runs[run_id] = {
#                 "run_id": run_id,
#                 "status": "failed",
#                 "error": f"LangGraph invoke failed: {str(e)}",
#             }
#             return jsonify({"run_id": run_id}), 200

#         # ---- Step 3: Store full graph state for resume ----
#         runs[run_id] = {
#             "run_id": run_id,
#             "status": "completed",
#             "document_id": document_id,
#             "result": {
#                 "vlm_extraction": vlm_data,
#                 "agentic_result": graph_out.get("result"),
#                 "flags": graph_out.get("flags", []),
#                 "audit": graph_out.get("audit", []),
#                 "required_fields": graph_out.get("required_fields", []),
#                 "questions": graph_out.get("questions", []),
#                 "raw_graph_state": graph_out,  # 👈 THIS IS IMPORTANT
#             },
#         }

#         return jsonify({"run_id": run_id})

#         def _base_state_from_prev(prev_state: dict) -> dict:
#         # """
#         # Keep only the durable fields that should survive a resume.
#         # Do NOT carry flags, required_fields, questions, route, result, audit.
#         # Those must be recomputed.
#         # """
#             keep_keys = [
#                 "document_id",
#                 "image_path",
#                 "raw_text",
#                 "confidence",
#                 "doc_type",
#                 "supplier",
#                 "location",
#                 "items",
#                 "language",
#             ]
#         return {k: prev_state.get(k) for k in keep_keys if k in prev_state}

#     @app.post("/workflows/<run_id>/answer")
#     def answer_workflow(run_id: str):
#         run = runs.get(run_id)
#         if not run:
#             return jsonify({"error": "run not found"}), 404

#         body = request.get_json(force=True, silent=True) or {}

#         # Accept both shapes:
#         # 1) { "location": "jurong" }
#         # 2) { "inputs": { "location": "jurong" } }
#         data = body.get("inputs") if isinstance(body.get("inputs"), dict) else body

#         prev_result = run.get("result") or {}
#         prev_state = prev_result.get("raw_graph_state") or {}
#         if not prev_state:
#             return jsonify({"error": "no saved graph state"}), 400

#         # IMPORTANT: rebuild clean state, do not reuse old derived fields
#         merged_state = _base_state_from_prev(prev_state)

#         # Merge user answers
#         if "location" in data and data["location"] is not None:
#             merged_state["location"] = str(data["location"]).strip()

#         if "supplier" in data and data["supplier"] is not None:
#             merged_state["supplier"] = str(data["supplier"]).strip()

#         # Re run graph
#         print("\n=== RUN RESUME ===")
#         print("run_id:", run_id)
#         print("user_inputs:", data)
#         print("merged_state_keys:", list(merged_state.keys()))
#         print("merged_location:", merged_state.get("location"))
#         print("merged_supplier:", merged_state.get("supplier"))

#         try:
#             graph_out = graph.invoke(merged_state)
#         except Exception as e:
#             run["status"] = "failed"
#             run["error"] = f"LangGraph invoke failed on resume: {str(e)}"
#             runs[run_id] = run
#             return jsonify(run), 200

#         run["status"] = "completed"
#         run["result"] = {
#             "vlm_extraction": prev_result.get("vlm_extraction"),
#             "agentic_result": graph_out.get("result"),
#             "flags": graph_out.get("flags", []),
#             "audit": graph_out.get("audit", []),
#             "required_fields": graph_out.get("required_fields", []),
#             "questions": graph_out.get("questions", []),
#             "raw_graph_state": graph_out,
#         }
#         runs[run_id] = run
#         return jsonify(run)


#     # @app.post("/workflows/<run_id>/answer")
#     # def answer_workflow(run_id: str):
#     #     run = runs.get(run_id)
#     #     if not run:
#     #         return jsonify({"error": "run not found"}), 404

#     #     body = request.get_json(force=True, silent=True) or {}

#     #     # Accept both shapes:
#     #     # 1) { "location": "jurong" }
#     #     # 2) { "inputs": { "location": "jurong" } }
#     #     data = body.get("inputs") if isinstance(body.get("inputs"), dict) else body

#     #     prev_result = run.get("result") or {}
#     #     prev_state = prev_result.get("raw_graph_state") or {}

#     #     if not prev_state:
#     #         return jsonify({"error": "no saved graph state"}), 400

#     #     merged_state = dict(prev_state)

#     #     # Merge user answers
#     #     if "location" in data and data["location"] is not None:
#     #         merged_state["location"] = str(data["location"]).strip()

#     #     if "supplier" in data and data["supplier"] is not None:
#     #         merged_state["supplier"] = str(data["supplier"]).strip()

#     #     # Re run graph
#     #     print("\n=== RUN RESUME ===")
#     #     print("run_id:", run_id)
#     #     print("user_inputs:", data)
#     #     print("merged_location:", merged_state.get("location"))
#     #     print("merged_supplier:", merged_state.get("supplier"))

#     #     graph_out = graph.invoke(merged_state)

#     #     # Overwrite stored run result in the same UI friendly format
#     #     run["status"] = "completed"
#     #     run["result"] = {
#     #         "vlm_extraction": prev_result.get("vlm_extraction"),
#     #         "agentic_result": graph_out.get("result"),
#     #         "flags": graph_out.get("flags", []),
#     #         "audit": graph_out.get("audit", []),
#     #         "required_fields": graph_out.get("required_fields", []),
#     #         "questions": graph_out.get("questions", []),
#     #         "raw_graph_state": graph_out,
#     #     }
#     #     runs[run_id] = run

#     #     return jsonify(run)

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
import os
import uuid
import threading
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

    # Build LangGraph once
    graph = build_graph()

    def _find_uploaded_file(document_id: str) -> str | None:
        try:
            for name in os.listdir(uploads_dir):
                if name.startswith(document_id):
                    p = os.path.join(uploads_dir, name)
                    if os.path.exists(p):
                        return p
        except Exception:
            return None
        return None

    def _run_workflow_async(run_id: str, document_id: str):
        try:
            runs[run_id]["status"] = "running"
            runs[run_id]["document_id"] = document_id

            file_path = _find_uploaded_file(document_id)
            if not file_path:
                runs[run_id]["status"] = "failed"
                runs[run_id]["error"] = "document file not found"
                return

            # Step 1: VLM perception
            try:
                vlm_resp = requests.post(
                    "http://vlm:9000/extract",
                    json={"document_id": document_id, "image_path": file_path},
                    timeout=(5, 120),
                )
                vlm_resp.raise_for_status()
                vlm_data = vlm_resp.json()
            except Exception as e:
                runs[run_id]["status"] = "failed"
                runs[run_id]["error"] = f"VLM extraction failed: {str(e)}"
                return

            raw_text = str(vlm_data.get("extraction", ""))
            confidence = float(vlm_data.get("confidence", 1.0))

            # Step 2: LangGraph reasoning (this calls LLM inside graph_workflow)
            try:
                print("\n=== RUN START ===")
                print("run_id:", run_id)
                print("document_id:", document_id)
                print("file_path:", file_path)
                print("vlm_confidence:", confidence)
                print("raw_text_preview:", (raw_text[:400] + "...") if len(raw_text) > 400 else raw_text)

                graph_out = graph.invoke(
                    {
                        "document_id": document_id,
                        "image_path": file_path,
                        "raw_text": raw_text,
                        "confidence": confidence,
                    }
                )

                print("=== GRAPH OUT ===")
                print("route:", graph_out.get("route"))
                print("flags:", graph_out.get("flags", []))
                print("required_fields:", graph_out.get("required_fields", []))
                print("questions:", graph_out.get("questions", []))
                res = graph_out.get("result") or {}
                print("decision:", res.get("decision"))
                print("explanation_preview:", (res.get("explanation", "")[:300] + "...") if res.get("explanation") else "")
                print("audit:", graph_out.get("audit", []))
                print("=== RUN END ===\n")

            except Exception as e:
                runs[run_id]["status"] = "failed"
                runs[run_id]["error"] = f"LangGraph invoke failed: {str(e)}"
                return

            # Step 3: Store result
            runs[run_id]["status"] = "completed"
            runs[run_id]["result"] = {
                "vlm_extraction": vlm_data,
                "agentic_result": graph_out.get("result"),
                "flags": graph_out.get("flags", []),
                "audit": graph_out.get("audit", []),
                "required_fields": graph_out.get("required_fields", []),
                "questions": graph_out.get("questions", []),
                "raw_graph_state": graph_out,
            }

        except Exception as e:
            runs[run_id]["status"] = "failed"
            runs[run_id]["error"] = f"workflow crashed: {str(e)}"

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
        runs[run_id] = {
            "run_id": run_id,
            "status": "queued",
            "document_id": document_id,
        }

        t = threading.Thread(target=_run_workflow_async, args=(run_id, document_id), daemon=True)
        t.start()

        # Return immediately so Next proxy does not hang up
        return jsonify({"run_id": run_id}), 200

    @app.post("/workflows/<run_id>/answer")
    def answer_workflow(run_id: str):
        run = runs.get(run_id)
        if not run:
            return jsonify({"error": "run not found"}), 404

        body = request.get_json(force=True, silent=True) or {}
        data = body.get("inputs") if isinstance(body.get("inputs"), dict) else body

        prev_result = run.get("result") or {}
        prev_state = prev_result.get("raw_graph_state") or {}
        if not prev_state:
            return jsonify({"error": "no saved graph state"}), 400

        merged_state = dict(prev_state)

        if "location" in data and data["location"] is not None:
            merged_state["location"] = str(data["location"]).strip()

        if "supplier" in data and data["supplier"] is not None:
            merged_state["supplier"] = str(data["supplier"]).strip()

        try:
            print("\n=== RUN RESUME ===")
            print("run_id:", run_id)
            print("user_inputs:", data)
            print("merged_location:", merged_state.get("location"))
            print("merged_supplier:", merged_state.get("supplier"))

            graph_out = graph.invoke(merged_state)
        except Exception as e:
            run["status"] = "failed"
            run["error"] = f"LangGraph resume failed: {str(e)}"
            runs[run_id] = run
            return jsonify(run), 200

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

        return jsonify(run), 200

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
