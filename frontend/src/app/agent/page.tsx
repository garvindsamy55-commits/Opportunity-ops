"use client";

import { useState, useEffect, useRef } from "react";
import { api } from "@/lib/api";
import {
  ShieldAlert,
  Play,
  Pause,
  StopCircle,
  AlertOctagon,
  Terminal,
  Activity,
  CheckCircle2,
  Clock,
  RotateCw,
} from "lucide-react";

export default function AgentMonitorPage() {
  const [status, setStatus] = useState<any>(null);
  const [events, setEvents] = useState<any[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [killTriggered, setKillTriggered] = useState(false);
  const logEndRef = useRef<HTMLDivElement>(null);

  const fetchStatus = () => {
    api
      .getAgentStatus()
      .then((s) => {
        setStatus(s);
        setLoading(false);
      })
      .catch(() => setLoading(false));

    api
      .getAuditTrail()
      .then((logs) => setAuditLogs(logs))
      .catch(() => {});
  };

  useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, 3000);

    // Setup live Server-Sent Events (SSE)
    const eventSource = new EventSource("http://localhost:8000/api/agent/events");
    eventSource.onmessage = (e) => {
      try {
        const parsed = JSON.parse(e.data);
        setEvents((prev) => [...prev.slice(-100), parsed]);
      } catch {}
    };

    return () => {
      clearInterval(interval);
      eventSource.close();
    };
  }, []);

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [events]);

  const handleStart = async () => {
    await api.startAgent();
    fetchStatus();
  };

  const handlePause = async () => {
    if (status?.execution_id) {
      await api.pauseAgent(status.execution_id);
      fetchStatus();
    }
  };

  const handleResume = async () => {
    if (status?.execution_id) {
      await api.resumeAgent(status.execution_id);
      fetchStatus();
    }
  };

  const handleKillSwitch = async () => {
    const confirm = window.confirm(
      "CONFIRM EMERGENCY KILL SWITCH:\n\nThis will immediately terminate all autonomous operations, cancel background tasks, and revoke execution permissions."
    );
    if (!confirm) return;

    try {
      await api.killSwitch();
      setKillTriggered(true);
      fetchStatus();
    } catch {
      alert("Failed to trigger kill switch.");
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border pb-4">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <ShieldAlert className="h-5 w-5 text-indigo-400" />
            Agent Monitoring Center & Kill Switch
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Real-time execution telemetry, live SSE event stream, and immediate emergency controls.
          </p>
        </div>

        {/* Controls */}
        <div className="flex items-center gap-2">
          <button
            onClick={handleStart}
            disabled={status?.status === "Running"}
            className="flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-1.5 text-xs font-semibold text-white shadow hover:bg-indigo-500 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" /> Start Loop
          </button>

          {status?.is_paused ? (
            <button
              onClick={handleResume}
              className="flex items-center gap-1.5 rounded-lg border border-border bg-slate-800 px-3 py-1.5 text-xs font-semibold text-slate-200 hover:bg-slate-700"
            >
              <Play className="h-3.5 w-3.5" /> Resume
            </button>
          ) : (
            <button
              onClick={handlePause}
              disabled={status?.status !== "Running"}
              className="flex items-center gap-1.5 rounded-lg border border-border bg-slate-800 px-3 py-1.5 text-xs font-semibold text-slate-200 hover:bg-slate-700 disabled:opacity-50"
            >
              <Pause className="h-3.5 w-3.5" /> Pause
            </button>
          )}

          <button
            onClick={handleKillSwitch}
            className="flex items-center gap-1.5 rounded-lg bg-red-600 px-4 py-1.5 text-xs font-bold text-white shadow-lg shadow-red-600/30 hover:bg-red-500 transition-all animate-pulse"
          >
            <AlertOctagon className="h-4 w-4" /> KILL SWITCH
          </button>
        </div>
      </div>

      {/* Kill Switch Banner if active */}
      {(status?.kill_switch_triggered || killTriggered) && (
        <div className="rounded-xl border border-red-500/40 bg-red-950/40 p-4 text-xs text-red-200 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertOctagon className="h-5 w-5 text-red-400" />
            <span className="font-bold">
              EMERGENCY KILL SWITCH ACTIVE: All tool calling, browser automation, and LangGraph executions are locked.
            </span>
          </div>
        </div>
      )}

      {/* Status Details */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs font-mono">
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-slate-400 text-[11px] mb-1">EXECUTION STATE</div>
          <div className="text-lg font-bold text-white flex items-center gap-2">
            <span
              className={`h-2.5 w-2.5 rounded-full ${
                status?.status === "Running"
                  ? "bg-emerald-400 animate-ping"
                  : status?.status === "Paused"
                  ? "bg-amber-400"
                  : "bg-slate-500"
              }`}
            />
            {status?.status || "Idle"}
          </div>
        </div>

        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-slate-400 text-[11px] mb-1">ACTIVE STAGE</div>
          <div className="text-lg font-bold text-indigo-400">{status?.current_stage || "TRIGGER"}</div>
        </div>

        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-slate-400 text-[11px] mb-1">TOTAL DISCOVERIES</div>
          <div className="text-lg font-bold text-white">{status?.total_discoveries ?? 0}</div>
        </div>

        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-slate-400 text-[11px] mb-1">RETRY / ERROR COUNT</div>
          <div className="text-lg font-bold text-white">{status?.retry_count ?? 0}</div>
        </div>
      </div>

      {/* Live SSE Telemetry Terminal */}
      <div className="rounded-xl border border-border bg-slate-950 p-4 space-y-2">
        <div className="flex items-center justify-between border-b border-border/60 pb-2">
          <div className="flex items-center gap-2 text-xs font-mono text-slate-300">
            <Terminal className="h-4 w-4 text-indigo-400" />
            <span>Live Agent Event Stream (SSE WebSocket Telemetry)</span>
          </div>
          <span className="text-[10px] font-mono text-emerald-400 flex items-center gap-1">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" /> CONNECTED
          </span>
        </div>

        <div className="h-64 overflow-y-auto space-y-1 font-mono text-[11px] text-slate-300 pt-2">
          {events.length > 0 ? (
            events.map((evt, idx) => (
              <div key={idx} className="flex items-start gap-2 leading-relaxed">
                <span className="text-slate-500 shrink-0">
                  {evt.timestamp ? evt.timestamp.split("T")[1]?.slice(0, 8) : "--:--:--"}
                </span>
                <span className="text-indigo-400 font-semibold shrink-0">
                  [{evt.node_name || "AGENT"}]
                </span>
                <span
                  className={
                    evt.event_type === "ERROR"
                      ? "text-red-400 font-bold"
                      : evt.event_type === "APPROVAL_REQUIRED"
                      ? "text-amber-400 font-bold"
                      : "text-slate-200"
                  }
                >
                  {evt.message}
                </span>
              </div>
            ))
          ) : (
            <div className="text-slate-600 text-center py-20">
              Awaiting next event from autonomous LangGraph executor...
            </div>
          )}
          <div ref={logEndRef} />
        </div>
      </div>

      {/* Audit Trail Table */}
      <div className="rounded-xl border border-border bg-card p-5 space-y-3">
        <h2 className="text-sm font-bold text-white flex items-center gap-2">
          <Activity className="h-4 w-4 text-indigo-400" /> Complete Audit Trail & Provenance History
        </h2>

        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead className="border-b border-border text-[11px] text-slate-400 uppercase">
              <tr>
                <th className="py-2">Timestamp</th>
                <th className="py-2">Node</th>
                <th className="py-2">Tool</th>
                <th className="py-2">Action</th>
                <th className="py-2">Level</th>
                <th className="py-2">Result</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/40 text-slate-300">
              {auditLogs.slice(0, 15).map((log) => (
                <tr key={log.id} className="hover:bg-slate-900/40">
                  <td className="py-2 text-slate-500">{log.timestamp?.split("T")[1]?.slice(0, 8)}</td>
                  <td className="py-2 text-indigo-400">{log.agent_node}</td>
                  <td className="py-2 text-slate-200">{log.tool_name}</td>
                  <td className="py-2 text-slate-300">{log.action}</td>
                  <td className="py-2 font-bold text-slate-400">{log.permission_level}</td>
                  <td className="py-2">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] ${
                        log.result === "Success"
                          ? "bg-emerald-500/15 text-emerald-400"
                          : "bg-red-500/15 text-red-400"
                      }`}
                    >
                      {log.result}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
