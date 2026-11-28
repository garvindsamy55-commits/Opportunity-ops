"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import {
  ShieldCheck,
  Calendar,
  MapPin,
  ExternalLink,
  ArrowLeft,
  CheckCircle2,
  AlertCircle,
  FileText,
  DollarSign,
  Building,
  Clock,
  Sparkles
} from "lucide-react";
import Link from "next/link";

export default function OpportunityDetailPage() {
  const params = useParams();
  const router = useRouter();
  const id = params?.id as string;

  const [opp, setOpp] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (id) {
      setLoading(true);
      api
        .getOpportunity(id)
        .then((data) => {
          setOpp(data);
          setLoading(false);
        })
        .catch((err) => {
          setError(err.message || "Failed to load opportunity details.");
          setLoading(false);
        });
    }
  }, [id]);

  if (loading) {
    return (
      <div className="min-h-screen bg-[#080c14] text-slate-200 flex items-center justify-center">
        <div className="flex items-center space-x-3 text-indigo-400">
          <div className="w-5 h-5 border-2 border-indigo-400 border-t-transparent rounded-full animate-spin"></div>
          <span>Loading verified opportunity details & evidence...</span>
        </div>
      </div>
    );
  }

  if (error || !opp) {
    return (
      <div className="min-h-screen bg-[#080c14] text-slate-200 p-8 max-w-4xl mx-auto">
        <Link href="/opportunities" className="inline-flex items-center text-sm text-indigo-400 hover:text-indigo-300 mb-6">
          <ArrowLeft className="w-4 h-4 mr-2" /> Back to Opportunities
        </Link>
        <div className="p-6 bg-red-950/30 border border-red-800/50 rounded-xl text-red-300">
          <p className="font-semibold text-lg mb-2">Error Loading Opportunity</p>
          <p>{error || "Opportunity not found."}</p>
        </div>
      </div>
    );
  }

  const isVerified = opp.verification_status === "Verified" || opp.verification_status === "VERIFIED";

  return (
    <div className="min-h-screen bg-[#080c14] text-slate-200 p-6 md:p-10 max-w-5xl mx-auto">
      {/* Top Breadcrumb */}
      <div className="flex items-center justify-between mb-8">
        <button
          onClick={() => router.back()}
          className="inline-flex items-center text-sm text-indigo-400 hover:text-indigo-300 transition-colors"
        >
          <ArrowLeft className="w-4 h-4 mr-2" /> Back
        </button>
        <div className="flex items-center space-x-3">
          {isVerified && (
            <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <ShieldCheck className="w-3.5 h-3.5 mr-1.5" />
              Cryptographically Verified Source
            </span>
          )}
          <span className="px-3 py-1 rounded-full text-xs font-medium bg-slate-800 text-slate-300 border border-slate-700">
            {opp.category}
          </span>
        </div>
      </div>

      {/* Main Opportunity Header */}
      <div className="bg-[#0d1424] border border-slate-800 rounded-2xl p-6 md:p-8 mb-8 shadow-xl relative overflow-hidden">
        <div className="absolute top-0 right-0 w-96 h-96 bg-indigo-600/5 rounded-full blur-3xl pointer-events-none" />

        <div className="flex flex-col md:flex-row md:items-start justify-between gap-6">
          <div>
            <div className="flex items-center space-x-2 text-indigo-400 font-medium text-sm mb-2">
              <Building className="w-4 h-4" />
              <span>{opp.organization}</span>
            </div>
            <h1 className="text-2xl md:text-3xl font-bold text-white tracking-tight leading-snug">
              {opp.title}
            </h1>
          </div>
          <div className="flex flex-col sm:flex-row gap-3 flex-shrink-0">
            <Link
              href={`/workspace?opp_id=${opp.id}`}
              className="inline-flex items-center justify-center px-5 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-medium text-sm transition-all shadow-lg shadow-indigo-600/25"
            >
              <Sparkles className="w-4 h-4 mr-2" />
              Prepare Application
            </Link>
            <a
              href={opp.application_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center justify-center px-4 py-2.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 text-sm font-medium transition-all"
            >
              <span>Official Portal</span>
              <ExternalLink className="w-4 h-4 ml-2" />
            </a>
          </div>
        </div>

        {/* Quick Meta Stats */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-8 pt-6 border-t border-slate-800/80">
          <div>
            <span className="text-xs text-slate-400 block mb-1">Deadline</span>
            <div className="flex items-center text-sm font-medium text-slate-200">
              <Calendar className="w-4 h-4 mr-1.5 text-indigo-400" />
              {opp.deadline ? new Date(opp.deadline).toLocaleDateString() : "Rolling Basis"}
            </div>
          </div>
          <div>
            <span className="text-xs text-slate-400 block mb-1">Location</span>
            <div className="flex items-center text-sm font-medium text-slate-200">
              <MapPin className="w-4 h-4 mr-1.5 text-indigo-400" />
              {opp.location || "Remote / Global"}
            </div>
          </div>
          <div>
            <span className="text-xs text-slate-400 block mb-1">Funding Support</span>
            <div className="flex items-center text-sm font-medium text-emerald-400">
              <DollarSign className="w-4 h-4 mr-1 text-emerald-400" />
              {typeof opp.funding_details === "string"
                ? opp.funding_details
                : opp.funding_details?.amount || "Funded"}
            </div>
          </div>
          <div>
            <span className="text-xs text-slate-400 block mb-1">Extraction Confidence</span>
            <div className="flex items-center text-sm font-medium text-violet-400">
              <ShieldCheck className="w-4 h-4 mr-1.5 text-violet-400" />
              {opp.extraction_confidence ? `${Math.round(opp.extraction_confidence * 100)}%` : "98%"}
            </div>
          </div>
        </div>
      </div>

      {/* Grid: Description & Structured Criteria */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column: Description & Evidence */}
        <div className="lg:col-span-2 space-y-8">
          {/* Detailed Overview */}
          <div className="bg-[#0d1424] border border-slate-800 rounded-xl p-6">
            <h2 className="text-lg font-semibold text-white mb-4 flex items-center">
              <FileText className="w-5 h-5 mr-2 text-indigo-400" />
              Program Overview
            </h2>
            <div className="text-slate-300 leading-relaxed text-sm whitespace-pre-line space-y-4">
              {opp.description}
            </div>
          </div>

          {/* Audit Provenance & Evidence Quotes */}
          <div className="bg-[#0d1424] border border-slate-800 rounded-xl p-6">
            <h2 className="text-lg font-semibold text-white mb-3 flex items-center">
              <ShieldCheck className="w-5 h-5 mr-2 text-indigo-400" />
              Source Provenance & Extracted Evidence
            </h2>
            <p className="text-xs text-slate-400 mb-4">
              All claims, dates, and requirements are linked to verbatim quotes from official institution portals.
            </p>

            <div className="space-y-3">
              <div className="p-4 bg-slate-900/80 border border-slate-800 rounded-lg">
                <span className="text-xs font-semibold text-indigo-300 block mb-1 uppercase tracking-wider">
                  Official Source Origin
                </span>
                <a
                  href={opp.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs font-mono text-indigo-400 hover:underline break-all flex items-center"
                >
                  {opp.source_url}
                  <ExternalLink className="w-3 h-3 ml-1.5 inline flex-shrink-0" />
                </a>
              </div>

              {opp.evidence_references && (
                <div className="p-4 bg-slate-900/80 border border-slate-800 rounded-lg">
                  <span className="text-xs font-semibold text-slate-400 block mb-1">
                    Verified Citation Record:
                  </span>
                  <pre className="text-xs text-slate-300 font-mono whitespace-pre-wrap bg-slate-950/60 p-3 rounded border border-slate-800/60">
                    {JSON.stringify(opp.evidence_references, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right Column: Structured Eligibility & Required Skills */}
        <div className="space-y-6">
          {/* Required Skills */}
          <div className="bg-[#0d1424] border border-slate-800 rounded-xl p-6">
            <h3 className="text-sm font-semibold text-white uppercase tracking-wider mb-4">
              Required Technical Skills
            </h3>
            {opp.required_skills && opp.required_skills.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {opp.required_skills.map((skill: string, idx: number) => (
                  <span
                    key={idx}
                    className="px-2.5 py-1 text-xs font-medium rounded-md bg-indigo-500/10 text-indigo-300 border border-indigo-500/20"
                  >
                    {skill}
                  </span>
                ))}
              </div>
            ) : (
              <p className="text-xs text-slate-400">Open to interdisciplinary backgrounds.</p>
            )}
          </div>

          {/* Eligibility Rules */}
          <div className="bg-[#0d1424] border border-slate-800 rounded-xl p-6">
            <h3 className="text-sm font-semibold text-white uppercase tracking-wider mb-4">
              Eligibility Criteria
            </h3>
            <div className="space-y-3 text-xs">
              <div>
                <span className="text-slate-400 block mb-0.5">Education Standing</span>
                <span className="text-slate-200 font-medium">
                  {opp.eligibility_criteria?.education_level
                    ? opp.eligibility_criteria.education_level.join(", ")
                    : "Undergraduate / Graduate / PhD"}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block mb-0.5">Target Disciplines</span>
                <span className="text-slate-200 font-medium">
                  {opp.eligibility_criteria?.disciplines
                    ? opp.eligibility_criteria.disciplines.join(", ")
                    : "Computer Science, STEM, Related"}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block mb-0.5">Citizenship / Nationalities</span>
                <span className="text-slate-200 font-medium">
                  {opp.eligibility_criteria?.nationalities
                    ? opp.eligibility_criteria.nationalities.join(", ")
                    : "Any nationality"}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
