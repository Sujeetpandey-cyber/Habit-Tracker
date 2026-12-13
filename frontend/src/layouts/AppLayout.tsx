import { ReactNode, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  BarChart3,
  Bell,
  BookOpen,
  Calendar,
  CheckSquare,
  LayoutDashboard,
  Moon,
  Play,
  Settings,
  Shield,
  Sparkles,
  Sun,
  Target,
  Timer,
  Trophy,
  Wifi,
  WifiOff,
} from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../features/auth/AuthContext";
import { useOfflineSync } from "../hooks/useOfflineSync";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/habits", label: "Daily Targets", icon: CheckSquare },
  { to: "/calendar", label: "Calendar", icon: Calendar },
  { to: "/focus", label: "Focus", icon: Timer },
  { to: "/goals", label: "Goals & Events", icon: Target },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/journal", label: "Journal", icon: BookOpen },
  { to: "/challenges", label: "Challenges", icon: Trophy },
  { to: "/ai-coach", label: "AI Coach", icon: Sparkles },
  { to: "/notifications", label: "Alerts", icon: Bell },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function AppLayout({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  const { user } = useAuth();
  const { online, pendingCount, syncNow } = useOfflineSync();
  const [isDark, setIsDark] = useState(() => document.documentElement.classList.contains("dark"));

  const toggleTheme = () => {
    const nextDark = !isDark;
    document.documentElement.classList.toggle("dark", nextDark);
    setIsDark(nextDark);
  };

  const { data: activeTimer } = useQuery({
    queryKey: ["timer-active"],
    queryFn: () =>
      apiRequest<{ status: string; elapsed_seconds: number; planned_duration_seconds: number | null } | null>(
        "/timer/sessions/active/",
      ),
    staleTime: 15_000,
  });

  const active = activeTimer?.data;
  const remainingSec = active
    ? Math.max(0, (active.planned_duration_seconds ?? 1500) - active.elapsed_seconds)
    : 1500;
  const mins = String(Math.floor(remainingSec / 60)).padStart(2, "0");
  const secs = String(remainingSec % 60).padStart(2, "0");

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-textured text-slate-900 dark:text-slate-100">
      <aside className="hidden md:flex md:w-64 md:flex-col md:sticky md:top-0 md:max-h-screen overflow-y-auto border-r border-slate-200/80 dark:border-white/10 bg-white/85 dark:bg-[#100e17]/95 backdrop-blur-xl p-4">
        <div className="flex items-center justify-between mb-6 px-2">
          <Link to="/" className="flex items-center gap-2.5 text-lg font-bold">
            <span className="w-8 h-8 rounded-lg bg-gradient-to-br from-violet-500 to-indigo-600 flex items-center justify-center text-white text-sm shadow-md shadow-violet-500/30">
              HF
            </span>
            <span>HabitFlow</span>
          </Link>
          <button
            type="button"
            onClick={toggleTheme}
            title="Toggle Light / Dark theme"
            className="p-1.5 rounded-lg border border-slate-200 dark:border-white/10 hover:bg-slate-100 dark:hover:bg-white/5"
          >
            {isDark ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-slate-600" />}
          </button>
        </div>

        <nav className="space-y-1 flex-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => {
            const activeRoute = pathname.startsWith(to) || (to === "/habits" && pathname.startsWith("/daily-targets"));
            return (
              <Link
                key={to}
                to={to}
                className={`flex items-center gap-3 px-3 py-2 rounded-xl text-sm font-medium transition-all ${
                  activeRoute
                    ? "bg-gradient-to-r from-violet-600 to-indigo-600 text-white shadow-md shadow-violet-600/25"
                    : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/5"
                }`}
              >
                <Icon className="w-4 h-4" />
                {label}
              </Link>
            );
          })}

          {user?.is_staff && (
            <Link
              to="/admin-panel"
              className={`flex items-center gap-3 px-3 py-2 rounded-xl text-sm font-medium transition-all ${
                pathname.startsWith("/admin-panel")
                  ? "bg-gradient-to-r from-amber-500 to-orange-600 text-white shadow-md"
                  : "text-amber-600 dark:text-amber-400 hover:bg-amber-500/10"
              }`}
            >
              <Shield className="w-4 h-4" />
              Admin Panel
            </Link>
          )}
        </nav>

        <div className="mt-4 rounded-2xl border border-slate-200/80 dark:border-white/10 bg-slate-50/90 dark:bg-[#171422] p-3.5 space-y-2.5">
          <div className="flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400">
            <span>{active ? `Focus (${active.status})` : "Pomodoro Ready"}</span>
            <span className="text-violet-500 font-semibold">25m</span>
          </div>
          <div className="text-2xl font-mono font-bold tracking-wider text-center">
            {mins}:{secs}
          </div>
          <Link
            to="/focus"
            className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg bg-violet-600/15 hover:bg-violet-600/25 text-violet-600 dark:text-violet-300 py-1.5 text-xs font-semibold transition-colors"
          >
            <Play className="w-3.5 h-3.5" /> {active ? "Resume Focus" : "Open Focus"}
          </Link>
        </div>

        <div className="mt-3 pt-3 border-t border-slate-200/60 dark:border-white/10 flex items-center justify-between text-xs text-slate-500 px-2">
          <span className="flex items-center gap-1.5">
            {online ? <Wifi className="w-3.5 h-3.5 text-emerald-500" /> : <WifiOff className="w-3.5 h-3.5 text-amber-500" />}
            {online ? "Synced" : "Offline"}
          </span>
          {pendingCount > 0 && (
            <button onClick={() => void syncNow()} className="text-violet-500 font-semibold hover:underline">
              Sync ({pendingCount})
            </button>
          )}
        </div>
      </aside>

      <main className="flex-1 pb-20 md:pb-8 p-4 md:p-8 overflow-x-hidden">{children}</main>

      <nav className="md:hidden fixed bottom-0 inset-x-0 border-t border-slate-200 dark:border-white/10 bg-white/95 dark:bg-[#100e17]/95 backdrop-blur-lg flex justify-around py-2 z-40">
        {NAV_ITEMS.slice(0, user?.is_staff ? 4 : 5).map(({ to, label, icon: Icon }) => {
          const activeRoute = pathname.startsWith(to);
          return (
            <Link
              key={to}
              to={to}
              className={`flex flex-col items-center gap-1 text-xs ${
                activeRoute ? "text-violet-500 font-semibold" : "text-slate-500"
              }`}
            >
              <Icon className="w-5 h-5" />
              <span>{label}</span>
            </Link>
          );
        })}
        {user?.is_staff && (
          <Link
            to="/admin-panel"
            className={`flex flex-col items-center gap-1 text-xs ${
              pathname.startsWith("/admin-panel") ? "text-amber-500 font-semibold" : "text-amber-500/80"
            }`}
          >
            <Shield className="w-5 h-5" />
            <span>Admin</span>
          </Link>
        )}
      </nav>
    </div>
  );
}
