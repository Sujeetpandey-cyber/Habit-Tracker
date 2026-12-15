import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Clock, Flame, Plus, ShieldCheck, Trophy } from "lucide-react";
import { apiRequest } from "../api/client";
import { AppLayout } from "../layouts/AppLayout";
import { HabitFormModal } from "../features/habits/HabitFormModal";
import { habitsApi } from "../features/habits/api";

interface HeatmapDay {
  date: string;
  weekday: number;
  tasks: number;
  focus_seconds: number;
  level: 0 | 1 | 2 | 3 | 4;
}

interface WeekDay {
  date: string;
  label: string;
  day_number: number;
  is_today: boolean;
  is_future: boolean;
}

interface HabitRow {
  id: string;
  name: string;
  color: string;
  icon: string;
  tracking_type: string;
  current_streak: number;
  relief_days_remaining: number;
  week_completed: number;
  week_scheduled: number;
  cells: Array<{
    date: string;
    scheduled: boolean;
    completed: boolean;
    is_future: boolean;
  }>;
}

interface DashboardData {
  welcome_name: string;
  date: string;
  range: string;
  year: number;
  consistency_rate: number;
  total_tasks: number;
  current_best_streak: number;
  relief_days_remaining: number;
  active_goals_count: number;
  focus_time_seconds: number;
  focus_tier: {
    tier: "under_5h" | "5_to_10h" | "over_10h";
    hours: number;
    label: string;
  };
  upcoming_events: Array<{
    id: string;
    title: string;
    event_date: string;
    event_type: string;
    days_remaining: number;
  }>;
  heatmap_days: HeatmapDay[];
  week_days: WeekDay[];
  habit_rows: HabitRow[];
  recent_activities: Array<{
    id: string;
    habit_name: string;
    log_date: string;
    status: string;
  }>;
}

const HEATMAP_COLORS: Record<number, string> = {
  0: "bg-slate-200/80 dark:bg-white/[0.06]",
  1: "bg-violet-300 dark:bg-violet-900/80",
  2: "bg-violet-400 dark:bg-violet-700",
  3: "bg-violet-500 dark:bg-violet-500",
  4: "bg-fuchsia-500 dark:bg-violet-300 shadow-[0_0_8px_rgba(167,139,250,0.65)]",
};

const FOCUS_TIER_STYLES: Record<DashboardData["focus_tier"]["tier"], string> = {
  under_5h: "border-sky-400/50 bg-sky-500/15 text-sky-600 dark:text-sky-300",
  "5_to_10h": "border-amber-400/50 bg-amber-500/15 text-amber-600 dark:text-amber-300",
  over_10h: "border-emerald-400/50 bg-emerald-500/15 text-emerald-600 dark:text-emerald-300",
};

export function DashboardPage() {
  const queryClient = useQueryClient();
  const [range, setRange] = useState("week");
  const [modalOpen, setModalOpen] = useState(false);
  const [pendingCell, setPendingCell] = useState<string | null>(null);

  const { data: res, isLoading } = useQuery({
    queryKey: ["dashboard", range],
    queryFn: () => apiRequest<DashboardData>(`/dashboard/?range=${range}`),
  });

  const { data: categoriesRes } = useQuery({
    queryKey: ["habit-categories"],
    queryFn: () => habitsApi.listCategories(),
  });

  const toggleDayMutation = useMutation({
    mutationFn: async ({ habitId, date, completed }: { habitId: string; date: string; completed: boolean }) => {
      const key = `${habitId}:${date}`;
      setPendingCell(key);
      try {
        return await habitsApi.recordLog(habitId, {
          log_date: date,
          status: completed ? "missed" : "completed",
        });
      } finally {
        setPendingCell(null);
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["habits"] });
      queryClient.invalidateQueries({ queryKey: ["calendar"] });
    },
  });

  const createHabitMutation = useMutation({
    mutationFn: habitsApi.createHabit,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["habits"] });
    },
  });

  const dash = res?.data;

  const heatmapWeeks = useMemo(() => {
    const days = dash?.heatmap_days ?? [];
    if (days.length === 0) return [];
    const firstWeekday = days[0].weekday; // 0=Mon..6=Sun
    const padded: Array<HeatmapDay | null> = [...Array(firstWeekday).fill(null), ...days];
    const weeks: Array<Array<HeatmapDay | null>> = [];
    for (let i = 0; i < padded.length; i += 7) {
      weeks.push(padded.slice(i, i + 7));
    }
    return weeks;
  }, [dash?.heatmap_days]);

  const monthLabel = useMemo(() => {
    if (!dash?.date) return "";
    return new Date(`${dash.date}T00:00:00`).toLocaleString("en-US", {
      month: "long",
      year: "numeric",
    });
  }, [dash?.date]);

  return (
    <AppLayout>
      <div className="max-w-7xl mx-auto space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Welcome back, {dash?.welcome_name ?? "Tracker"} · Streak includes 2-day inactivity relief
            </p>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            {(["today", "week", "month", "year"] as const).map((r) => (
              <button
                key={r}
                onClick={() => setRange(r)}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold capitalize transition-all ${
                  range === r
                    ? "bg-violet-600 text-white shadow-sm shadow-violet-600/30"
                    : "surface-card text-slate-600 dark:text-slate-300 hover:border-violet-400/40"
                }`}
              >
                {r}
              </button>
            ))}
          </div>
        </div>

        {isLoading || !dash ? (
          <p className="text-sm text-slate-500">Loading your productivity matrix...</p>
        ) : (
          <>
            {/* Top Activity Heatmap + Consistency + Total Tasks + Focus Color Box */}
            <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
              <div className="xl:col-span-8 surface-card p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-sm font-semibold">Activity ({dash.year})</h2>
                  <div className="flex items-center gap-1.5 text-[11px] text-slate-500">
                    <span>0</span>
                    {[0, 1, 2, 3, 4].map((lvl) => (
                      <span key={lvl} className={`w-3 h-3 rounded-sm ${HEATMAP_COLORS[lvl]}`} />
                    ))}
                    <span>6+</span>
                  </div>
                </div>

                <div className="flex gap-2 overflow-x-auto pb-1">
                  <div className="flex flex-col justify-between text-[10px] text-slate-400 py-0.5 pr-1 shrink-0">
                    <span>Mon</span>
                    <span>Wed</span>
                    <span>Fri</span>
                    <span>Sun</span>
                  </div>
                  <div className="flex gap-1">
                    {heatmapWeeks.map((week, wIdx) => (
                      <div key={wIdx} className="flex flex-col gap-1">
                        {Array.from({ length: 7 }).map((_, dIdx) => {
                          const cell = week[dIdx];
                          if (!cell) return <span key={dIdx} className="w-3 h-3" />;
                          return (
                            <span
                              key={cell.date}
                              title={`${cell.date}: ${cell.tasks} tasks, ${Math.round(cell.focus_seconds / 60)}m focus`}
                              className={`w-3 h-3 rounded-[3px] transition-transform hover:scale-125 ${HEATMAP_COLORS[cell.level]}`}
                            />
                          );
                        })}
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="xl:col-span-4 grid grid-cols-2 gap-3">
                <div className="surface-card p-4 flex flex-col justify-center items-center text-center">
                  <span className="text-3xl font-bold text-amber-500">{dash.consistency_rate}%</span>
                  <span className="mt-1 text-[11px] uppercase tracking-wider text-slate-400">
                    Consistency Rate
                  </span>
                </div>

                <div className="surface-card p-4 flex flex-col justify-center items-center text-center">
                  <span className="text-3xl font-bold text-amber-500">{dash.total_tasks}</span>
                  <span className="mt-1 text-[11px] uppercase tracking-wider text-slate-400">
                    Total Tasks
                  </span>
                </div>

                <div className={`col-span-2 rounded-2xl border p-4 space-y-2 ${FOCUS_TIER_STYLES[dash.focus_tier.tier]}`}>
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold flex items-center gap-1.5">
                      <Clock className="w-4 h-4" /> Focus Hours ({range})
                    </span>
                    <span className="text-lg font-bold">{dash.focus_tier.hours} hrs</span>
                  </div>
                  <p className="text-xs font-medium">{dash.focus_tier.label}</p>
                  <div className="flex flex-wrap gap-2 pt-1 text-[10px]">
                    <span className="px-2 py-0.5 rounded border border-sky-400/50 bg-sky-500/20 text-sky-300">
                      &lt; 5h
                    </span>
                    <span className="px-2 py-0.5 rounded border border-amber-400/50 bg-amber-500/20 text-amber-300">
                      5–10h
                    </span>
                    <span className="px-2 py-0.5 rounded border border-emerald-400/50 bg-emerald-500/20 text-emerald-300">
                      &gt; 10h
                    </span>
                  </div>
                </div>
              </div>
            </div>

            {/* Weekly Mon-Sun Habit Matrix */}
            <div className="surface-card p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-lg font-bold">{monthLabel}</h2>
                <button
                  onClick={() => setModalOpen(true)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-violet-600/25 hover:opacity-95"
                >
                  <Plus className="w-4 h-4" /> New Daily Target
                </button>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full min-w-[640px] border-collapse">
                  <thead>
                    <tr className="text-xs text-slate-400 border-b border-slate-200/70 dark:border-white/10">
                      <th className="text-left py-2.5 font-medium w-64">Daily Target</th>
                      {dash.week_days.map((wd) => (
                        <th key={wd.date} className="py-2 text-center font-medium">
                          <div className={wd.is_today ? "text-violet-500 font-bold" : ""}>{wd.label}</div>
                          <div className={`text-sm font-bold ${wd.is_today ? "text-violet-500" : "text-slate-700 dark:text-slate-200"}`}>
                            {wd.day_number}
                          </div>
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-white/5">
                    {dash.habit_rows.length === 0 ? (
                      <tr>
                        <td colSpan={8} className="py-8 text-center text-sm text-slate-500">
                          No active habits yet. Click &ldquo;+ New Habit&rdquo; to start tracking.
                        </td>
                      </tr>
                    ) : (
                      dash.habit_rows.map((row) => (
                        <tr key={row.id} className="hover:bg-slate-50/70 dark:hover:bg-white/[0.02]">
                          <td className="py-3 pr-4">
                            <div className="font-semibold text-sm">{row.name}</div>
                            <div className="text-[11px] text-slate-500 flex items-center gap-2 mt-0.5">
                              <span>
                                {row.week_completed}/{row.week_scheduled} wk
                              </span>
                              <span className="inline-flex items-center gap-0.5 text-amber-500 font-medium">
                                <Flame className="w-3 h-3" /> {row.current_streak}d
                              </span>
                              <span className="inline-flex items-center gap-0.5 text-emerald-500">
                                <ShieldCheck className="w-3 h-3" /> {row.relief_days_remaining}d relief
                              </span>
                            </div>
                          </td>
                          {row.cells.map((cell) => {
                            const cellKey = `${row.id}:${cell.date}`;
                            const isCellPending = pendingCell === cellKey;
                            return (
                            <td key={cell.date} className="py-3 text-center">
                              <button
                                type="button"
                                disabled={cell.is_future || isCellPending}
                                onClick={() =>
                                  toggleDayMutation.mutate({
                                    habitId: row.id,
                                    date: cell.date,
                                    completed: cell.completed,
                                  })
                                }
                                title={cell.date}
                                className={`w-7 h-7 rounded-lg inline-flex items-center justify-center border transition-all ${
                                  isCellPending ? "animate-pulse opacity-60 " : ""
                                }${
                                  cell.completed
                                    ? "bg-violet-600 border-violet-500 text-white shadow-sm shadow-violet-600/40"
                                    : cell.is_future
                                      ? "border-slate-200/50 dark:border-white/5 opacity-30 cursor-not-allowed"
                                      : "border-slate-300 dark:border-white/15 hover:border-violet-400"
                                }`}
                              >
                                {cell.completed && <Check className="w-4 h-4 stroke-[2.5]" />}
                              </button>
                            </td>
                          );
                          })}
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Bottom Row: Streak Relief Summary & Recent Activity */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="surface-card p-5 space-y-3">
                <h2 className="font-semibold flex items-center gap-2">
                  <Trophy className="w-4 h-4 text-amber-500" /> Streak &amp; Relief Tracker
                </h2>
                <div className="grid grid-cols-3 gap-3 text-center">
                  <div className="rounded-xl bg-slate-100/70 dark:bg-white/5 p-3">
                    <p className="text-xl font-bold text-amber-500">{dash.current_best_streak}d</p>
                    <p className="text-[11px] text-slate-500">Best Streak</p>
                  </div>
                  <div className="rounded-xl bg-slate-100/70 dark:bg-white/5 p-3">
                    <p className="text-xl font-bold text-emerald-500">{dash.relief_days_remaining}/2</p>
                    <p className="text-[11px] text-slate-500">Relief Left</p>
                  </div>
                  <div className="rounded-xl bg-slate-100/70 dark:bg-white/5 p-3">
                    <p className="text-xl font-bold text-violet-500">{dash.active_goals_count}</p>
                    <p className="text-[11px] text-slate-500">Active Goals</p>
                  </div>
                </div>
              </div>

              <div className="surface-card p-5 space-y-3">
                <h2 className="font-semibold">Important Dates (Outside Streak)</h2>
                {(dash.upcoming_events ?? []).length === 0 ? (
                  <p className="text-sm text-slate-500">No upcoming events pinned. Add exams/dates in Goals &amp; Events.</p>
                ) : (
                  <ul className="divide-y divide-slate-100 dark:divide-white/5 text-sm">
                    {dash.upcoming_events.map((ev) => (
                      <li key={ev.id} className="py-2 flex justify-between">
                        <span>
                          {ev.title}{" "}
                          <span className="text-[11px] uppercase text-violet-400">({ev.event_type})</span>
                        </span>
                        <span className="text-xs text-amber-500 font-semibold">
                          {ev.days_remaining === 0 ? "Today" : `In ${ev.days_remaining}d`}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </>
        )}
      </div>

      {modalOpen && (
        <HabitFormModal
          categories={categoriesRes?.data.results ?? []}
          onClose={() => setModalOpen(false)}
          onSubmit={async (payload) => {
            await createHabitMutation.mutateAsync(payload);
          }}
        />
      )}
    </AppLayout>
  );
}
