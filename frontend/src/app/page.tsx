"use client";

import Link from "next/link";
import {
  Compass,
  Sparkles,
  ArrowRight,
  ShieldCheck,
  Cpu,
  Layers,
  FileCheck,
  CheckCircle,
  ExternalLink,
  Lock,
  Zap,
} from "lucide-react";

export default function LandingPage() {
  const categories = [
    { title: "Scholarships", count: "Oxford, Cambridge, Gates", color: "from-blue-500 to-indigo-500" },
    { title: "Research Internships", count: "CERN, Max Planck, MIT", color: "from-indigo-500 to-violet-500" },
    { title: "Research Fellowships", count: "NSF, OpenAI Residency", color: "from-violet-500 to-purple-500" },
    { title: "Academic Competitions", count: "Putnam, ICPC, Math Olympiads", color: "from-purple-500 to-pink-500" },
    { title: "Hackathons", count: "HackMIT, CalHacks, ETHGlobal", color: "from-pink-500 to-rose-500" },
    { title: "Innovation Challenges", count: "NASA Space Apps, XPRIZE", color: "from-cyan-500 to-blue-500" },
    { title: "Conferences", count: "NeurIPS, ICML, ACM SIGKDD", color: "from-emerald-500 to-teal-500" },
    { title: "Grants", count: "Google PhD, AWS Research", color: "from-amber-500 to-orange-500" },
    { title: "Training Programmes", count: "Oxford AI Summer School", color: "from-blue-600 to-cyan-500" },
    { title: "Academic Programmes", count: "Cambridge Part III Math", color: "from-indigo-600 to-purple-600" },
  ];

  return (
    <div className="flex flex-col items-center">
      {/* Hero Section */}
      <section className="relative w-full max-w-7xl px-4 pt-20 pb-16 sm:px-6 lg:px-8 flex flex-col items-center text-center">
        {/* Glow backdrop */}
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[300px] bg-gradient-to-tr from-indigo-600/20 via-purple-600/15 to-transparent blur-[120px] pointer-events-none" />

        {/* Badge */}
        <div className="inline-flex items-center gap-2 rounded-full border border-indigo-500/30 bg-indigo-500/10 px-3.5 py-1 text-xs font-semibold text-indigo-300 mb-6 backdrop-blur-sm">
          <Sparkles className="h-3.5 w-3.5 text-indigo-400" />
          <span>72-Hour AI Agent Hackathon Track: Research & Study</span>
        </div>

        {/* Headline */}
        <h1 className="text-4xl font-extrabold tracking-tight text-white sm:text-6xl md:text-7xl max-w-4xl">
          Your Next Opportunity{" "}
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-400 via-violet-300 to-cyan-400">
            Shouldn&apos;t Be an Accident.
          </span>
        </h1>

        {/* Subheading */}
        <p className="mt-6 text-lg sm:text-xl text-slate-300 max-w-2xl leading-relaxed">
          An autonomous AI agent that discovers opportunities, verifies eligibility, prepares truthful applications,
          and manages deadlines with strict human supervision.
        </p>

        {/* CTA Buttons */}
        <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
          <Link
            href="/register"
            className="flex items-center gap-2 rounded-lg bg-indigo-600 px-6 py-3.5 text-sm font-semibold text-white shadow-lg shadow-indigo-600/30 hover:bg-indigo-500 transition-all"
          >
            Start Discovering
            <ArrowRight className="h-4 w-4" />
          </Link>
          <a
            href="#how-it-works"
            className="flex items-center gap-2 rounded-lg border border-border bg-slate-900/60 px-6 py-3.5 text-sm font-semibold text-slate-200 hover:bg-slate-800 transition-all"
          >
            Explore How It Works
          </a>
        </div>

        {/* Live Interactive Product Preview */}
        <div className="mt-16 w-full max-w-5xl rounded-xl border border-border/80 bg-slate-900/80 p-2 sm:p-4 shadow-2xl backdrop-blur-xl glow-border text-left">
          <div className="flex items-center justify-between border-b border-border/60 pb-3 px-2">
            <div className="flex items-center gap-2">
              <span className="h-3 w-3 rounded-full bg-red-500/80" />
              <span className="h-3 w-3 rounded-full bg-amber-500/80" />
              <span className="h-3 w-3 rounded-full bg-emerald-500/80" />
              <span className="ml-2 font-mono text-xs text-slate-400">
                opportunityops://agent-loop/execution-live
              </span>
            </div>
            <div className="flex items-center gap-2 text-xs font-mono text-emerald-400">
              <span className="h-2 w-2 rounded-full bg-emerald-400 animate-ping" />
              <span>ACTIVE WORKFLOW (13 NODES)</span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-4 text-xs font-mono">
            <div className="rounded-lg bg-slate-950/70 p-4 border border-border">
              <div className="text-slate-400 mb-1">STAGE 06: ELIGIBILITY CHECK</div>
              <div className="text-white font-semibold text-sm">CERN Openlab 2027</div>
              <div className="mt-2 text-emerald-400">✓ Education Standing: Undergraduate</div>
              <div className="text-emerald-400">✓ Discipline: Computer Science & AI</div>
              <div className="text-emerald-400">✓ Deadline: Verified (Active)</div>
              <div className="mt-2 text-xs text-indigo-300">Status: 100% Deterministic Match</div>
            </div>

            <div className="rounded-lg bg-slate-950/70 p-4 border border-border">
              <div className="text-slate-400 mb-1">STAGE 09: DRAFTING ENGINE</div>
              <div className="text-white font-semibold text-sm">Personalized Statement</div>
              <div className="mt-2 text-slate-300 italic">
                &quot;My academic focus in Machine Learning and Systems aligns with CERN&apos;s HPC cluster challenges...&quot;
              </div>
              <div className="mt-2 text-xs text-amber-400 font-semibold">
                🛡 Hallucination Check: Verified
              </div>
            </div>

            <div className="rounded-lg bg-slate-950/70 p-4 border border-border">
              <div className="text-slate-400 mb-1">STAGE 10: APPROVAL GATE</div>
              <div className="text-white font-semibold text-sm">Action: Form Pre-Fill</div>
              <div className="mt-2 text-slate-300">Target: openlab.cern</div>
              <div className="text-amber-400 mt-1">⏸ Paused: Awaiting User Approval</div>
              <div className="mt-2 inline-block bg-indigo-600/30 text-indigo-300 px-2 py-0.5 rounded text-[11px]">
                One-Time Auth Token Required
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* How it Works Section */}
      <section id="how-it-works" className="w-full max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="text-center mb-16">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
            Autonomous Pipeline
          </h2>
          <p className="mt-2 text-3xl font-bold tracking-tight text-white sm:text-4xl">
            How OpportunityOps Operates
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          {[
            {
              step: "01",
              title: "Discover & Verify",
              desc: "Continuously scans vetted scholarship repositories, university pages, and feeds with strict deduplication.",
              icon: Compass,
            },
            {
              step: "02",
              title: "Explainable Matching",
              desc: "Evaluates hard eligibility constraints deterministically before computing semantic skill overlap.",
              icon: Layers,
            },
            {
              step: "03",
              title: "Truthful Drafting",
              desc: "Drafts tailored motivation statements without inventing qualifications or fabricating achievements.",
              icon: FileCheck,
            },
            {
              step: "04",
              title: "Supervised Automation",
              desc: "Uses Playwright in a restricted sandbox to pre-fill forms, stopping for explicit approval before submission.",
              icon: Cpu,
            },
          ].map((item, idx) => {
            const Icon = item.icon;
            return (
              <div key={idx} className="rounded-xl border border-border bg-card p-6 relative overflow-hidden">
                <div className="text-4xl font-extrabold text-slate-800 absolute right-4 top-4 select-none">
                  {item.step}
                </div>
                <div className="h-10 w-10 rounded-lg bg-indigo-600/15 flex items-center justify-center text-indigo-400 mb-4 border border-indigo-500/30">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-base font-bold text-white mb-2">{item.title}</h3>
                <p className="text-xs text-slate-400 leading-relaxed">{item.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Opportunity Categories */}
      <section className="w-full max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="text-center mb-12">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
            Comprehensive Coverage
          </h2>
          <p className="mt-2 text-3xl font-bold tracking-tight text-white sm:text-4xl">
            10 Opportunity Tracks
          </p>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3.5">
          {categories.map((c, i) => (
            <div
              key={i}
              className="rounded-lg border border-border bg-card p-4 hover:border-indigo-500/40 transition-all text-left"
            >
              <div className={`h-1.5 w-8 rounded-full bg-gradient-to-r ${c.color} mb-3`} />
              <div className="font-semibold text-xs text-white">{c.title}</div>
              <div className="text-[11px] text-slate-400 mt-1 truncate">{c.count}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Agent Safety Section */}
      <section className="w-full max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="rounded-2xl border border-indigo-500/30 bg-gradient-to-b from-indigo-950/30 to-slate-900/60 p-8 sm:p-12 relative overflow-hidden">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-1.5 rounded-full bg-indigo-500/20 px-3 py-1 text-xs font-medium text-indigo-300 mb-4">
              <ShieldCheck className="h-4 w-4" />
              <span>Multi-Layer Defense in Depth</span>
            </div>
            <h2 className="text-2xl sm:text-3xl font-bold text-white mb-4">
              Rigorous Security & Guardrails by Design
            </h2>
            <p className="text-sm text-slate-300 leading-relaxed mb-6">
              External data is never trusted. Every step is governed by three permission levels (READ, PREPARE,
              EXECUTE), anti-SSRF IP validation, prompt injection neutralizers, domain allowlisting, and an immediate
              hardware-style emergency kill switch.
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs text-slate-200">
              <div className="flex items-center gap-2">
                <CheckCircle className="h-4 w-4 text-emerald-400" />
                <span>Zero submission without explicit approval</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle className="h-4 w-4 text-emerald-400" />
                <span>Anti-SSRF internal range blocking</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle className="h-4 w-4 text-emerald-400" />
                <span>Sanitized prompt injection isolation</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle className="h-4 w-4 text-emerald-400" />
                <span>Immutable audit trail with execution ID</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="w-full border-t border-border/60 py-8 text-center text-xs text-slate-500">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div>OpportunityOps © 2026. Built for 72-Hour AI Agent Hackathon.</div>
          <div className="flex gap-4 text-slate-400">
            <Link href="/discovery" className="hover:text-white">
              Browse Portals
            </Link>
            <Link href="/agent" className="hover:text-white">
              Agent Telemetry
            </Link>
            <Link href="/approvals" className="hover:text-white">
              Approval Center
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
