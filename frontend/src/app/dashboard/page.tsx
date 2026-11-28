"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  Compass,
  Layers,
  FileCheck2,
  CheckCircle2,
  Clock,
  Activity,
  ArrowRight,
  Sparkles,
  ShieldAlert,
  Play,
  RotateCw,
} from "lucide-react";

export default function DashboardPage() {
  const { user } = useAuth();
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [runningAgent, setRunningAgent] = useState(false);

  const fetchStats = () => {
    api
      .getDashboardStats()
      .then((s) => {
        setStats(s);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    fetchStats();
    const interval = setInterval(fetchStats, 5000);
    return () => clearInterval(interval);
  }, []);

  const triggerAgentRun = async () => {
    setRunningAgent(true);
    try {
      await api.startAgent();
      fetchStats();
    } catch (err: any) {
      alert(`Agent run failed: ${err.message}`);
    } finally {
      setRunningAgent(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-[75vh] items-center justify-center text-xs text-slate-400">
        Loading live operational database metrics...
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8 space-y-8">
      {/* Welcome Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 rounded-xl border border-border bg-gradient-to-r from-card via-slate-900 to-indigo-950/40 p-6">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
              Autonomous Operations
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/10 px-2 py-0.5 text-[11px] font-medium text-emerald-400 border border-emerald-500/20">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
              Agent Status: {stats?.agent_status || "Idle"}
            </span>
          </div>
          <h1 className="text-2xl font-bold text-white tracking-tight">
            Welcome back, {user?.full_name || "Academic Researcher"}
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Current Task: {stats?.current_task || "System active and listening for opportunities"}
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={triggerAgentRun}
            disabled={runningAgent || stats?.agent_status === "Running"}
            className="flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-xs font-semibold text-white shadow-md hover:bg-indigo-500 disabled:opacity-50 transition-all"
          >
            <Play className="h-3.5 w-3.5 fill-current" />
            {runningAgent ? "Initializing Agent..." : "Trigger Discovery Cycle"}
          </button>
          <Link
            href="/agent"
            className="flex items-center gap-2 rounded-lg border border-border bg-slate-900/60 px-4 py-2.5 text-xs font-semibold text-slate-200 hover:bg-slate-800"
          >
            <Activity className="h-3.5 w-3.5 text-indigo-400" />
            Live Telemetry
          </Link>
        </div>
      </div>

      {/* Metrics Grid (Actual Database Values Only) */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        {[
          {
            label: "Total Discovered",
            value: stats?.total_discovered ?? 0,
            icon: Compass,
            color: "text-blue-400",
            bg: "bg-blue-500/10 border-blue-500/20",
          },
          {
            label: "Verified Portals",
            value: stats?.verified_opportunities ?? 0,
            icon: CheckCircle2,
            color: "text-emerald-400",
            bg: "bg-emerald-500/10 border-emerald-500/20",
          },
          {
            label: "Eligible Matches",
            value: stats?.eligible_matches ?? 0,
            icon: Layers,
            color: "text-indigo-400",
            bg: "bg-indigo-500/10 border-indigo-500/20",
          },
          {
            label: "Applications Active",
            value: stats?.applications_in_progress ?? 0,
            icon: FileCheck2,
            color: "text-violet-400",
            bg: "bg-violet-500/10 border-violet-500/20",
          },
          {
            label: "Pending Approvals",
            value: stats?.pending_approvals ?? 0,
            icon: ShieldAlert,
            color: "text-amber-400",
            bg: "bg-amber-500/10 border-amber-500/20",
          },
        ].map((m, idx) => {
          const Icon = m.icon;
          return (
            <div key={idx} className="rounded-xl border border-border bg-card p-4">
              <div className="flex items-center justify-between mb-2">
                <span className="text-[11px] font-medium text-slate-400">{m.label}</span>
                <div className={`p-1.5 rounded-md border ${m.bg}`}>
                  <Icon className={`h-4 w-4 ${m.color}`} />
                </div>
              </div>
              <div className="text-2xl font-bold font-mono text-white tabular-nums">{m.value}</div>
            </div>
          );
        })}
      </div>

      {/* Upcoming Deadlines & Recent Agent Activities */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Upcoming Deadlines */}
        <div className="rounded-xl border border-border bg-card p-5">
          <div className="flex items-center justify-between border-b border-border pb-3 mb-4">
            <h2 className="text-sm font-semibold text-white flex items-center gap-2">
              <Clock className="h-4 w-4 text-indigo-400" />
              Verified Upcoming Deadlines
            </h2>
            <Link href="/discovery" className="text-xs text-indigo-400 hover:text-indigo-300 flex items-center gap-1">
              View All <ArrowRight className="h-3 w-3" />
            </Link>
          </div>

          <div className="space-y-3">
            {stats?.upcoming_deadlines?.length ? (
              stats.upcoming_deadlines.map((opp: any) => (
                <div
                  key={opp.id}
                  className="flex items-center justify-between p-3 rounded-lg border border-border/80 bg-slate-900/60 hover:border-slate-700"
                >
                  <div className="max-w-[70%]">
                    <h3 className="text-xs font-semibold text-white truncate">{opp.title}</h3>
                    <div className="text-[11px] text-slate-400 truncate mt-0.5">
                      {opp.organization} • {opp.category}
                    </div>
                  </div>
                  <div className="text-right">
                    <span className="inline-block text-[11px] font-mono font-medium text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded border border-amber-500/20">
                      {opp.days_left}d remaining
                    </span>
                    <div className="text-[10px] text-slate-500 mt-1">{opp.deadline?.split("T")[0]}</div>
                  </div>
                </div>
              ))
            ) : (
              <div className="text-center py-8 text-xs text-slate-500">
                No active deadlines found. Trigger discovery above.
              </div>
            )}
          </div>
        </div>

        {/* Recent Activities Audit Trail */}
        <div className="rounded-xl border border-border bg-card p-5">
          <div className="flex items-center justify-between border-b border-border pb-3 mb-4">
            <h2 className="text-sm font-semibold text-white flex items-center gap-2">
              <Activity className="h-4 w-4 text-emerald-400" />
              Recent Agent Activities
            </h2>
            <Link href="/agent" className="text-xs text-indigo-400 hover:text-indigo-300 flex items-center gap-1">
              Full Audit Trail <ArrowRight className="h-3 w-3" />
            </Link>
          </div>

          <div className="space-y-3 font-mono text-xs">
            {stats?.recent_activities?.length ? (
              stats.recent_activities.map((act: any) => (
                <div
                  key={act.id}
                  className="p-3 rounded-lg border border-border/80 bg-slate-900/60 flex items-start justify-between gap-3"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-indigo-400 font-semibold uppercase text-[10px]">
                        [{act.agent_node}]
                      </span>
                      <span className="text-white text-xs">{act.action}</span>
                    </div>
                    <p className="text-slate-400 text-[11px] mt-1 font-sans line-clamp-1">{act.summary}</p>
                  </div>
                  <span
                    className={`shrink-0 text-[10px] px-2 py-0.5 rounded ${
                      act.result === "Success"
                        ? "bg-emerald-500/15 text-emerald-400 border border-emerald-500/30"
                        : "bg-red-500/15 text-red-400 border border-red-500/30"
                    }`}
                  >
                    {act.result}
                  </span>
                </div>
              ))
            ) : (
              <div className="text-center py-8 text-xs text-slate-500">
                No recent activities logged yet.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
