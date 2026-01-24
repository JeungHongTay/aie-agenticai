"use client";

import { useState } from "react";

type WorkflowRun = {
  run_id: string;
  status: string;
  document_id: string;
  result?: any;
  error?: string;
};

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState<string>("");
  const [run, setRun] = useState<WorkflowRun | null>(null);

  const apiBase =
    process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

  console.log("API BASE:", apiBase);

  async function uploadAndRun() {
    if (!file) {
      setStatus("Select an image first.");
      return;
    }

    setRun(null);
    setStatus("Uploading...");

    try {
      const formData = new FormData();
      formData.append("file", file);

      const uploadRes = await fetch(`${apiBase}/upload`, {
        method: "POST",
        body: formData,
      });

      if (!uploadRes.ok) {
        const text = await uploadRes.text();
        throw new Error(text || "Upload failed");
      }

      const uploadData = await uploadRes.json();
      setStatus("Starting workflow...");

      const startRes = await fetch(`${apiBase}/workflows/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ document_id: uploadData.document_id }),
      });

      if (!startRes.ok) {
        const text = await startRes.text();
        throw new Error(text || "Start workflow failed");
      }

      const startData = await startRes.json();
      setStatus("Polling workflow status...");

      const runRes = await fetch(`${apiBase}/workflows/${startData.run_id}`);
      if (!runRes.ok) {
        const text = await runRes.text();
        throw new Error(text || "Failed to fetch workflow run");
      }

      const runData = (await runRes.json()) as WorkflowRun;
      setRun(runData);
      setStatus(`Done: ${runData.status}`);
    } catch (err: any) {
      setStatus(`Error: ${err.message || String(err)}`);
    }
  }

  return (
    <main style={{ maxWidth: 900, margin: "40px auto", padding: 16 }}>
      <h1 style={{ fontSize: 28, fontWeight: 700 }}>Agentic Logistics MVP</h1>
      <p style={{ marginTop: 8, opacity: 0.8 }}>
        Upload a handwritten document. Backend will run a mocked workflow for now.
      </p>

      <div
        style={{
          marginTop: 24,
          padding: 16,
          border: "1px solid #ddd",
          borderRadius: 12,
        }}
      >
        <input
          type="file"
          accept="image/*"
          onChange={(e) => setFile(e.target.files?.[0] || null)}
        />

        <button
          onClick={uploadAndRun}
          style={{
            marginLeft: 12,
            padding: "8px 14px",
            borderRadius: 10,
            border: "1px solid #333",
          }}
        >
          Upload and Run
        </button>

        <div style={{ marginTop: 12 }}>{status}</div>
        <div style={{ marginTop: 8, fontSize: 12, opacity: 0.7 }}>
          API base: {apiBase}
        </div>
      </div>

      {run && (
        <pre
          style={{
            marginTop: 24,
            padding: 16,
            background: "#f6f6f6",
            borderRadius: 12,
            overflowX: "auto",
          }}
        >
{JSON.stringify(run, null, 2)}
        </pre>
      )}
    </main>
  );
}
