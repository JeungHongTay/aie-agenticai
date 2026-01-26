// "use client";

// import React from "react"

// import { useMemo, useState } from "react";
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

// type AgentDecision = {
//   decision?: "approved" | "needs_review" | "rejected";
//   reasons?: string[];
//   action?: AgentAction;
// };

// type WorkflowResult = {
//   audit?: string[];
//   flags?: string[];
//   supplier?: string;
//   location?: string;
//   items?: Array<{ desc?: string; qty?: number }>;
//   result?: AgentDecision;
// };

// type WorkflowRun = {
//   run_id: string;
//   status: string;
//   document_id: string;
//   result?: WorkflowResult;
//   error?: string;
// };

// function toTitle(s: string) {
//   return s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
// }

// function Badge({
//   variant,
//   children,
// }: {
//   variant: "success" | "warn" | "danger" | "neutral";
//   children: React.ReactNode;
// }) {
//   const styles: Record<string, string> = {
//     success: "bg-success/15 text-success border-success/30",
//     warn: "bg-warning/15 text-warning border-warning/30",
//     danger: "bg-destructive/15 text-destructive border-destructive/30",
//     neutral: "bg-muted text-muted-foreground border-border",
//   };

//   const icons: Record<string, React.ReactNode> = {
//     success: <CheckCircle2 className="w-3.5 h-3.5" />,
//     warn: <AlertTriangle className="w-3.5 h-3.5" />,
//     danger: <XCircle className="w-3.5 h-3.5" />,
//     neutral: <Shield className="w-3.5 h-3.5" />,
//   };

//   return (
//     <span
//       className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-semibold tracking-wide border ${styles[variant]}`}
//     >
//       {icons[variant]}
//       {children}
//     </span>
//   );
// }

// function Chip({ text }: { text: string }) {
//   return (
//     <span className="inline-flex px-3 py-1.5 rounded-full text-xs font-medium border border-border bg-secondary text-secondary-foreground hover:bg-muted transition-colors">
//       {toTitle(text)}
//     </span>
//   );
// }

// function Card({
//   children,
//   className = "",
// }: {
//   children: React.ReactNode;
//   className?: string;
// }) {
//   return (
//     <div
//       className={`bg-card border border-border rounded-xl ${className}`}
//     >
//       {children}
//     </div>
//   );
// }

// function DataCard({
//   label,
//   value,
//   icon,
// }: {
//   label: string;
//   value: string;
//   icon: React.ReactNode;
// }) {
//   return (
//     <div className="p-4 rounded-lg border border-border bg-secondary/50 hover:bg-secondary transition-colors">
//       <div className="flex items-center gap-2 text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">
//         {icon}
//         {label}
//       </div>
//       <div className="text-base font-semibold text-foreground">
//         {value || "—"}
//       </div>
//     </div>
//   );
// }

// export default function Home() {
//   const [file, setFile] = useState<File | null>(null);
//   const [statusText, setStatusText] = useState<string>("");
//   const [isLoading, setIsLoading] = useState(false);
//   const [run, setRun] = useState<WorkflowRun | null>(null);
//   const [rawOpen, setRawOpen] = useState(false);

//   const apiBase = "/api";

//   const decision = run?.result?.result?.decision;
//   const reasons = run?.result?.result?.reasons || [];
//   const flags = run?.result?.flags || [];
//   const audit = run?.result?.audit || [];
//   const action = run?.result?.result?.action;

//   const badgeVariant = useMemo(() => {
//     if (!decision) return "neutral";
//     if (decision === "approved") return "success";
//     if (decision === "needs_review") return "warn";
//     return "danger";
//   }, [decision]);

//   async function uploadAndRun() {
//     if (!file) {
//       setStatusText("Select an image first.");
//       return;
//     }

//     setRun(null);
//     setIsLoading(true);
//     setStatusText("Uploading document...");

//     try {
//       const formData = new FormData();
//       formData.append("file", file);

//       const uploadRes = await fetch(`${apiBase}/upload`, {
//         method: "POST",
//         body: formData,
//       });
//       if (!uploadRes.ok) {
//         const t = await uploadRes.text();
//         throw new Error(t || "Upload failed");
//       }

//       const uploadData = await uploadRes.json();

//       setStatusText("Starting agentic workflow...");

//       const startRes = await fetch(`${apiBase}/workflows/start`, {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({ document_id: uploadData.document_id }),
//       });
//       if (!startRes.ok) {
//         const t = await startRes.text();
//         throw new Error(t || "Workflow start failed");
//       }

//       const startData = await startRes.json();

//       setStatusText("Fetching results...");
//       const runRes = await fetch(`${apiBase}/workflows/${startData.run_id}`);
//       if (!runRes.ok) {
//         const t = await runRes.text();
//         throw new Error(t || "Failed to fetch workflow run");
//       }

//       const runData = (await runRes.json()) as WorkflowRun;
//       setRun(runData);
//       setStatusText(`Completed: ${runData.status}`);
//     } catch (err: unknown) {
//       const message = err instanceof Error ? err.message : String(err);
//       setStatusText(`Error: ${message}`);
//     } finally {
//       setIsLoading(false);
//     }
//   }

//   return (
//     <main className="min-h-screen bg-background">
//       {/* Header */}
//       <header className="border-b border-border bg-card/50 backdrop-blur-sm sticky top-0 z-10">
//         <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
//           <div className="flex items-center justify-between">
//             <div className="flex items-center gap-3">
//               <div className="w-9 h-9 rounded-lg bg-accent flex items-center justify-center">
//                 <Sparkles className="w-5 h-5 text-accent-foreground" />
//               </div>
//               <div>
//                 <h1 className="text-lg font-bold text-foreground tracking-tight">
//                   DELL AIENG
//                 </h1>
//                 <p className="text-xs text-muted-foreground">
//                   AIE Ingestion System
//                 </p>
//               </div>
//             </div>
//             <Badge variant="neutral">On Prem MVP</Badge>
//           </div>
//         </div>
//       </header>

//       <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
//         {/* Description */}
//         <div className="mb-8">
//           <p className="text-muted-foreground max-w-3xl leading-relaxed">
//             Upload a handwritten document. The agent extracts fields, runs
//             supplier lookup, applies policy checks, and routes the request as
//             auto approved, needs review, or rejected. Every step is auditable.
//           </p>
//         </div>

//         {/* Main Grid */}
//         <div className="grid lg:grid-cols-2 gap-6">
//           {/* Left Panel: Document Ingestion */}
//           <Card className="p-6">
//             <div className="flex items-center gap-3 mb-6">
//               <div className="w-10 h-10 rounded-lg bg-accent/10 flex items-center justify-center">
//                 <Upload className="w-5 h-5 text-accent" />
//               </div>
//               <div>
//                 <h2 className="text-base font-semibold text-foreground">
//                   Document Ingestion
//                 </h2>
//                 <p className="text-xs text-muted-foreground">
//                   Upload and process documents
//                 </p>
//               </div>
//             </div>

//             {/* Upload Area */}
//             <div className="mb-6">
//               <label
//                 htmlFor="file-upload"
//                 className="flex flex-col items-center justify-center w-full h-36 border-2 border-dashed border-border rounded-xl cursor-pointer bg-secondary/30 hover:bg-secondary/50 hover:border-muted-foreground/30 transition-all"
//               >
//                 <div className="flex flex-col items-center justify-center py-4">
//                   <FileText className="w-8 h-8 text-muted-foreground mb-2" />
//                   <p className="text-sm text-muted-foreground">
//                     {file ? (
//                       <span className="text-foreground font-medium">
//                         {file.name}
//                       </span>
//                     ) : (
//                       <>
//                         <span className="text-accent font-medium">
//                           Click to upload
//                         </span>{" "}
//                         or drag and drop
//                       </>
//                     )}
//                   </p>
//                   <p className="text-xs text-muted-foreground mt-1">
//                     PNG, JPG up to 10MB
//                   </p>
//                 </div>
//                 <input
//                   id="file-upload"
//                   type="file"
//                   accept="image/*"
//                   className="hidden"
//                   onChange={(e) => setFile(e.target.files?.[0] || null)}
//                 />
//               </label>
//             </div>

//             {/* Action Button */}
//             <button
//               type="button"
//               onClick={uploadAndRun}
//               disabled={isLoading}
//               className="w-full flex items-center justify-center gap-2 px-5 py-3 rounded-lg bg-primary text-primary-foreground font-semibold hover:bg-primary/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
//             >
//               {isLoading ? (
//                 <Loader2 className="w-4 h-4 animate-spin" />
//               ) : (
//                 <Play className="w-4 h-4" />
//               )}
//               {isLoading ? "Processing..." : "Run Agent"}
//             </button>

//             {/* Status */}
//             <div className="mt-4 flex items-center gap-2 text-sm">
//               <span className="text-muted-foreground">Status:</span>
//               <span
//                 className={`font-medium ${statusText.includes("Error") ? "text-destructive" : "text-foreground"}`}
//               >
//                 {statusText || "Idle"}
//               </span>
//             </div>

//             {/* Error Display */}
//             {run?.error && (
//               <div className="mt-4 p-4 rounded-lg bg-destructive/10 border border-destructive/30">
//                 <p className="text-sm font-medium text-destructive">
//                   {run.error}
//                 </p>
//               </div>
//             )}

//             {/* Extracted Data Preview */}
//             {run?.result && (
//               <div className="mt-6 pt-6 border-t border-border">
//                 <h3 className="text-sm font-semibold text-foreground mb-4 flex items-center gap-2">
//                   <Package className="w-4 h-4 text-accent" />
//                   Extracted Data
//                 </h3>

//                 <div className="grid grid-cols-2 gap-3 mb-4">
//                   <DataCard
//                     label="Supplier"
//                     value={run.result.supplier || "—"}
//                     icon={<FileText className="w-3.5 h-3.5" />}
//                   />
//                   <DataCard
//                     label="Location"
//                     value={run.result.location || "—"}
//                     icon={<MapPin className="w-3.5 h-3.5" />}
//                   />
//                 </div>

//                 {run.result.items && run.result.items.length > 0 && (
//                   <div className="p-4 rounded-lg border border-border bg-secondary/50">
//                     <div className="flex items-center gap-2 text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-3">
//                       <Package className="w-3.5 h-3.5" />
//                       Items
//                     </div>
//                     <ul className="space-y-2">
//                       {run.result.items.slice(0, 5).map((it, idx) => (
//                         <li
//                           key={idx}
//                           className="flex items-center justify-between text-sm"
//                         >
//                           <span className="text-muted-foreground">
//                             {it.desc || "Unknown item"}
//                           </span>
//                           <span className="font-semibold text-foreground tabular-nums">
//                             ×{it.qty ?? "—"}
//                           </span>
//                         </li>
//                       ))}
//                     </ul>
//                   </div>
//                 )}
//               </div>
//             )}
//           </Card>

//           {/* Right Panel: Decision & Explainability */}
//           <Card className="p-6">
//             <div className="flex items-center gap-3 mb-6">
//               <div className="w-10 h-10 rounded-lg bg-accent/10 flex items-center justify-center">
//                 <Shield className="w-5 h-5 text-accent" />
//               </div>
//               <div>
//                 <h2 className="text-base font-semibold text-foreground">
//                   Decision & Explainability
//                 </h2>
//                 <p className="text-xs text-muted-foreground">
//                   AI-powered routing with audit trail
//                 </p>
//               </div>
//             </div>

//             {/* Decision Badge */}
//             <div className="mb-6">
//               <Badge variant={badgeVariant as "success" | "warn" | "danger" | "neutral"}>
//                 Decision: {decision ? decision.toUpperCase() : "PENDING"}
//               </Badge>
//             </div>

//             {/* Action */}
//             {action && (
//               <div className="mb-6 p-4 rounded-lg border border-border bg-secondary/50">
//                 <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">
//                   Action Taken
//                 </div>
//                 <div className="text-sm font-medium text-foreground">
//                   {toTitle(action.type)}{" "}
//                   <span className="text-muted-foreground">
//                     ({toTitle(action.status)})
//                   </span>
//                 </div>
//               </div>
//             )}

//             {/* Flags */}
//             <div className="mb-6">
//               <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-3">
//                 Flags
//               </div>
//               <div className="flex flex-wrap gap-2">
//                 {flags.length ? (
//                   flags.map((f, i) => <Chip key={i} text={f} />)
//                 ) : (
//                   <span className="text-sm text-muted-foreground">
//                     No flags detected
//                   </span>
//                 )}
//               </div>
//             </div>

//             {/* Reasons */}
//             <div className="mb-6">
//               <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-3">
//                 Reasons
//               </div>
//               <div className="flex flex-wrap gap-2">
//                 {reasons.length ? (
//                   reasons.map((r, i) => <Chip key={i} text={r} />)
//                 ) : (
//                   <span className="text-sm text-muted-foreground">
//                     No reasons provided
//                   </span>
//                 )}
//               </div>
//             </div>

//             {/* Audit Trail */}
//             <div>
//               <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-3">
//                 Audit Trail
//               </div>
//               <div className="space-y-2">
//                 {audit.length ? (
//                   audit.map((step, i) => (
//                     <div
//                       key={i}
//                       className="flex items-center gap-3 p-3 rounded-lg border border-border bg-secondary/30 hover:bg-secondary/50 transition-colors"
//                     >
//                       <div className="w-2 h-2 rounded-full bg-accent shrink-0" />
//                       <span className="text-sm font-medium text-foreground">
//                         {toTitle(step)}
//                       </span>
//                       <span className="ml-auto text-xs text-muted-foreground tabular-nums">
//                         Step {i + 1}
//                       </span>
//                     </div>
//                   ))
//                 ) : (
//                   <div className="flex items-center gap-3 p-3 rounded-lg border border-border bg-secondary/30">
//                     <div className="w-2 h-2 rounded-full bg-muted-foreground/30 shrink-0" />
//                     <span className="text-sm text-muted-foreground">
//                       No audit steps recorded
//                     </span>
//                   </div>
//                 )}
//               </div>
//             </div>
//           </Card>
//         </div>

//         {/* Raw Output */}
//         <div className="mt-6">
//           <Card>
//             <button
//               type="button"
//               onClick={() => setRawOpen(!rawOpen)}
//               className="w-full flex items-center justify-between p-4 text-left"
//             >
//               <span className="text-sm font-semibold text-foreground">
//                 Raw Workflow Output
//               </span>
//               <ChevronDown
//                 className={`w-4 h-4 text-muted-foreground transition-transform ${rawOpen ? "rotate-180" : ""}`}
//               />
//             </button>
//             {rawOpen && (
//               <div className="px-4 pb-4">
//                 <pre className="p-4 rounded-lg bg-background border border-border text-xs text-muted-foreground overflow-x-auto font-mono leading-relaxed">
//                   {JSON.stringify(run, null, 2) || "null"}
//                 </pre>
//               </div>
//             )}
//           </Card>
//         </div>
//       </div>
//     </main>
//   );
// }

"use client";

import React, { useMemo, useState } from "react";
import {
  Upload,
  Play,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  FileText,
  MapPin,
  Package,
  ChevronDown,
  Loader2,
  Sparkles,
  Shield,
} from "lucide-react";

/* ---------------- Types ---------------- */

type AgentAction = {
  type: string;
  status: string;
};

type AgenticResult = {
  decision: "approved" | "needs_review" | "rejected";
  reasons: string[];
  action: AgentAction;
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

/* ---------------- Helpers ---------------- */

function title(s: string) {
  return s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

/* ---------------- UI ---------------- */

export default function Home() {
  const apiBase = "/api";

  const [file, setFile] = useState<File | null>(null);
  const [run, setRun] = useState<WorkflowRun | null>(null);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);
  const [rawOpen, setRawOpen] = useState(false);

  // for answering questions
  const [locationAnswer, setLocationAnswer] = useState("");

  const agent = run?.result?.agentic_result;
  const flags = run?.result?.flags || [];
  const audit = run?.result?.audit || [];
  const graph = run?.result?.raw_graph_state || {};

  const decision = run?.result?.agentic_result?.decision;
  const reasons = run?.result?.agentic_result?.reasons ?? [];
  const action = run?.result?.agentic_result?.action;
  const questions = run?.result?.questions ?? [];


  const badgeVariant = useMemo(() => {
    if (!decision) return "neutral";
    if (decision === "approved") return "success";
    if (decision === "needs_review") return "warn";
    return "danger";
  }, [decision]);

  const locationQuestion = questions.find((q) => q.field === "location");

  /* ---------------- Actions ---------------- */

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

      setStatus("Running agent...");
      const startRes = await fetch(`${apiBase}/workflows/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ document_id }),
      });
      if (!startRes.ok) throw new Error("Workflow start failed");

      const { run_id } = await startRes.json();

      const runRes = await fetch(`${apiBase}/workflows/${run_id}`);
      const data = (await runRes.json()) as WorkflowRun;

      setRun(data);
      setStatus("Completed");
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
      const res = await fetch(
        `${apiBase}/workflows/${run.run_id}/answer`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ location: locationAnswer }),
        }
      );

      if (!res.ok) throw new Error("Answer submit failed");

      const updated = (await res.json()) as WorkflowRun;
      setRun(updated);
      setStatus("Decision updated");
    } catch (e: any) {
      setStatus(`Error: ${e.message}`);
    } finally {
      setLoading(false);
    }
  }

  /* ---------------- Render ---------------- */

  return (
    <main className="min-h-screen bg-background">
      {/* Header */}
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
        {/* LEFT */}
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
        </div>

        {/* RIGHT */}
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
                Action: {title(agent.action.type)} (
                {title(agent.action.status)})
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



// "use client";

// import { useState } from "react";

// type WorkflowRun = {
//   run_id: string;
//   status: string;
//   document_id: string;
//   result?: any;
//   error?: string;
// };

// export default function Home() {
//   const [file, setFile] = useState<File | null>(null);
//   const [status, setStatus] = useState<string>("");
//   const [run, setRun] = useState<WorkflowRun | null>(null);

//   async function uploadAndRun() {
//     if (!file) {
//       setStatus("Select an image first.");
//       return;
//     }

//     setRun(null);
//     setStatus("Uploading...");

//     try {
//       const formData = new FormData();
//       formData.append("file", file);

//       const uploadRes = await fetch("/api/upload", {
//         method: "POST",
//         body: formData,
//       });

//       if (!uploadRes.ok) {
//         const text = await uploadRes.text();
//         throw new Error(text || "Upload failed");
//       }

//       const uploadData = await uploadRes.json();
//       setStatus("Starting workflow...");

//       const startRes = await fetch("/api/workflows/start", {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({ document_id: uploadData.document_id }),
//       });

//       if (!startRes.ok) {
//         const text = await startRes.text();
//         throw new Error(text || "Start workflow failed");
//       }

//       const startData = await startRes.json();
//       setStatus("Fetching workflow result...");

//       const runRes = await fetch(`/api/workflows/${startData.run_id}`);
//       if (!runRes.ok) {
//         const text = await runRes.text();
//         throw new Error(text || "Failed to fetch workflow run");
//       }

//       const runData = (await runRes.json()) as WorkflowRun;
//       setRun(runData);
//       setStatus(`Done: ${runData.status}`);
//     } catch (err: any) {
//       setStatus(`Error: ${err.message || String(err)}`);
//     }
//   }

//   return (
//     <main style={{ maxWidth: 900, margin: "40px auto", padding: 16 }}>
//       <h1 style={{ fontSize: 28, fontWeight: 700 }}>Agentic Logistics MVP</h1>
//       <p style={{ marginTop: 8, opacity: 0.8 }}>
//         Upload a handwritten document. Backend will run a mocked workflow for now.
//       </p>

//       <div
//         style={{
//           marginTop: 24,
//           padding: 16,
//           border: "1px solid #ddd",
//           borderRadius: 12,
//         }}
//       >
//         <input
//           type="file"
//           accept="image/*"
//           onChange={(e) => setFile(e.target.files?.[0] || null)}
//         />

//         <button
//           onClick={uploadAndRun}
//           style={{
//             marginLeft: 12,
//             padding: "8px 14px",
//             borderRadius: 10,
//             border: "1px solid #333",
//           }}
//         >
//           Upload and Run
//         </button>

//         <div style={{ marginTop: 12 }}>{status}</div>
//         <div style={{ marginTop: 8, fontSize: 12, opacity: 0.7 }}>
//           Using /api proxy (Next routes → Flask)
//         </div>
//       </div>

//       {run && (
//         <pre
//           style={{
//             marginTop: 24,
//             padding: 16,
//             background: "#f6f6f6",
//             borderRadius: 12,
//             overflowX: "auto",
//           }}
//         >
// {JSON.stringify(run, null, 2)}
//         </pre>
//       )}
//     </main>
//   );
// }
// =========================================================================================================

// "use client";

// import { useState } from "react";

// type WorkflowResult = {
//   decision: "approved" | "needs_review" | "rejected";
//   reasons: string[];
//   action: {
//     type: string;
//     status: string;
//   };
// };

// type WorkflowRun = {
//   run_id: string;
//   status: string;
//   document_id: string;
//   result?: {
//     vlm_extraction?: any;
//     agentic_result?: WorkflowResult;
//     flags?: string[];
//     audit?: string[];
//   };
//   error?: string;
// };

// export default function Home() {
//   const [file, setFile] = useState<File | null>(null);
//   const [status, setStatus] = useState<string>("");
//   const [run, setRun] = useState<WorkflowRun | null>(null);

//  const apiBase = "/api";


//   async function uploadAndRun() {
//     if (!file) {
//       setStatus("Select an image first.");
//       return;
//     }

//     setRun(null);
//     setStatus("Uploading document...");

//     try {
//       const formData = new FormData();
//       formData.append("file", file);

//       const uploadRes = await fetch(`/api/upload`, {
//         method: "POST",
//         body: formData,
//       });

//       if (!uploadRes.ok) throw new Error("Upload failed");

//       const uploadData = await uploadRes.json();

//       setStatus("Starting agentic workflow...");

//       const startRes = await fetch(`/api/workflows/start`, {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({ document_id: uploadData.document_id }),
//       });

//       if (!startRes.ok) throw new Error("Workflow start failed");

//       const startData = await startRes.json();

//       setStatus("Retrieving decision...");

//       const runRes = await fetch(
//         `${apiBase}/workflows/${startData.run_id}`
//       );
//       const runData = (await runRes.json()) as WorkflowRun;

//       setRun(runData);
//       setStatus(`Completed: ${runData.status}`);
//     } catch (err: any) {
//       setStatus(`Error: ${err.message || String(err)}`);
//     }
//   }

//   const agentResult = run?.result?.agentic_result;
// return (
//   <main
//     style={{
//       minHeight: "100vh",
//       background: "#f8fafc",
//       padding: "40px 16px",
//       fontFamily: "Inter, system-ui, sans-serif",
//     }}
//   >
//     <div style={{ maxWidth: 1100, margin: "0 auto" }}>
//       {/* Header */}
//       <header style={{ marginBottom: 32 }}>
//         <h1 style={{ fontSize: 32, fontWeight: 800 }}>
//           DELL AIENG - AIE Ingestion System
//         </h1>
//       </header>

//       {/* Upload card */}
//       <section
//         style={{
//           background: "white",
//           borderRadius: 16,
//           padding: 24,
//           boxShadow: "0 10px 30px rgba(0,0,0,0.05)",
//           marginBottom: 32,
//         }}
//       >
//         <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 12 }}>
//           Document Ingestion
//         </h2>

//         <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
//           <input
//             type="file"
//             accept="image/*"
//             onChange={(e) => setFile(e.target.files?.[0] || null)}
//           />

//           <button
//             onClick={uploadAndRun}
//             style={{
//               padding: "10px 16px",
//               borderRadius: 10,
//               border: "none",
//               background: "#0f172a",
//               color: "white",
//               fontWeight: 600,
//               cursor: "pointer",
//             }}
//           >
//             Run Agent
//           </button>
//         </div>

//         <div style={{ marginTop: 12, color: "#334155" }}>{status}</div>
//       </section>

//       {/* Decision & audit layout */}
//       {agentResult && (
//         <section
//           style={{
//             display: "grid",
//             gridTemplateColumns: "2fr 1fr",
//             gap: 24,
//             marginBottom: 32,
//           }}
//         >
//           {/* Decision card */}
//           <div
//             style={{
//               background: "white",
//               borderRadius: 16,
//               padding: 24,
//               boxShadow: "0 10px 30px rgba(0,0,0,0.05)",
//             }}
//           >
//             <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 12 }}>
//               Agent Decision
//             </h2>

//             <div
//               style={{
//                 display: "inline-block",
//                 padding: "6px 12px",
//                 borderRadius: 999,
//                 fontSize: 12,
//                 fontWeight: 700,
//                 marginBottom: 16,
//                 background:
//                   agentResult.decision === "approved"
//                     ? "#dcfce7"
//                     : agentResult.decision === "needs_review"
//                     ? "#fef3c7"
//                     : "#fee2e2",
//                 color:
//                   agentResult.decision === "approved"
//                     ? "#166534"
//                     : agentResult.decision === "needs_review"
//                     ? "#92400e"
//                     : "#991b1b",
//               }}
//             >
//               {agentResult.decision.replace("_", " ").toUpperCase()}
//             </div>

//             <p style={{ marginBottom: 8 }}>
//               <strong>Action:</strong>{" "}
//               {agentResult.action.type} (
//               {agentResult.action.status})
//             </p>

//             <div style={{ marginTop: 16 }}>
//               <strong>Policy Reasons</strong>
//               <ul style={{ marginTop: 8, paddingLeft: 20 }}>
//                 {agentResult.reasons.map((r, i) => (
//                   <li key={i}>{r}</li>
//                 ))}
//               </ul>
//             </div>
//           </div>

//           {/* Audit trail */}
//           <div
//             style={{
//               background: "white",
//               borderRadius: 16,
//               padding: 24,
//               boxShadow: "0 10px 30px rgba(0,0,0,0.05)",
//             }}
//           >
//             <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 12 }}>
//               Agent Audit Trail
//             </h2>
//             <ol style={{ paddingLeft: 20, color: "#334155" }}>
//               {run?.result?.audit?.map((step, i) => (
//                 <li key={i}>{step}</li>
//               ))}
//             </ol>
//           </div>
//         </section>
//       )}

//       {/* Debug */}
//       {run && (
//         <details
//           style={{
//             background: "#f1f5f9",
//             padding: 16,
//             borderRadius: 12,
//           }}
//         >
//           <summary style={{ cursor: "pointer", fontWeight: 600 }}>
//             Raw workflow output
//           </summary>
//           <pre style={{ marginTop: 12, overflowX: "auto" }}>
//             {JSON.stringify(run, null, 2)}
//           </pre>
//         </details>
//       )}
//     </div>
//   </main>
// );
// }