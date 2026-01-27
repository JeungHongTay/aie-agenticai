// "use client";

// import React, { useMemo, useState } from "react";
// import {
//   Upload,
//   Play,
//   CheckCircle2,
//   AlertTriangle,
//   XCircle,
//   FileText,
//   MapPin,
//   Package,
//   ChevronDown,
//   Loader2,
//   Sparkles,
//   Shield,
// } from "lucide-react";



// type AgentAction = {
//   type: string;
//   status: string;
// };

// type AgenticResult = {
//   decision: "approved" | "needs_review" | "rejected";
//   reasons: string[];
//   action: AgentAction;
// };

// type Question = {
//   field: string;
//   prompt: string;
//   type: "select" | "text";
//   options?: string[];
// };

// type GraphState = {
//   supplier?: string;
//   location?: string;
//   items?: Array<{ desc: string; qty: number }>;
// };

// type WorkflowResult = {
//   agentic_result?: AgenticResult;
//   flags?: string[];
//   audit?: string[];
//   questions?: Question[];
//   raw_graph_state?: GraphState;
// };

// type WorkflowRun = {
//   run_id: string;
//   status: string;
//   document_id: string;
//   result?: WorkflowResult;
//   error?: string;
// };

// /* ---------------- Helpers ---------------- */

// function title(s: string) {
//   return s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
// }

// /* ---------------- UI ---------------- */

// export default function Home() {
//   const apiBase = "/api";

//   const [file, setFile] = useState<File | null>(null);
//   const [run, setRun] = useState<WorkflowRun | null>(null);
//   const [status, setStatus] = useState("");
//   const [loading, setLoading] = useState(false);
//   const [rawOpen, setRawOpen] = useState(false);

//   // for answering questions
//   const [locationAnswer, setLocationAnswer] = useState("");

//   const agent = run?.result?.agentic_result;
//   const flags = run?.result?.flags || [];
//   const audit = run?.result?.audit || [];
//   const graph = run?.result?.raw_graph_state || {};

//   const decision = run?.result?.agentic_result?.decision;
//   const reasons = run?.result?.agentic_result?.reasons ?? [];
//   const action = run?.result?.agentic_result?.action;
//   const questions = run?.result?.questions ?? [];


//   const badgeVariant = useMemo(() => {
//     if (!decision) return "neutral";
//     if (decision === "approved") return "success";
//     if (decision === "needs_review") return "warn";
//     return "danger";
//   }, [decision]);

//   const locationQuestion = questions.find((q) => q.field === "location");

//   const explanation =
//   (run?.result as any)?.result?.explanation ||
//   (run as any)?.result?.agentic_result?.explanation ||
//   "";


//   /* ---------------- Actions ---------------- */

//   async function uploadAndRun() {
//     if (!file) return;

//     setLoading(true);
//     setStatus("Uploading document...");
//     setRun(null);

//     try {
//       const form = new FormData();
//       form.append("file", file);

//       const uploadRes = await fetch(`${apiBase}/upload`, {
//         method: "POST",
//         body: form,
//       });
//       if (!uploadRes.ok) throw new Error("Upload failed");

//       const { document_id } = await uploadRes.json();

//       setStatus("Running agent...");
//       const startRes = await fetch(`${apiBase}/workflows/start`, {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({ document_id }),
//       });
//       if (!startRes.ok) throw new Error("Workflow start failed");

//       const { run_id } = await startRes.json();

//       const runRes = await fetch(`${apiBase}/workflows/${run_id}`);
//       const data = (await runRes.json()) as WorkflowRun;

//       setRun(data);
//       setStatus("Completed");
//     } catch (e: any) {
//       setStatus(`Error: ${e.message}`);
//     } finally {
//       setLoading(false);
//     }
//   }

//   async function submitAnswer() {
//     if (!run || !locationAnswer) return;

//     setLoading(true);
//     setStatus("Submitting answer...");

//     try {
//       const res = await fetch(
//         `${apiBase}/workflows/${run.run_id}/answer`,
//         {
//           method: "POST",
//           headers: { "Content-Type": "application/json" },
//           body: JSON.stringify({ location: locationAnswer }),
//         }
//       );

//       if (!res.ok) throw new Error("Answer submit failed");

//       const updated = (await res.json()) as WorkflowRun;
//       setRun(updated);
//       setStatus("Decision updated");
//     } catch (e: any) {
//       setStatus(`Error: ${e.message}`);
//     } finally {
//       setLoading(false);
//     }
//   }

//   /* ---------------- Render ---------------- */

//   return (
//     <main className="min-h-screen bg-background">
//       {/* Header */}
//       <header className="border-b bg-card/50">
//         <div className="max-w-6xl mx-auto px-6 py-4 flex justify-between">
//           <div className="flex items-center gap-3">
//             <Sparkles className="w-5 h-5 text-accent" />
//             <div>
//               <div className="font-bold">DELL AIENG</div>
//               <div className="text-xs text-muted-foreground">
//                 Agentic Ingestion MVP
//               </div>
//             </div>
//           </div>
//           <span className="text-xs px-3 py-1 rounded-full border">
//             On-Prem Demo
//           </span>
//         </div>
//       </header>

//       <div className="max-w-6xl mx-auto px-6 py-8 grid lg:grid-cols-2 gap-6">
//         {/* LEFT */}
//         <div className="border rounded-xl p-6 bg-card">
//           <h2 className="font-semibold mb-4">Document Ingestion</h2>

//           <input
//             type="file"
//             accept="image/*"
//             onChange={(e) => setFile(e.target.files?.[0] || null)}
//           />

//           <button
//             onClick={uploadAndRun}
//             disabled={loading}
//             className="mt-4 w-full flex items-center justify-center gap-2 bg-primary text-primary-foreground px-4 py-2 rounded-lg"
//           >
//             {loading ? <Loader2 className="animate-spin" /> : <Play />}
//             Run Agent
//           </button>

//           <div className="mt-3 text-sm">{status}</div>

//           {graph && (
//             <div className="mt-6">
//               <div className="font-semibold mb-2">Extracted</div>
//               <div className="text-sm">Supplier: {graph.supplier || "—"}</div>
//               <div className="text-sm">Location: {graph.location || "—"}</div>
//               {graph.items && (
//                 <ul className="mt-2 text-sm">
//                   {graph.items.map((it, i) => (
//                     <li key={i}>
//                       {it.desc} × {it.qty}
//                     </li>
//                   ))}
//                 </ul>
//               )}
//             </div>
//           )}

//           {explanation && (
//             <div className="mb-6 p-4 rounded-lg border border-border bg-secondary/50">
//               <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">
//                 LLM Explanation
//               </div>
//               <p className="text-sm text-foreground whitespace-pre-wrap">{explanation}</p>
//             </div>
//           )}

//         </div>

//         {/* RIGHT */}
//         <div className="border rounded-xl p-6 bg-card">
//           <h2 className="font-semibold mb-4 flex items-center gap-2">
//             <Shield className="w-4 h-4" /> Decision
//           </h2>

//           <div className="mb-4 font-semibold">
//             {decision ? title(decision) : "Pending"}
//           </div>

//           {agent && (
//             <>
//               <div className="mb-3 text-sm">
//                 Action: {title(agent.action.type)} (
//                 {title(agent.action.status)})
//               </div>

//               <div className="mb-3">
//                 Reasons:
//                 <ul className="list-disc pl-5 text-sm">
//                   {agent.reasons.map((r, i) => (
//                     <li key={i}>{title(r)}</li>
//                   ))}
//                 </ul>
//               </div>
//             </>
//           )}

//           {locationQuestion && (
//             <div className="mt-4 border rounded-lg p-4">
//               <div className="text-sm font-semibold mb-2">
//                 {locationQuestion.prompt}
//               </div>
//               <select
//                 className="w-full border p-2 rounded"
//                 value={locationAnswer}
//                 onChange={(e) => setLocationAnswer(e.target.value)}
//               >
//                 <option value="">Select</option>
//                 {locationQuestion.options?.map((o) => (
//                   <option key={o} value={o}>
//                     {o}
//                   </option>
//                 ))}
//               </select>

//               <button
//                 onClick={submitAnswer}
//                 disabled={!locationAnswer || loading}
//                 className="mt-3 w-full bg-accent text-accent-foreground px-4 py-2 rounded"
//               >
//                 Submit Answer
//               </button>
//             </div>
//           )}

//           <div className="mt-6">
//             <button
//               onClick={() => setRawOpen(!rawOpen)}
//               className="text-sm flex items-center gap-2"
//             >
//               Raw Output <ChevronDown />
//             </button>
//             {rawOpen && (
//               <pre className="mt-2 text-xs border p-3 rounded overflow-x-auto">
//                 {JSON.stringify(run, null, 2)}
//               </pre>
//             )}
//           </div>
//         </div>
//       </div>
//     </main>
//   );
// }



"use client";

import React, { useMemo, useState } from "react";
import {
  Play,
  ChevronDown,
  Loader2,
  Sparkles,
  Shield,
} from "lucide-react";

type AgentAction = {
  type: string;
  status: string;
};

type AgenticResult = {
  decision: "approved" | "needs_review" | "rejected";
  reasons: string[];
  action: AgentAction;
  explanation?: string;
};

type Question = {
  field: string;
  prompt: string;
  type: "select" | "text";
  options?: string[];
};

type GraphState = {
  supplier?: string;
  location?: string;
  items?: Array<{ desc: string; qty: number }>;
};

type WorkflowResult = {
  agentic_result?: AgenticResult;
  flags?: string[];
  audit?: string[];
  questions?: Question[];
  raw_graph_state?: GraphState;
};

type WorkflowRun = {
  run_id: string;
  status: string;
  document_id: string;
  result?: WorkflowResult;
  error?: string;
};

function title(s: string) {
  return s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

async function sleep(ms: number) {
  return new Promise((r) => setTimeout(r, ms));
}

export default function Home() {
  const apiBase = "/api";

  const [file, setFile] = useState<File | null>(null);
  const [run, setRun] = useState<WorkflowRun | null>(null);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);
  const [rawOpen, setRawOpen] = useState(false);

  const [locationAnswer, setLocationAnswer] = useState("");

  const agent = run?.result?.agentic_result;
  const flags = run?.result?.flags || [];
  const audit = run?.result?.audit || [];
  const graph = run?.result?.raw_graph_state || {};

  const decision = run?.result?.agentic_result?.decision;
  const reasons = run?.result?.agentic_result?.reasons ?? [];
  const questions = run?.result?.questions ?? [];

  const badgeVariant = useMemo(() => {
    if (!decision) return "neutral";
    if (decision === "approved") return "success";
    if (decision === "needs_review") return "warn";
    return "danger";
  }, [decision]);

  const locationQuestion = questions.find((q) => q.field === "location");

  const explanation =
    run?.result?.agentic_result?.explanation ||
    "";

  async function pollRun(run_id: string) {
    for (let i = 0; i < 120; i++) {
      const runRes = await fetch(`${apiBase}/workflows/${run_id}`, { cache: "no-store" });
      const data = (await runRes.json()) as WorkflowRun;

      setRun(data);

      if (data.status === "completed") {
        setStatus("Completed");
        return;
      }
      if (data.status === "failed") {
        setStatus(`Failed: ${data.error || "unknown error"}`);
        return;
      }

      setStatus(`Running... (${data.status})`);
      await sleep(1000);
    }

    setStatus("Timed out waiting for workflow");
  }

  async function uploadAndRun() {
    if (!file) return;

    setLoading(true);
    setStatus("Uploading document...");
    setRun(null);

    try {
      const form = new FormData();
      form.append("file", file);

      const uploadRes = await fetch(`${apiBase}/upload`, {
        method: "POST",
        body: form,
      });
      if (!uploadRes.ok) throw new Error("Upload failed");

      const { document_id } = await uploadRes.json();

      setStatus("Starting workflow...");
      const startRes = await fetch(`${apiBase}/workflows/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ document_id }),
      });
      if (!startRes.ok) throw new Error("Workflow start failed");

      const { run_id } = await startRes.json();

      setStatus("Workflow started, polling...");
      await pollRun(run_id);
    } catch (e: any) {
      setStatus(`Error: ${e.message}`);
    } finally {
      setLoading(false);
    }
  }

  async function submitAnswer() {
    if (!run || !locationAnswer) return;

    setLoading(true);
    setStatus("Submitting answer...");

    try {
      const res = await fetch(`${apiBase}/workflows/${run.run_id}/answer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ location: locationAnswer }),
      });

      const updated = (await res.json()) as WorkflowRun;
      setRun(updated);

      if (updated.status === "failed") {
        setStatus(`Failed: ${updated.error || "unknown error"}`);
      } else {
        setStatus("Decision updated");
      }
    } catch (e: any) {
      setStatus(`Error: ${e.message}`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-background">
      <header className="border-b bg-card/50">
        <div className="max-w-6xl mx-auto px-6 py-4 flex justify-between">
          <div className="flex items-center gap-3">
            <Sparkles className="w-5 h-5 text-accent" />
            <div>
              <div className="font-bold">DELL AIENG</div>
              <div className="text-xs text-muted-foreground">
                Agentic Ingestion MVP
              </div>
            </div>
          </div>
          <span className="text-xs px-3 py-1 rounded-full border">
            On-Prem Demo
          </span>
        </div>
      </header>

      <div className="max-w-6xl mx-auto px-6 py-8 grid lg:grid-cols-2 gap-6">
        <div className="border rounded-xl p-6 bg-card">
          <h2 className="font-semibold mb-4">Document Ingestion</h2>

          <input
            type="file"
            accept="image/*"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />

          <button
            onClick={uploadAndRun}
            disabled={loading}
            className="mt-4 w-full flex items-center justify-center gap-2 bg-primary text-primary-foreground px-4 py-2 rounded-lg"
          >
            {loading ? <Loader2 className="animate-spin" /> : <Play />}
            Run Agent
          </button>

          <div className="mt-3 text-sm">{status}</div>

          {graph && (
            <div className="mt-6">
              <div className="font-semibold mb-2">Extracted</div>
              <div className="text-sm">Supplier: {graph.supplier || "—"}</div>
              <div className="text-sm">Location: {graph.location || "—"}</div>
              {graph.items && (
                <ul className="mt-2 text-sm">
                  {graph.items.map((it, i) => (
                    <li key={i}>
                      {it.desc} × {it.qty}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {explanation && (
            <div className="mt-6 p-4 rounded-lg border border-border bg-secondary/50">
              <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">
                LLM Explanation
              </div>
              <p className="text-sm text-foreground whitespace-pre-wrap">{explanation}</p>
            </div>
          )}
        </div>

        <div className="border rounded-xl p-6 bg-card">
          <h2 className="font-semibold mb-4 flex items-center gap-2">
            <Shield className="w-4 h-4" /> Decision
          </h2>

          <div className="mb-4 font-semibold">
            {decision ? title(decision) : "Pending"}
          </div>

          {agent && (
            <>
              <div className="mb-3 text-sm">
                Action: {title(agent.action.type)} ({title(agent.action.status)})
              </div>

              <div className="mb-3">
                Reasons:
                <ul className="list-disc pl-5 text-sm">
                  {agent.reasons.map((r, i) => (
                    <li key={i}>{title(r)}</li>
                  ))}
                </ul>
              </div>
            </>
          )}

          {locationQuestion && (
            <div className="mt-4 border rounded-lg p-4">
              <div className="text-sm font-semibold mb-2">
                {locationQuestion.prompt}
              </div>
              <select
                className="w-full border p-2 rounded"
                value={locationAnswer}
                onChange={(e) => setLocationAnswer(e.target.value)}
              >
                <option value="">Select</option>
                {locationQuestion.options?.map((o) => (
                  <option key={o} value={o}>
                    {o}
                  </option>
                ))}
              </select>

              <button
                onClick={submitAnswer}
                disabled={!locationAnswer || loading}
                className="mt-3 w-full bg-accent text-accent-foreground px-4 py-2 rounded"
              >
                Submit Answer
              </button>
            </div>
          )}

          <div className="mt-6">
            <button
              onClick={() => setRawOpen(!rawOpen)}
              className="text-sm flex items-center gap-2"
            >
              Raw Output <ChevronDown />
            </button>
            {rawOpen && (
              <pre className="mt-2 text-xs border p-3 rounded overflow-x-auto">
                {JSON.stringify(run, null, 2)}
              </pre>
            )}
          </div>
        </div>
      </div>
    </main>
  );
}
