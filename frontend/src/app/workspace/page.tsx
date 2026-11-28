"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import {
  FileCheck2,
  FileText,
  Save,
  CheckCircle2,
  Send,
  AlertTriangle,
  History,
  ShieldCheck,
  Edit3,
} from "lucide-react";

export default function WorkspacePage() {
  const [applications, setApplications] = useState<any[]>([]);
  const [selectedApp, setSelectedApp] = useState<any | null>(null);
  const [drafts, setDrafts] = useState<any[]>([]);
  const [selectedDraft, setSelectedDraft] = useState<any | null>(null);
  const [editorContent, setEditorContent] = useState("");
  const [saving, setSaving] = useState(false);
  const [requestingApproval, setRequestingApproval] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getApplications()
      .then((apps) => {
        setApplications(apps);
        if (apps.length > 0) {
          setSelectedApp(apps[0]);
        }
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (selectedApp) {
      api.getDrafts(selectedApp.id).then((dList) => {
        setDrafts(dList);
        if (dList.length > 0) {
          setSelectedDraft(dList[0]);
          setEditorContent(dList[0].content);
        }
      });
    }
  }, [selectedApp]);

  const handleSelectDraft = (draft: any) => {
    setSelectedDraft(draft);
    setEditorContent(draft.content);
  };

  const handleSaveDraft = async () => {
    if (!selectedDraft) return;
    setSaving(true);
    try {
      const updated = await api.updateDraft(selectedDraft.id, {
        content: editorContent,
        review_status: "Reviewed",
      });
      setSelectedDraft(updated);
      setDrafts(drafts.map((d) => (d.id === updated.id ? updated : d)));
      alert("Draft saved and marked as Reviewed.");
    } catch {
      alert("Failed to save draft.");
    } finally {
      setSaving(false);
    }
  };

  const handleRequestApproval = async () => {
    if (!selectedApp) return;
    setRequestingApproval(true);
    try {
      await api.requestSubmissionApproval(selectedApp.id);
      alert("Application marked as Awaiting Approval. Transferred to Approval Center for single-use authorization.");
      window.location.href = "/approvals";
    } catch (err: any) {
      alert(`Approval request failed: ${err.message}`);
    } finally {
      setRequestingApproval(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-[75vh] items-center justify-center text-xs text-slate-400">
        Loading Application Workspaces...
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border pb-4">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <FileCheck2 className="h-5 w-5 text-indigo-400" />
            Application Workspace & Drafting Engine
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Truthful, factual academic application statement generator with manual editing and version control.
          </p>
        </div>

        {selectedApp && (
          <div className="flex items-center gap-3">
            <span className="text-xs text-slate-400">
              Status: <span className="text-indigo-400 font-semibold">{selectedApp.status}</span>
            </span>
            <button
              onClick={handleRequestApproval}
              disabled={requestingApproval}
              className="flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white shadow hover:bg-emerald-500 disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" />
              {requestingApproval ? "Requesting..." : "Ready to Submit (Request Approval)"}
            </button>
          </div>
        )}
      </div>

      {/* Anti-Hallucination Guarantee Banner */}
      <div className="rounded-xl border border-indigo-500/20 bg-indigo-950/20 p-4 text-xs text-indigo-200 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <ShieldCheck className="h-4 w-4 text-emerald-400" />
          <span>
            <strong>Zero-Hallucination Policy:</strong> Drafts synthesize exclusively declared student profile
            attributes. Missing required institutional or lab details are flagged for your explicit input.
          </span>
        </div>
      </div>

      {/* Main Workspace Split */}
      {applications.length > 0 ? (
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* Sidebar: Applications & Drafts */}
          <div className="lg:col-span-1 space-y-4">
            <div className="rounded-xl border border-border bg-card p-4 space-y-3">
              <h3 className="text-xs font-semibold uppercase text-slate-400 tracking-wider">
                Select Opportunity
              </h3>
              <div className="space-y-1.5">
                {applications.map((app) => (
                  <button
                    key={app.id}
                    onClick={() => setSelectedApp(app)}
                    className={`w-full text-left p-2.5 rounded-lg text-xs transition-all ${
                      selectedApp?.id === app.id
                        ? "bg-indigo-600/20 text-indigo-300 border border-indigo-500/40"
                        : "text-slate-300 hover:bg-slate-900 border border-transparent"
                    }`}
                  >
                    <div className="font-bold truncate">{app.opportunity_title}</div>
                    <div className="text-[10px] text-slate-400 mt-0.5">{app.organization}</div>
                  </button>
                ))}
              </div>
            </div>

            <div className="rounded-xl border border-border bg-card p-4 space-y-3">
              <h3 className="text-xs font-semibold uppercase text-slate-400 tracking-wider">
                Generated Materials (5)
              </h3>
              <div className="space-y-1.5">
                {drafts.map((d) => (
                  <button
                    key={d.id}
                    onClick={() => handleSelectDraft(d)}
                    className={`w-full text-left p-2.5 rounded-lg text-xs flex items-center justify-between transition-all ${
                      selectedDraft?.id === d.id
                        ? "bg-slate-800 text-white border border-slate-700"
                        : "text-slate-400 hover:bg-slate-900 border border-transparent"
                    }`}
                  >
                    <div className="flex items-center gap-2 truncate">
                      <FileText className="h-3.5 w-3.5 text-indigo-400 shrink-0" />
                      <span className="truncate">{d.title}</span>
                    </div>
                    <span className="text-[10px] font-mono text-slate-500">v{d.version}</span>
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Main Editor */}
          <div className="lg:col-span-3 rounded-xl border border-border bg-card p-6 flex flex-col justify-between space-y-4">
            {selectedDraft ? (
              <>
                <div className="flex items-center justify-between border-b border-border/60 pb-3">
                  <div>
                    <h2 className="text-base font-bold text-white flex items-center gap-2">
                      <Edit3 className="h-4 w-4 text-indigo-400" />
                      {selectedDraft.title}
                    </h2>
                    <div className="text-[11px] text-slate-400 mt-0.5">
                      Document Type: {selectedDraft.document_type} • Version {selectedDraft.version}
                    </div>
                  </div>

                  <button
                    onClick={handleSaveDraft}
                    disabled={saving}
                    className="flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-1.5 text-xs font-semibold text-white shadow hover:bg-indigo-500 disabled:opacity-50"
                  >
                    <Save className="h-3.5 w-3.5" />
                    {saving ? "Saving..." : "Save Draft"}
                  </button>
                </div>

                <textarea
                  value={editorContent}
                  onChange={(e) => setEditorContent(e.target.value)}
                  className="w-full flex-1 min-h-[420px] rounded-lg border border-border bg-slate-950 p-4 font-mono text-xs text-slate-200 leading-relaxed outline-none focus:border-indigo-500 resize-y"
                  placeholder="Application document draft content..."
                />

                <div className="flex items-center justify-between text-[11px] text-slate-500 pt-2 border-t border-border/60">
                  <span>Character count: {editorContent.length}</span>
                  <span>Review Status: {selectedDraft.review_status}</span>
                </div>
              </>
            ) : (
              <div className="py-32 text-center text-xs text-slate-500">
                Select an application draft to review and refine.
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="py-24 text-center rounded-xl border border-dashed border-border bg-slate-900/30">
          <p className="text-xs text-slate-400 mb-3">No active application workspaces found.</p>
          <Link
            href="/discovery"
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500"
          >
            Discover Opportunities
          </Link>
        </div>
      )}
    </div>
  );
}
