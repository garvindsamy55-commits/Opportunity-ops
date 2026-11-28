"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import {
  Compass,
  Cpu,
  Layers,
  FileCheck2,
  CheckCircle2,
  ShieldAlert,
  Activity,
  User,
  LogOut,
  Sparkles,
} from "lucide-react";

export function Navbar() {
  const pathname = usePathname();
  const { user, logout } = useAuth();

  const isAuthPage = pathname === "/login" || pathname === "/register";
  if (isAuthPage) return null;

  const navLinks = [
    { href: "/dashboard", label: "Dashboard", icon: Activity },
    { href: "/discovery", label: "Discovery", icon: Compass },
    { href: "/matching", label: "AI Matching", icon: Layers },
    { href: "/workspace", label: "Workspace", icon: FileCheck2 },
    { href: "/approvals", label: "Approvals", icon: CheckCircle2 },
    { href: "/tracker", label: "Tracker", icon: Cpu },
    { href: "/agent", label: "Agent Monitor", icon: ShieldAlert },
  ];

  return (
    <header className="sticky top-0 z-50 w-full border-b border-border/60 bg-[#080c14]/80 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        {/* Brand */}
        <Link href="/" className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-tr from-indigo-600 to-violet-500 shadow-md shadow-indigo-500/20">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <div className="flex flex-col">
            <span className="text-lg font-bold tracking-tight text-white">
              Opportunity<span className="text-indigo-400">Ops</span>
            </span>
            <span className="text-[10px] font-medium tracking-wider text-slate-400 uppercase">
              Autonomous AI Agent
            </span>
          </div>
        </Link>

        {/* Navigation links (only when logged in) */}
        {user ? (
          <nav className="hidden md:flex items-center gap-1">
            {navLinks.map((item) => {
              const Icon = item.icon;
              const isActive = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                    isActive
                      ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/30"
                      : "text-slate-300 hover:bg-slate-800/60 hover:text-white"
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {item.label}
                </Link>
              );
            })}
          </nav>
        ) : null}

        {/* User profile / Auth buttons */}
        <div className="flex items-center gap-3">
          {user ? (
            <div className="flex items-center gap-3">
              <Link
                href="/profile"
                className="flex items-center gap-2 rounded-lg border border-border bg-slate-900/60 px-3 py-1.5 text-xs text-slate-200 hover:border-slate-600"
              >
                <User className="h-3.5 w-3.5 text-indigo-400" />
                <span className="max-w-[120px] truncate">{user.full_name}</span>
              </Link>
              <button
                onClick={logout}
                title="Log Out"
                className="rounded-lg border border-border p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <Link
                href="/login"
                className="rounded-md px-3 py-1.5 text-xs font-medium text-slate-300 hover:text-white"
              >
                Sign In
              </Link>
              <Link
                href="/register"
                className="rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white shadow-sm hover:bg-indigo-500"
              >
                Get Started
              </Link>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
