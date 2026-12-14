import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";

interface HealthStatus {
  status: string;
  database: string;
}

export function LandingPage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["health"],
    queryFn: () => apiRequest<HealthStatus>("/health/"),
    retry: 2,
    retryDelay: 3000,
  });

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-4 text-center">
      <div className="max-w-2xl space-y-6">
        <span className="inline-block rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">
          HabitFlow v1.0
        </span>
        <h1 className="text-4xl md:text-5xl font-bold tracking-tight">
          Turn daily actions into consistent habits and long-term achievements.
        </h1>
        <p className="text-slate-600 dark:text-slate-300 text-lg">
          Habit tracking, timestamp-accurate focus timers, goals, analytics, and journaling in one cross-platform workspace.
        </p>

        <div className="flex flex-wrap items-center justify-center gap-3">
          <Link
            to="/register"
            className="rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700"
          >
            Get Started
          </Link>
          <Link
            to="/login"
            className="rounded-lg border border-slate-300 dark:border-slate-700 px-5 py-2.5 text-sm font-semibold hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            Sign In
          </Link>
        </div>

        <div className="pt-4 text-xs text-slate-500">
          API Status:{" "}
          {isLoading ? (
            <span>Checking...</span>
          ) : isError ? (
            <span className="text-amber-600">Backend offline or waking up — verify API &amp; database connection</span>
          ) : (
            <span className="text-emerald-600 font-medium">
              {data?.data.status} ({data?.data.database})
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
