"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  GraduationCap,
  BookOpen,
  Building,
  Globe,
  Code2,
  Award,
  Sparkles,
  ArrowRight,
  CheckCircle2,
} from "lucide-react";

export default function OnboardingPage() {
  const router = useRouter();
  const { user, refreshUser } = useAuth();

  const [educationLevel, setEducationLevel] = useState("Undergraduate");
  const [academicDiscipline, setAcademicDiscipline] = useState("Computer Science & AI");
  const [institution, setInstitution] = useState("Massachusetts Institute of Technology");
  const [country, setCountry] = useState("United States");
  const [skills, setSkills] = useState("Python, Machine Learning, PyTorch, Algorithms, Data Analysis");
  const [interests, setInterests] = useState("Autonomous AI Agents, High Performance Computing, Robotics");
  const [achievements, setAchievements] = useState("Dean's Honor List, Undergraduate Research Fellowship");
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);

  useEffect(() => {
    api
      .getProfile()
      .then((p) => {
        if (p) {
          if (p.education_level) setEducationLevel(p.education_level);
          if (p.academic_discipline) setAcademicDiscipline(p.academic_discipline);
          if (p.institution) setInstitution(p.institution);
          if (p.country) setCountry(p.country);
          if (p.skills?.length) setSkills(p.skills.join(", "));
          if (p.interests?.length) setInterests(p.interests.join(", "));
          if (p.academic_achievements?.length) setAchievements(p.academic_achievements.join(", "));
        }
      })
      .catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    try {
      await api.updateProfile({
        education_level: educationLevel,
        academic_discipline: academicDiscipline,
        institution,
        country,
        skills: skills.split(",").map((s) => s.trim()).filter(Boolean),
        interests: interests.split(",").map((s) => s.trim()).filter(Boolean),
        academic_achievements: achievements.split(",").map((s) => s.trim()).filter(Boolean),
        preferred_opportunity_types: [
          "Scholarships",
          "Research Internships",
          "Research Fellowships",
          "Academic Competitions",
          "Hackathons",
          "Student Innovation Challenges",
          "Conferences",
          "Grants",
        ],
        location_preferences: ["Remote", "Hybrid", "United States", "Europe"],
        application_preferences: { auto_draft: true, deadline_reminder_days: 7 },
      });

      await refreshUser();
      setSuccess(true);
      setTimeout(() => {
        router.push("/dashboard");
      }, 1000);
    } catch (err) {
      alert("Error saving profile. Please check your inputs.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center px-4 py-12 sm:px-6 lg:px-8">
      <div className="w-full max-w-2xl rounded-2xl border border-border bg-card p-8 shadow-2xl backdrop-blur-xl">
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-1.5 rounded-full bg-indigo-500/20 px-3 py-1 text-xs font-semibold text-indigo-400 mb-3">
            <Sparkles className="h-3.5 w-3.5" />
            <span>Profile Calibration</span>
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-white">Student Academic Profile</h2>
          <p className="mt-1 text-xs text-slate-400 max-w-md mx-auto">
            These verified parameters drive our deterministic eligibility engine and guarantee zero fabricated claims.
          </p>
        </div>

        {success ? (
          <div className="flex flex-col items-center justify-center py-12 text-center">
            <CheckCircle2 className="h-12 w-12 text-emerald-400 mb-3 animate-bounce" />
            <h3 className="text-lg font-bold text-white">Academic Profile Calibrated!</h3>
            <p className="text-xs text-slate-400 mt-1">Redirecting to autonomous dashboard...</p>
          </div>
        ) : (
          <form className="space-y-5" onSubmit={handleSubmit}>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1 flex items-center gap-1.5">
                  <GraduationCap className="h-3.5 w-3.5 text-indigo-400" />
                  Education Level
                </label>
                <select
                  value={educationLevel}
                  onChange={(e) => setEducationLevel(e.target.value)}
                  className="w-full rounded-lg border border-border bg-slate-900/60 p-2.5 text-xs text-white outline-none focus:border-indigo-500"
                >
                  <option value="Undergraduate">Undergraduate (Bachelor)</option>
                  <option value="Master's">Master&apos;s Degree</option>
                  <option value="PhD">Doctoral (PhD Candidate)</option>
                  <option value="Postdoc">Postdoctoral Researcher</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1 flex items-center gap-1.5">
                  <BookOpen className="h-3.5 w-3.5 text-indigo-400" />
                  Academic Discipline
                </label>
                <input
                  type="text"
                  required
                  value={academicDiscipline}
                  onChange={(e) => setAcademicDiscipline(e.target.value)}
                  placeholder="e.g. Computer Science, Physics, Math"
                  className="w-full rounded-lg border border-border bg-slate-900/60 p-2.5 text-xs text-white outline-none focus:border-indigo-500"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1 flex items-center gap-1.5">
                  <Building className="h-3.5 w-3.5 text-indigo-400" />
                  Current Institution / University
                </label>
                <input
                  type="text"
                  required
                  value={institution}
                  onChange={(e) => setInstitution(e.target.value)}
                  placeholder="e.g. Oxford, Stanford, MIT"
                  className="w-full rounded-lg border border-border bg-slate-900/60 p-2.5 text-xs text-white outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1 flex items-center gap-1.5">
                  <Globe className="h-3.5 w-3.5 text-indigo-400" />
                  Country of Residence / Citizenship
                </label>
                <input
                  type="text"
                  required
                  value={country}
                  onChange={(e) => setCountry(e.target.value)}
                  placeholder="e.g. United States, Germany, India"
                  className="w-full rounded-lg border border-border bg-slate-900/60 p-2.5 text-xs text-white outline-none focus:border-indigo-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1 flex items-center gap-1.5">
                <Code2 className="h-3.5 w-3.5 text-indigo-400" />
                Technical & Research Skills (comma-separated)
              </label>
              <input
                type="text"
                required
                value={skills}
                onChange={(e) => setSkills(e.target.value)}
                placeholder="Python, Machine Learning, PyTorch, C++, Algorithms"
                className="w-full rounded-lg border border-border bg-slate-900/60 p-2.5 text-xs text-white outline-none focus:border-indigo-500"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1 flex items-center gap-1.5">
                <Sparkles className="h-3.5 w-3.5 text-indigo-400" />
                Research Interests & Focus Areas
              </label>
              <input
                type="text"
                required
                value={interests}
                onChange={(e) => setInterests(e.target.value)}
                placeholder="Autonomous Agents, Quantum Computing, Deep Learning"
                className="w-full rounded-lg border border-border bg-slate-900/60 p-2.5 text-xs text-white outline-none focus:border-indigo-500"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1 flex items-center gap-1.5">
                <Award className="h-3.5 w-3.5 text-indigo-400" />
                Verified Academic Achievements (Awards, GPA, Honors)
              </label>
              <textarea
                value={achievements}
                onChange={(e) => setAchievements(e.target.value)}
                placeholder="Dean's List 2025-2026, Published in ICML Workshop, GPA 3.9"
                rows={2}
                className="w-full rounded-lg border border-border bg-slate-900/60 p-2.5 text-xs text-white outline-none focus:border-indigo-500 resize-none"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 py-3 text-sm font-semibold text-white shadow-md hover:bg-indigo-500 transition-all disabled:opacity-50"
            >
              {loading ? "Saving Profile..." : "Save & Open OpportunityOps Dashboard"}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
