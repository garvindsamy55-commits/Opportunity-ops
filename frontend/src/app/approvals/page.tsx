"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import {
  CheckCircle2,
  XCircle,
  AlertTriangle,
  ShieldCheck,
  Clock,
  Globe,
  FileText,
  Lock,
  RotateCw,
} from "lucide-react";

export default function ApprovalsPage() {
  const [approvals, setApprovals] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("all");
  const [actionLoading, setActionLoading] = useState<string | null>(null);

  const fetchApprovals = () => {
    setLoading(true);
    api
      .getApprovals()
      .then((data) => {
        setApprovals(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    fetchApprovals();
  }, []);

  const handleDecision = async (id: string, decision: "approve" | "reject") => {
    setActionLoading(id);
    try {
      await api.respondApproval(id, decision);
      fetchApprovals();
    } catch (err: any) {
      alert(`Approval decision failed: ${err.message}`);
    } finally {
      setActionLoading(null);
    }
  };

  const filtered = approvals.filter((a) => {
    if (filter === "all") return true;
    return a.status.toLowerCase() === filter.toLowerCase();
  });

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border pb-4">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <CheckCircle2 className="h-5 w-5 text-indigo-400" />
            Human-in-the-Loop Approval Center
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Explicit, time-bound, non-reusable authorization requests before external browser interactions.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <select
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            className="rounded-lg border border-border bg-card py-2 px-3 text-xs text-slate-300 outline-none"
          >
            <option value="all">All Approvals</option>
            <option value="pending">Pending Only</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
          </select>

          <button
            onClick={fetchApprovals}
            title="Refresh"
            className="rounded-lg border border-border p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <RotateCw className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Safety Notice */}
      <div className="rounded-xl border border-indigo-500/20 bg-indigo-950/20 p-4 text-xs text-indigo-200 flex items-start gap-3">
        <ShieldCheck className="h-5 w-5 text-indigo-400 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-white">Central Authorization Policy: </span>
          The autonomous agent is technically blocked from submitting external applications without your real-time,
          explicit cryptographic token. Previous approvals are never reused for different applications.
        </div>
      </div>

      {/* Approvals List */}
      {loading ? (
        <div className="py-20 text-center text-xs text-slate-500">
          Loading active and historical approval requests...
        </div>
      ) : filtered.length > 0 ? (
        <div className="space-y-5">
          {filtered.map((appr) => (
            <div
              key={appr.id}
              className="rounded-xl border border-border bg-card p-6 space-y-4 hover:border-slate-700 transition-all"
            >
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4 border-b border-border/60 pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] font-semibold uppercase text-indigo-400 bg-indigo-500/10 px-2 py-0.5 rounded">
                      {appr.action_name}
                    </span>
                    <span
                      className={`text-[10px] font-semibold uppercase px-2 py-0.5 rounded ${
                        appr.status === "Pending"
                          ? "bg-amber-500/15 text-amber-400 border border-amber-500/30"
                          : appr.status === "Approved"
                          ? "bg-emerald-500/15 text-emerald-400 border border-emerald-500/30"
                          : "bg-red-500/15 text-red-400 border border-red-500/30"
                      }`}
                    >
                      {appr.status}
                    </span>
                  </div>
                  <h3 className="text-base font-bold text-white mt-1.5">{appr.opportunity_title}</h3>
                  <div className="flex items-center gap-1.5 text-xs text-slate-400 mt-0.5">
                    <Globe className="h-3.5 w-3.5 text-slate-500" />
                    <span>Target Domain: {appr.target_domain}</span>
                  </div>
                </div>

                <div className="text-right text-[11px] font-mono text-slate-400">
                  <div className="flex items-center gap-1">
                    <Clock className="h-3 w-3 text-slate-500" />
                    <span>Expires: {appr.expires_at?.split("T")[0]}</span>
                  </div>
                  <div className="text-[10px] text-slate-500 mt-0.5">Token: {appr.approval_token}</div>
                </div>
              </div>

              {/* Form Fields To Be Submitted */}
              <div>
                <h4 className="text-xs font-semibold text-slate-300 mb-2">Form Fields To Be Filled:</h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs font-mono bg-slate-950 p-3 rounded-lg border border-border">
                  {Object.entries(appr.form_fields || {}).map(([key, val]: [string, any]) => (
                    <div key={key} className="flex justify-between border-b border-slate-900 pb-1">
                      <span className="text-slate-500">{key}:</span>
                      <span className="text-slate-200 font-medium truncate max-w-[200px]">{String(val)}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Potential Risks */}
              {appr.potential_risks?.length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold text-slate-300 mb-1 flex items-center gap-1.5 text-amber-400">
                    <AlertTriangle className="h-3.5 w-3.5" /> Potential Action Risks
                  </h4>
                  <ul className="list-disc list-inside text-xs text-slate-400 space-y-0.5">
                    {appr.potential_risks.map((risk: string, i: number) => (
                      <li key={i}>{risk}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Action Buttons */}
              {appr.status === "Pending" && (
                <div className="flex justify-end gap-3 pt-3 border-t border-border/60">
                  <button
                    onClick={() => handleDecision(appr.id, "reject")}
                    disabled={actionLoading === appr.id}
                    className="flex items-center gap-1.5 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-2 text-xs font-semibold text-red-300 hover:bg-red-500/20 disabled:opacity-50"
                  >
                    <XCircle className="h-3.5 w-3.5" /> Reject Action
                  </button>
                  <button
                    onClick={() => handleDecision(appr.id, "approve")}
                    disabled={actionLoading === appr.id}
                    className="flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white shadow hover:bg-emerald-500 disabled:opacity-50"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Explicitly Approve Execution
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      ) : (
        <div className="py-20 text-center rounded-xl border border-dashed border-border bg-slate-900/30">
          <p className="text-xs text-slate-400">No approval requests currently pending.</p>
        </div>
      )}
    </div>
  );
}
