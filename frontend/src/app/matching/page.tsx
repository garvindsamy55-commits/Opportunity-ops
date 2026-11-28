"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import {
  Layers,
  Sparkles,
  CheckCircle2,
  XCircle,
  AlertCircle,
  HelpCircle,
  ArrowRight,
  RotateCw,
  Award,
} from "lucide-react";

export default function MatchingPage() {
  const [matches, setMatches] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [eligibilityFilter, setEligibilityFilter] = useState("all");

  const fetchMatches = () => {
    setLoading(true);
    api
      .getMatchingResults(eligibilityFilter !== "all" ? eligibilityFilter : undefined)
      .then((data) => {
        setMatches(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    fetchMatches();
  }, [eligibilityFilter]);

  const handleRunMatching = async () => {
    setRunning(true);
    try {
      const data = await api.runMatching();
      setMatches(data);
    } catch (err: any) {
      alert(`Matching engine run failed: ${err.message}`);
    } finally {
      setRunning(false);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "Eligible":
        return (
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs font-semibold text-emerald-400 border border-emerald-500/30">
            <CheckCircle2 className="h-3.5 w-3.5" /> Eligible
          </span>
        );
      case "Ineligible":
        return (
          <span className="inline-flex items-center gap-1 rounded-full bg-red-500/15 px-2.5 py-0.5 text-xs font-semibold text-red-400 border border-red-500/30">
            <XCircle className="h-3.5 w-3.5" /> Ineligible
          </span>
        );
      case "Needs manual verification":
        return (
          <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 px-2.5 py-0.5 text-xs font-semibold text-amber-400 border border-amber-500/30">
            <AlertCircle className="h-3.5 w-3.5" /> Needs Review
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1 rounded-full bg-slate-500/15 px-2.5 py-0.5 text-xs font-semibold text-slate-300 border border-slate-500/30">
            <HelpCircle className="h-3.5 w-3.5" /> Uncertain
          </span>
        );
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border pb-4">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <Layers className="h-5 w-5 text-indigo-400" />
            Explainable AI Matching Engine
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Deterministic mandatory eligibility evaluation combined with semantic skill alignment.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <select
            value={eligibilityFilter}
            onChange={(e) => setEligibilityFilter(e.target.value)}
            className="rounded-lg border border-border bg-card py-2 px-3 text-xs text-slate-300 outline-none"
          >
            <option value="all">All Eligibility States</option>
            <option value="Eligible">Eligible Only</option>
            <option value="Needs manual verification">Needs Verification</option>
            <option value="Ineligible">Ineligible Only</option>
          </select>

          <button
            onClick={handleRunMatching}
            disabled={running}
            className="flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-md hover:bg-indigo-500 disabled:opacity-50"
          >
            <RotateCw className={`h-3.5 w-3.5 ${running ? "animate-spin" : ""}`} />
            {running ? "Calculating Matches..." : "Run Matching Engine"}
          </button>
        </div>
      </div>

      {/* Rules Notice Banner */}
      <div className="rounded-xl border border-indigo-500/20 bg-indigo-950/20 p-4 text-xs text-indigo-200 flex items-start gap-3">
        <Sparkles className="h-5 w-5 text-indigo-400 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-white">Explainable Guarantee:</span> Hard eligibility criteria
          (deadline validity, academic level, required discipline) are strictly evaluated via deterministic rules.
          High semantic relevance can never override a failed mandatory condition.
        </div>
      </div>

      {/* Results List */}
      {loading ? (
        <div className="py-20 text-center text-xs text-slate-500">
          Evaluating student eligibility against active criteria...
        </div>
      ) : matches.length ? (
        <div className="space-y-4">
          {matches.map((m) => (
            <div
              key={m.id}
              className="rounded-xl border border-border bg-card p-6 hover:border-indigo-500/40 transition-all space-y-4"
            >
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] font-semibold uppercase text-indigo-400 bg-indigo-500/10 px-2 py-0.5 rounded">
                      {m.category}
                    </span>
                    {getStatusBadge(m.eligibility_status)}
                  </div>
                  <h3 className="text-base font-bold text-white mt-1">{m.opportunity_title}</h3>
                  <div className="text-xs text-slate-400">{m.organization}</div>
                </div>

                <div className="text-right shrink-0">
                  <div className="text-3xl font-extrabold font-mono text-white tabular-nums">
                    {m.overall_score.toFixed(0)}%
                  </div>
                  <div className="text-[10px] text-slate-400 uppercase tracking-wider">Overall Match Score</div>
                </div>
              </div>

              {/* Eligibility Check Breakdown */}
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-2 pt-2 text-xs font-mono">
                {Object.entries(m.eligibility_checks || {}).map(([key, check]: [string, any]) => (
                  <div
                    key={key}
                    className={`p-2.5 rounded-lg border text-[11px] ${
                      check.passed
                        ? "bg-emerald-500/5 border-emerald-500/20 text-emerald-300"
                        : "bg-red-500/5 border-red-500/20 text-red-300"
                    }`}
                  >
                    <div className="font-bold flex items-center justify-between">
                      <span>{check.check}</span>
                      <span>{check.passed ? "✓" : "✗"}</span>
                    </div>
                    <div className="text-[10px] text-slate-400 mt-1 line-clamp-1">{check.explanation}</div>
                  </div>
                ))}
              </div>

              {/* Matched vs Missing Skills */}
              <div className="flex flex-wrap items-center gap-4 text-xs pt-2">
                {m.matched_skills?.length > 0 && (
                  <div className="flex items-center gap-1.5 flex-wrap">
                    <span className="text-slate-400 font-medium">Matched Skills:</span>
                    {m.matched_skills.map((s: string, idx: number) => (
                      <span
                        key={idx}
                        className="bg-emerald-500/10 text-emerald-300 px-2 py-0.5 rounded text-[11px] border border-emerald-500/20"
                      >
                        ✓ {s}
                      </span>
                    ))}
                  </div>
                )}

                {m.missing_requirements?.length > 0 && (
                  <div className="flex items-center gap-1.5 flex-wrap">
                    <span className="text-slate-400 font-medium">Missing Requirements:</span>
                    {m.missing_requirements.map((s: string, idx: number) => (
                      <span
                        key={idx}
                        className="bg-amber-500/10 text-amber-300 px-2 py-0.5 rounded text-[11px] border border-amber-500/20"
                      >
                        ! {s}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              {/* Recommendations & Action */}
              <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 pt-3 border-t border-border/60">
                <div className="text-xs text-slate-300">
                  <span className="text-indigo-400 font-semibold">Agent Reasoning: </span>
                  {m.recommendation_reasons?.[0] || "High academic alignment."}
                </div>

                <button
                  onClick={async () => {
                    await api.prepareApplication(m.opportunity_id);
                    window.location.href = "/workspace";
                  }}
                  className="flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow hover:bg-indigo-500 shrink-0"
                >
                  Prepare Application <ArrowRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="py-20 text-center rounded-xl border border-dashed border-border bg-slate-900/30">
          <p className="text-xs text-slate-400">
            No match results calculated yet. Click &quot;Run Matching Engine&quot; to evaluate all discovered opportunities.
          </p>
        </div>
      )}
    </div>
  );
}
