"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { User, GraduationCap, BookOpen, Building, Globe, Code2, Award, Save, Check } from "lucide-react";

export default function ProfilePage() {
  const { user } = useAuth();
  const [profile, setProfile] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api
      .getProfile()
      .then((p) => {
        setProfile(p);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSaved(false);

    try {
      const updated = await api.updateProfile(profile);
      setProfile(updated);
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } catch {
      alert("Error saving profile.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-[70vh] items-center justify-center text-xs text-slate-400">
        Loading profile parameters...
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-4 py-8">
      <div className="flex items-center justify-between border-b border-border pb-4 mb-8">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <User className="h-5 w-5 text-indigo-400" />
            Student Academic Profile
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Verified academic attributes used by the deterministic matching engine.
          </p>
        </div>
        {saved && (
          <span className="flex items-center gap-1.5 text-xs text-emerald-400 font-semibold bg-emerald-500/10 px-3 py-1 rounded-full border border-emerald-500/30">
            <Check className="h-3.5 w-3.5" /> Changes Saved
          </span>
        )}
      </div>

      <form onSubmit={handleSave} className="space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="rounded-xl border border-border bg-card p-5 space-y-4">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
              Institutional Standing
            </h2>

            <div>
              <label className="block text-xs text-slate-300 mb-1">Education Level</label>
              <select
                value={profile?.education_level || "Undergraduate"}
                onChange={(e) => setProfile({ ...profile, education_level: e.target.value })}
                className="w-full rounded-lg border border-border bg-slate-900/60 p-2 text-xs text-white"
              >
                <option value="Undergraduate">Undergraduate (Bachelor)</option>
                <option value="Master's">Master&apos;s</option>
                <option value="PhD">Doctoral (PhD)</option>
                <option value="Postdoc">Postdoctoral</option>
              </select>
            </div>

            <div>
              <label className="block text-xs text-slate-300 mb-1">Academic Discipline</label>
              <input
                type="text"
                value={profile?.academic_discipline || ""}
                onChange={(e) => setProfile({ ...profile, academic_discipline: e.target.value })}
                className="w-full rounded-lg border border-border bg-slate-900/60 p-2 text-xs text-white"
              />
            </div>

            <div>
              <label className="block text-xs text-slate-300 mb-1">Institution Name</label>
              <input
                type="text"
                value={profile?.institution || ""}
                onChange={(e) => setProfile({ ...profile, institution: e.target.value })}
                className="w-full rounded-lg border border-border bg-slate-900/60 p-2 text-xs text-white"
              />
            </div>

            <div>
              <label className="block text-xs text-slate-300 mb-1">Country</label>
              <input
                type="text"
                value={profile?.country || ""}
                onChange={(e) => setProfile({ ...profile, country: e.target.value })}
                className="w-full rounded-lg border border-border bg-slate-900/60 p-2 text-xs text-white"
              />
            </div>
          </div>

          <div className="rounded-xl border border-border bg-card p-5 space-y-4">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
              Skills & Qualifications
            </h2>

            <div>
              <label className="block text-xs text-slate-300 mb-1">
                Verified Technical Skills (comma-separated)
              </label>
              <input
                type="text"
                value={(profile?.skills || []).join(", ")}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    skills: e.target.value.split(",").map((s) => s.trim()).filter(Boolean),
                  })
                }
                className="w-full rounded-lg border border-border bg-slate-900/60 p-2 text-xs text-white"
              />
            </div>

            <div>
              <label className="block text-xs text-slate-300 mb-1">
                Research Interests (comma-separated)
              </label>
              <input
                type="text"
                value={(profile?.interests || []).join(", ")}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    interests: e.target.value.split(",").map((s) => s.trim()).filter(Boolean),
                  })
                }
                className="w-full rounded-lg border border-border bg-slate-900/60 p-2 text-xs text-white"
              />
            </div>

            <div>
              <label className="block text-xs text-slate-300 mb-1">
                Academic Achievements & Honors
              </label>
              <textarea
                value={(profile?.academic_achievements || []).join(", ")}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    academic_achievements: e.target.value.split(",").map((s) => s.trim()).filter(Boolean),
                  })
                }
                rows={3}
                className="w-full rounded-lg border border-border bg-slate-900/60 p-2 text-xs text-white resize-none"
              />
            </div>
          </div>
        </div>

        <div className="flex justify-end pt-4">
          <button
            type="submit"
            disabled={saving}
            className="flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-xs font-semibold text-white shadow-md hover:bg-indigo-500 disabled:opacity-50"
          >
            <Save className="h-4 w-4" />
            {saving ? "Saving Changes..." : "Save Profile Settings"}
          </button>
        </div>
      </form>
    </div>
  );
}
