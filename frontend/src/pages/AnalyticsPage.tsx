import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Download } from "lucide-react";
import { apiRequest } from "../api/client";
import { AppLayout } from "../layouts/AppLayout";

interface PeriodAnalytics {
  start_date: string;
  end_date: string;
  scheduled_habits: number;
  completed_habits: number;
  missed_habits: number;
  completion_percentage: number;
  best_performing_day: string | null;
  total_focus_seconds: number;
  daily_breakdown: Array<{
    date: string;
    scheduled: number;
    completed: number;
    completion_percentage: number;
  }>;
}

async function downloadAnalyticsFile(fileFormat: "csv" | "pdf") {
  const token = sessionStorage.getItem("habitflow_access_token");
  const baseUrl = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";
  const resp = await fetch(`${baseUrl}/analytics/export/?file_format=${fileFormat}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    credentials: "include",
  });
  if (!resp.ok) return;
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `habitflow-report.${fileFormat}`;
  a.click();
  URL.revokeObjectURL(url);
}

export function AnalyticsPage() {
  const [period, setPeriod] = useState<"weekly" | "monthly">("weekly");

  const { data, isLoading } = useQuery({
    queryKey: ["analytics", period],
    queryFn: () => apiRequest<PeriodAnalytics>(`/analytics/${period}/`),
  });

  const { data: catRes } = useQuery({
    queryKey: ["analytics-categories"],
    queryFn: () =>
      apiRequest<
        Array<{ category: string; habits_count: number; completed: number; scheduled: number; completion_percentage: number }>
      >("/analytics/categories/"),
  });

  const stats = data?.data;
  const focusHours = ((stats?.total_focus_seconds ?? 0) / 3600).toFixed(1);

  return (
    <AppLayout>
      <div className="max-w-5xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold">Analytics &amp; Reports</h1>
            <p className="text-sm text-slate-500">Review completion consistency and focus hours.</p>
          </div>
          <div className="flex gap-2">
            {(["weekly", "monthly"] as const).map((p) => (
              <button
                key={p}
                onClick={() => setPeriod(p)}
                className={`px-3 py-1.5 rounded-lg text-sm font-medium capitalize ${
                  period === p
                    ? "bg-brand-600 text-white"
                    : "border border-slate-300 dark:border-slate-700"
                }`}
              >
                {p}
              </button>
            ))}
            <button
              type="button"
              onClick={() => void downloadAnalyticsFile("csv")}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-sm font-medium"
            >
              <Download className="w-4 h-4" /> CSV
            </button>
            <button
              type="button"
              onClick={() => void downloadAnalyticsFile("pdf")}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-sm font-medium"
            >
              <Download className="w-4 h-4" /> PDF
            </button>
          </div>
        </div>

        {isLoading || !stats ? (
          <p className="text-sm text-slate-500">Loading analytics...</p>
        ) : (
          <>
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
                <p className="text-xs text-slate-500">Completion Rate</p>
                <p className="text-2xl font-bold">{stats.completion_percentage}%</p>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
                <p className="text-xs text-slate-500">Completed / Scheduled</p>
                <p className="text-2xl font-bold">
                  {stats.completed_habits}/{stats.scheduled_habits}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
                <p className="text-xs text-slate-500">Focus Hours</p>
                <p className="text-2xl font-bold">{focusHours} hrs</p>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
                <p className="text-xs text-slate-500">Best Day</p>
                <p className="text-lg font-bold">{stats.best_performing_day ?? "—"}</p>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6">
              <h2 className="font-semibold mb-4">Daily Completion Percentage</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={stats.daily_breakdown}>
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="completion_percentage" fill="#6366f1" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-3">
              <h2 className="font-semibold">Category Performance</h2>
              {(catRes?.data ?? []).length === 0 ? (
                <p className="text-sm text-slate-500">No category data yet.</p>
              ) : (
                <div className="space-y-2">
                  {(catRes?.data ?? []).map((cat) => (
                    <div key={cat.category} className="space-y-1 text-sm">
                      <div className="flex justify-between">
                        <span className="font-medium">{cat.category}</span>
                        <span className="text-xs text-slate-500">
                          {cat.completed}/{cat.scheduled} ({cat.completion_percentage}%)
                        </span>
                      </div>
                      <div className="h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                        <div className="h-full bg-brand-600" style={{ width: `${cat.completion_percentage}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </AppLayout>
  );
}
