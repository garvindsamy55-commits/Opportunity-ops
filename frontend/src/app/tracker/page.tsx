"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import {
  Cpu,
  Calendar,
  CheckCircle2,
  Clock,
  FileText,
  AlertCircle,
  ExternalLink,
  ChevronRight,
} from "lucide-react";

export default function TrackerPage() {
  const [applications, setApplications] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getApplications()
      .then((data) => {
        setApplications(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const stages = [
    "Discovered",
    "Evaluating",
    "Matched",
    "Preparing",
    "Awaiting Approval",
    "Ready to Submit",
    "Submitted",
  ];

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      <div className="border-b border-border pb-4">
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <Cpu className="h-5 w-5 text-indigo-400" />
          Autonomous Application Lifecycle Tracker
        </h1>
        <p className="text-xs text-slate-400 mt-0.5">
          End-to-end audit trail and pipeline status from initial discovery to final portal review.
        </p>
      </div>

      {loading ? (
        <div className="py-20 text-center text-xs text-slate-500">
          Loading application pipelines...
        </div>
      ) : applications.length > 0 ? (
        <div className="space-y-6">
          {applications.map((app) => (
            <div
              key={app.id}
              className="rounded-xl border border-border bg-card p-6 space-y-5 hover:border-slate-700 transition-all"
            >
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4 border-b border-border/60 pb-4">
                <div>
                  <span className="text-[10px] font-semibold uppercase text-indigo-400 bg-indigo-500/10 px-2 py-0.5 rounded">
                    {app.category}
                  </span>
                  <h3 className="text-base font-bold text-white mt-1">{app.opportunity_title}</h3>
                  <div className="text-xs text-slate-400">{app.organization}</div>
                </div>

                <div className="flex items-center gap-3">
                  <div className="text-right text-xs">
                    <div className="text-slate-400">Target Deadline</div>
                    <div className="font-mono text-amber-400 font-semibold">
                      {app.submission_deadline ? app.submission_deadline.split("T")[0] : "Rolling"}
                    </div>
                  </div>
                  <Link
                    href="/workspace"
                    className="rounded-lg border border-border bg-slate-900 px-3 py-1.5 text-xs font-semibold text-slate-200 hover:bg-slate-800"
                  >
                    Open Workspace
                  </Link>
                </div>
              </div>

              {/* Lifecycle Progress Bar */}
              <div>
                <div className="flex items-center justify-between text-[11px] font-mono text-slate-400 mb-2">
                  <span>Current Phase: {app.status}</span>
                  <span>7 Stage Pipeline</span>
                </div>
                <div className="grid grid-cols-7 gap-1.5">
                  {stages.map((st, i) => {
                    const currentIndex = stages.indexOf(app.status);
                    const isCompleted = currentIndex >= i;
                    const isCurrent = app.status === st;

                    return (
                      <div
                        key={st}
                        className={`p-2 rounded text-center text-[10px] font-medium truncate ${
                          isCurrent
                            ? "bg-indigo-600 text-white font-bold shadow-md shadow-indigo-600/30"
                            : isCompleted
                            ? "bg-emerald-500/15 text-emerald-400 border border-emerald-500/30"
                            : "bg-slate-900 text-slate-600"
                        }`}
                      >
                        {st}
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Status History Timeline */}
              {app.status_history?.length > 0 && (
                <div className="pt-2">
                  <h4 className="text-xs font-semibold text-slate-300 mb-2">Audit History Timeline</h4>
                  <div className="space-y-1.5 text-xs font-mono bg-slate-950 p-3 rounded-lg border border-border">
                    {app.status_history.map((hist: any, idx: number) => (
                      <div key={idx} className="flex items-center gap-2 text-[11px]">
                        <span className="text-indigo-400">[{hist.timestamp?.split("T")[1]?.slice(0, 8)}]</span>
                        <span className="text-slate-200 font-semibold">{hist.status}:</span>
                        <span className="text-slate-400">{hist.note}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      ) : (
        <div className="py-24 text-center rounded-xl border border-dashed border-border bg-slate-900/30">
          <p className="text-xs text-slate-400 mb-3">No active applications currently in the tracker.</p>
          <Link
            href="/discovery"
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500"
          >
            Start Discovering
          </Link>
        </div>
      )}
    </div>
  );
}
