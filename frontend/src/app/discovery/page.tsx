"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import {
  Compass,
  Search,
  Filter,
  Plus,
  ExternalLink,
  ShieldCheck,
  CheckCircle2,
  Calendar,
  MapPin,
  DollarSign,
  AlertTriangle,
  RotateCw,
  X,
} from "lucide-react";

export default function DiscoveryPage() {
  const [opportunities, setOpportunities] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");
  const [sortBy, setSortBy] = useState("relevance");

  // Import modal
  const [showImportModal, setShowImportModal] = useState(false);
  const [importUrl, setImportUrl] = useState("");
  const [importing, setImporting] = useState(false);
  const [importError, setImportError] = useState<string | null>(null);

  // Detail modal
  const [selectedOpp, setSelectedOpp] = useState<any | null>(null);

  const categories = [
    "all",
    "Scholarships",
    "Research Internships",
    "Research Fellowships",
    "Academic Competitions",
    "Hackathons",
    "Student Innovation Challenges",
    "Conferences",
    "Grants",
    "Training Programmes",
    "Academic Programmes",
  ];

  const fetchOpps = () => {
    setLoading(true);
    api
      .getOpportunities({
        category: category !== "all" ? category : undefined,
        query: query.trim() ? query.trim() : undefined,
        sort_by: sortBy,
      })
      .then((data) => {
        setOpportunities(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    fetchOpps();
  }, [category, sortBy]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    fetchOpps();
  };

  const handleImport = async (e: React.FormEvent) => {
    e.preventDefault();
    setImporting(true);
    setImportError(null);

    try {
      await api.importOpportunity(importUrl);
      setShowImportModal(false);
      setImportUrl("");
      fetchOpps();
    } catch (err: any) {
      setImportError(err.message || "Failed to import opportunity from URL.");
    } finally {
      setImporting(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border pb-4">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <Compass className="h-5 w-5 text-indigo-400" />
            Verified Opportunity Discovery
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Real-world academic opportunities, internships, and fellowships with verifiable provenance.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowImportModal(true)}
            className="flex items-center gap-1.5 rounded-lg border border-indigo-500/30 bg-indigo-600/15 px-3 py-1.5 text-xs font-semibold text-indigo-300 hover:bg-indigo-600/25"
          >
            <Plus className="h-3.5 w-3.5" /> Import URL
          </button>
          <button
            onClick={fetchOpps}
            title="Refresh"
            className="rounded-lg border border-border p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <RotateCw className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-col md:flex-row items-center gap-3">
        <form onSubmit={handleSearch} className="relative flex-1 w-full">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by keywords, university, skill, or organization..."
            className="w-full rounded-lg border border-border bg-card py-2 pl-9 pr-3 text-xs text-white placeholder-slate-500 outline-none focus:border-indigo-500"
          />
        </form>

        <div className="flex items-center gap-2 w-full md:w-auto">
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="rounded-lg border border-border bg-card py-2 px-3 text-xs text-slate-300 outline-none focus:border-indigo-500 max-w-[200px]"
          >
            {categories.map((c) => (
              <option key={c} value={c}>
                {c === "all" ? "All Categories" : c}
              </option>
            ))}
          </select>

          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="rounded-lg border border-border bg-card py-2 px-3 text-xs text-slate-300 outline-none focus:border-indigo-500"
          >
            <option value="relevance">Sort: Relevance</option>
            <option value="deadline">Sort: Deadline</option>
            <option value="created_at">Sort: Newest</option>
          </select>
        </div>
      </div>

      {/* Opportunity Grid */}
      {loading ? (
        <div className="py-20 text-center text-xs text-slate-500">
          Querying verified opportunity repositories...
        </div>
      ) : opportunities.length ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {opportunities.map((opp) => (
            <div
              key={opp.id}
              onClick={() => setSelectedOpp(opp)}
              className="flex flex-col justify-between rounded-xl border border-border bg-card p-5 hover:border-indigo-500/50 hover:shadow-lg transition-all cursor-pointer group"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span className="text-[10px] font-semibold uppercase tracking-wider text-indigo-400 bg-indigo-500/10 px-2 py-0.5 rounded border border-indigo-500/20">
                    {opp.category}
                  </span>
                  <span className="flex items-center gap-1 text-[10px] text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded">
                    <CheckCircle2 className="h-3 w-3" /> {opp.verification_status}
                  </span>
                </div>

                <h3 className="text-sm font-bold text-white group-hover:text-indigo-300 transition-colors line-clamp-2">
                  {opp.title}
                </h3>
                <div className="text-xs text-slate-400 mt-1 font-medium">{opp.organization}</div>

                <p className="text-xs text-slate-300 mt-3 line-clamp-3 leading-relaxed">
                  {opp.description}
                </p>
              </div>

              <div className="mt-5 pt-4 border-t border-border/60 space-y-2 text-xs">
                {opp.funding_details && (
                  <div className="flex items-center gap-1.5 text-emerald-400 text-[11px] font-medium truncate">
                    <DollarSign className="h-3.5 w-3.5 shrink-0" />
                    <span className="truncate">{opp.funding_details}</span>
                  </div>
                )}

                <div className="flex items-center justify-between text-[11px] text-slate-400">
                  <div className="flex items-center gap-1">
                    <MapPin className="h-3 w-3 text-slate-500" />
                    <span className="truncate max-w-[120px]">{opp.location}</span>
                  </div>
                  <div className="flex items-center gap-1 font-mono text-amber-400">
                    <Calendar className="h-3 w-3" />
                    <span>{opp.deadline ? opp.deadline.split("T")[0] : "Rolling"}</span>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="py-20 text-center rounded-xl border border-dashed border-border bg-slate-900/30">
          <p className="text-xs text-slate-400">No opportunities matching your criteria found.</p>
        </div>
      )}

      {/* Manual URL Import Modal */}
      {showImportModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="w-full max-w-lg rounded-2xl border border-border bg-card p-6 shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-border">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Plus className="h-4 w-4 text-indigo-400" /> Import External Opportunity URL
              </h3>
              <button
                onClick={() => setShowImportModal(false)}
                className="text-slate-400 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="mt-3 text-xs text-slate-300">
              Paste the public application or announcement URL. The crawler isolates untrusted text, detects prompt
              injection attempts, and validates deadlines.
            </div>

            {importError && (
              <div className="mt-3 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-xs text-red-300">
                {importError}
              </div>
            )}

            <form onSubmit={handleImport} className="mt-4 space-y-4">
              <div>
                <label className="block text-xs text-slate-300 mb-1">Opportunity Webpage URL</label>
                <input
                  type="url"
                  required
                  value={importUrl}
                  onChange={(e) => setImportUrl(e.target.value)}
                  placeholder="https://university.edu/fellowship/apply"
                  className="w-full rounded-lg border border-border bg-slate-900 p-2.5 text-xs text-white outline-none focus:border-indigo-500"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowImportModal(false)}
                  className="rounded-lg border border-border px-4 py-2 text-xs font-semibold text-slate-300 hover:bg-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={importing}
                  className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-md hover:bg-indigo-500 disabled:opacity-50"
                >
                  {importing ? "Crawling & Validating..." : "Import & Validate"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Opportunity Detail & Evidence Modal */}
      {selectedOpp && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="w-full max-w-2xl max-h-[90vh] overflow-y-auto rounded-2xl border border-border bg-card p-6 shadow-2xl">
            <div className="flex items-start justify-between pb-4 border-b border-border">
              <div>
                <span className="text-[10px] font-semibold uppercase text-indigo-400 bg-indigo-500/10 px-2 py-0.5 rounded">
                  {selectedOpp.category}
                </span>
                <h2 className="text-base font-bold text-white mt-1">{selectedOpp.title}</h2>
                <div className="text-xs text-slate-400">{selectedOpp.organization}</div>
              </div>
              <button
                onClick={() => setSelectedOpp(null)}
                className="text-slate-400 hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-4 space-y-4 text-xs">
              <div>
                <h4 className="font-semibold text-slate-300 mb-1">Description</h4>
                <p className="text-slate-300 leading-relaxed bg-slate-900/60 p-3 rounded-lg border border-border">
                  {selectedOpp.description}
                </p>
              </div>

              {selectedOpp.funding_details && (
                <div>
                  <h4 className="font-semibold text-slate-300 mb-1">Funding Details</h4>
                  <p className="text-emerald-400 bg-emerald-500/10 p-2.5 rounded-lg border border-emerald-500/20 font-medium">
                    {selectedOpp.funding_details}
                  </p>
                </div>
              )}

              {selectedOpp.required_skills?.length > 0 && (
                <div>
                  <h4 className="font-semibold text-slate-300 mb-1">Required Competencies</h4>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedOpp.required_skills.map((s: string, idx: number) => (
                      <span
                        key={idx}
                        className="bg-slate-800 text-slate-200 px-2.5 py-0.5 rounded-full text-[11px] border border-border"
                      >
                        {s}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div>
                <h4 className="font-semibold text-slate-300 mb-1">Provenance & Evidence Audit</h4>
                <div className="bg-slate-950 p-3 rounded-lg border border-border font-mono text-[11px] space-y-1 text-slate-400">
                  <div>Source: {selectedOpp.source_url}</div>
                  <div>Canonical Hash: {selectedOpp.canonical_hash}</div>
                  <div>Confidence: {(selectedOpp.extraction_confidence * 100).toFixed(0)}%</div>
                  <div>
                    Evidence Quote:{" "}
                    {selectedOpp.evidence_references?.deadline_evidence || "Verified official portal"}
                  </div>
                </div>
              </div>

              <div className="flex items-center justify-between pt-4 border-t border-border">
                <a
                  href={selectedOpp.application_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-1.5 text-indigo-400 hover:text-indigo-300 font-semibold"
                >
                  Visit Portal Directly <ExternalLink className="h-3.5 w-3.5" />
                </a>

                <button
                  onClick={async () => {
                    await api.prepareApplication(selectedOpp.id);
                    setSelectedOpp(null);
                    window.location.href = "/workspace";
                  }}
                  className="rounded-lg bg-indigo-600 px-4 py-2 text-white font-semibold shadow hover:bg-indigo-500"
                >
                  Prepare Application Workspace
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
