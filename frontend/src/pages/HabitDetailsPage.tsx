import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate, useParams } from "react-router-dom";
import { Pencil, Trash2 } from "lucide-react";
import { AppLayout } from "../layouts/AppLayout";
import { CreateHabitPayload, habitsApi } from "../features/habits/api";
import { HabitFormModal } from "../features/habits/HabitFormModal";

export function HabitDetailsPage() {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const today = new Date().toISOString().slice(0, 10);
  const [editOpen, setEditOpen] = useState(false);
  const [logDate, setLogDate] = useState(today);
  const [logStatus, setLogStatus] = useState<"completed" | "missed">("completed");
  const [logValue, setLogValue] = useState("1");

  const { data: habitRes, isLoading } = useQuery({
    queryKey: ["habit", id],
    queryFn: () => habitsApi.getHabit(id),
    enabled: Boolean(id),
  });

  const { data: logsRes } = useQuery({
    queryKey: ["habit-logs", id],
    queryFn: () => habitsApi.listLogs(id),
    enabled: Boolean(id),
  });

  const { data: categoriesRes } = useQuery({
    queryKey: ["habit-categories"],
    queryFn: () => habitsApi.listCategories(),
  });

  const updateMutation = useMutation({
    mutationFn: (payload: Partial<CreateHabitPayload>) => habitsApi.updateHabit(id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["habit", id] });
      queryClient.invalidateQueries({ queryKey: ["habits"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });

  const saveLogMutation = useMutation({
    mutationFn: () =>
      habitsApi.recordLog(id, {
        log_date: logDate,
        status: habitRes?.data.tracking_type === "boolean" ? logStatus : undefined,
        actual_value: habitRes?.data.tracking_type === "boolean" ? undefined : Number(logValue),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["habit", id] });
      queryClient.invalidateQueries({ queryKey: ["habit-logs", id] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["calendar"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => habitsApi.deleteHabit(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["habits"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      navigate("/habits");
    },
  });

  if (isLoading || !habitRes) {
    return (
      <AppLayout>
        <p className="text-sm text-slate-500">Loading daily target details...</p>
      </AppLayout>
    );
  }

  const habit = habitRes.data;
  const logs = logsRes?.data.results ?? [];

  return (
    <AppLayout>
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold">{habit.name}</h1>
            <p className="text-sm text-slate-500 capitalize">
              {habit.priority} priority · Start: {habit.start_date}
              {habit.end_date ? ` · End: ${habit.end_date}` : ""}
              {habit.tracking_type !== "boolean" && habit.target_value
                ? ` · Goal: ${Number(habit.target_value)} ${habit.unit}`
                : " · Checkmark"}
            </p>
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => setEditOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 dark:border-white/15 px-3 py-1.5 text-sm"
            >
              <Pencil className="w-4 h-4" /> Edit
            </button>
            <button
              onClick={() => deleteMutation.mutate()}
              className="inline-flex items-center gap-1.5 rounded-xl border border-rose-400/50 text-rose-500 px-3 py-1.5 text-sm"
            >
              <Trash2 className="w-4 h-4" /> Delete
            </button>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-4">
          <div className="surface-card p-4">
            <p className="text-xs text-slate-500">Current Streak</p>
            <p className="text-2xl font-bold text-amber-500">{habit.streaks.current_streak}d</p>
          </div>
          <div className="surface-card p-4">
            <p className="text-xs text-slate-500">Longest Streak</p>
            <p className="text-2xl font-bold">{habit.streaks.longest_streak}d</p>
          </div>
          <div className="surface-card p-4">
            <p className="text-xs text-slate-500">Completion Rate</p>
            <p className="text-2xl font-bold text-emerald-500">{habit.streaks.completion_rate}%</p>
          </div>
        </div>

        <div className="surface-card p-5 space-y-3">
          <h2 className="font-semibold">Edit / Record Entry by Date</h2>
          <div className="flex flex-wrap gap-2 items-center">
            <input
              type="date"
              max={today}
              min={habit.start_date}
              value={logDate}
              onChange={(e) => setLogDate(e.target.value)}
              className="rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-1.5 text-sm"
            />
            {habit.tracking_type === "boolean" ? (
              <select
                value={logStatus}
                onChange={(e) => setLogStatus(e.target.value as "completed" | "missed")}
                className="rounded-xl border border-slate-300 dark:border-white/15 bg-white dark:bg-[#191627] px-3 py-1.5 text-sm"
              >
                <option value="completed">Completed</option>
                <option value="missed">Missed</option>
              </select>
            ) : (
              <input
                type="number"
                min={0}
                step="any"
                value={logValue}
                onChange={(e) => setLogValue(e.target.value)}
                className="w-28 rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-1.5 text-sm"
              />
            )}
            <button
              type="button"
              onClick={() => saveLogMutation.mutate()}
              className="rounded-xl bg-violet-600 px-4 py-1.5 text-xs font-semibold text-white"
            >
              Save Date Record
            </button>
          </div>
        </div>

        <div className="surface-card p-5">
          <h2 className="font-semibold mb-3">Recent Logs (Click a date to edit)</h2>
          {logs.length === 0 ? (
            <p className="text-sm text-slate-500">No completion records yet.</p>
          ) : (
            <ul className="divide-y divide-slate-100 dark:divide-white/5 text-sm">
              {logs.map((log) => (
                <li
                  key={log.id}
                  onClick={() => {
                    setLogDate(log.log_date);
                    if (log.status === "completed" || log.status === "missed") setLogStatus(log.status);
                    if (log.actual_value) setLogValue(log.actual_value);
                  }}
                  className="py-2 flex justify-between cursor-pointer hover:bg-white/5 px-1 rounded"
                >
                  <span>{log.log_date}</span>
                  <span className="capitalize font-medium">
                    {log.status}
                    {habit.tracking_type !== "boolean" && log.actual_value
                      ? ` (${Number(log.actual_value)} ${habit.unit})`
                      : ""}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {editOpen && (
        <HabitFormModal
          categories={categoriesRes?.data.results ?? []}
          initialHabit={habit}
          onClose={() => setEditOpen(false)}
          onSubmit={async (payload) => {
            await updateMutation.mutateAsync(payload);
          }}
        />
      )}
    </AppLayout>
  );
}
