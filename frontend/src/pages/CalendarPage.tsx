import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { Calendar as CalendarIcon } from "lucide-react";
import { apiRequest } from "../api/client";
import { AppLayout } from "../layouts/AppLayout";

interface CalendarDay {
  date: string;
  color: "green" | "yellow" | "red" | "grey";
  scheduled_count: number;
  completed_count: number;
  has_event?: boolean;
  event_count?: number;
}

const COLOR_CLASSES: Record<CalendarDay["color"], string> = {
  green: "bg-emerald-600/90 text-white",
  yellow: "bg-amber-400 text-slate-900",
  red: "bg-rose-600/90 text-white",
  grey: "bg-slate-200/80 dark:bg-white/[0.06] text-slate-700 dark:text-slate-300",
};

export function CalendarPage() {
  const navigate = useNavigate();
  const now = new Date();
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);

  const { data, isLoading } = useQuery({
    queryKey: ["calendar", year, month],
    queryFn: () =>
      apiRequest<{ year: number; month: number; days: CalendarDay[] }>(
        `/calendar/?year=${year}&month=${month}`,
      ),
  });

  const shiftMonth = (delta: number) => {
    const d = new Date(year, month - 1 + delta, 1);
    setYear(d.getFullYear());
    setMonth(d.getMonth() + 1);
  };

  return (
    <AppLayout>
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Calendar</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              {year}-{String(month).padStart(2, "0")} · Click highlighted event pins to open Goals &amp; Events
            </p>
          </div>
          <div className="flex gap-2">
            <button onClick={() => shiftMonth(-1)} className="surface-card px-3 py-1.5 text-sm">
              Prev
            </button>
            <button onClick={() => shiftMonth(1)} className="surface-card px-3 py-1.5 text-sm">
              Next
            </button>
          </div>
        </div>

        <div className="flex flex-wrap gap-4 text-xs text-slate-500">
          <span className="flex items-center gap-1.5">
            <span className="w-3 h-3 rounded bg-emerald-600" /> Completed
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-3 h-3 rounded bg-amber-400" /> Partial
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-3 h-3 rounded bg-rose-600" /> Missed
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-3 h-3 rounded bg-slate-300 dark:bg-white/10" /> Unscheduled
          </span>
          <span className="flex items-center gap-1.5 text-violet-400 font-medium">
            <CalendarIcon className="w-3.5 h-3.5" /> Event Pin (Click to view/edit)
          </span>
        </div>

        {isLoading ? (
          <p className="text-sm text-slate-500">Loading calendar...</p>
        ) : (
          <div className="grid grid-cols-7 gap-2">
            {(data?.data.days ?? []).map((day) => (
              <div
                key={day.date}
                onClick={() => {
                  if (day.has_event) navigate(`/goals?eventDate=${day.date}`);
                }}
                title={
                  day.has_event
                    ? `${day.date} · Important event pinned (click to open Goals & Events)`
                    : `${day.date}: ${day.completed_count}/${day.scheduled_count}`
                }
                className={`relative rounded-xl p-3 text-center text-sm font-semibold transition-transform ${
                  day.has_event ? "cursor-pointer ring-2 ring-violet-400 hover:scale-105" : ""
                } ${COLOR_CLASSES[day.color]}`}
              >
                {day.has_event && (
                  <span
                    aria-label="Important event"
                    className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-amber-300 shadow"
                  />
                )}
                <div>{Number(day.date.slice(8, 10))}</div>
                <div className="text-[10px] opacity-85">
                  {day.completed_count}/{day.scheduled_count}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
