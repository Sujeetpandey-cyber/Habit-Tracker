import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Flame, Pencil, Plus, ShieldCheck, Trash2 } from "lucide-react";
import { AppLayout } from "../layouts/AppLayout";
import { CreateHabitPayload, habitsApi } from "../features/habits/api";
import { HabitFormModal } from "../features/habits/HabitFormModal";
import { Habit, HabitPriority } from "../features/habits/types";
import { useOfflineSync } from "../hooks/useOfflineSync";
import { enqueueOfflineMutation } from "../utils/offlineQueue";

const PRIORITY_THEMES: Record<
  HabitPriority,
  { card: string; badge: string; label: string; button: string }
> = {
  high: {
    card: "rounded-2xl border border-rose-500/40 bg-gradient-to-br from-rose-500/15 via-white/90 to-amber-500/10 dark:from-rose-950/50 dark:via-[#19121c]/95 dark:to-amber-950/30 shadow-sm",
    badge: "bg-rose-500/20 text-rose-600 dark:text-rose-300 border border-rose-500/40",
    label: "High Priority",
    button: "bg-rose-600 hover:bg-rose-700",
  },
  medium: {
    card: "rounded-2xl border border-violet-500/40 bg-gradient-to-br from-violet-500/15 via-white/90 to-indigo-500/10 dark:from-violet-950/50 dark:via-[#151221]/95 dark:to-indigo-950/30 shadow-sm",
    badge: "bg-violet-500/20 text-violet-600 dark:text-violet-300 border border-violet-500/40",
    label: "Medium Priority",
    button: "bg-violet-600 hover:bg-violet-700",
  },
  low: {
    card: "rounded-2xl border border-teal-500/40 bg-gradient-to-br from-teal-500/15 via-white/90 to-emerald-500/10 dark:from-teal-950/45 dark:via-[#11191e]/95 dark:to-emerald-950/30 shadow-sm",
    badge: "bg-teal-500/20 text-teal-600 dark:text-teal-300 border border-teal-500/40",
    label: "Low Priority",
    button: "bg-teal-600 hover:bg-teal-700",
  },
};

export function HabitsPage() {
  const queryClient = useQueryClient();
  const { online, refreshQueueCount } = useOfflineSync();
  const [priorityFilter, setPriorityFilter] = useState<"all" | HabitPriority>("all");
  const [modalOpen, setModalOpen] = useState(false);
  const [editingHabit, setEditingHabit] = useState<Habit | null>(null);
  const [numericInputs, setNumericInputs] = useState<Record<string, string>>({});
  const [pendingHabitId, setPendingHabitId] = useState<string | null>(null);

  const { data: habitsRes, isLoading } = useQuery({
    queryKey: ["habits", "active"],
    queryFn: () => habitsApi.listHabits("active"),
  });

  const { data: todayRes } = useQuery({
    queryKey: ["habits", "today"],
    queryFn: () => habitsApi.getToday(),
  });

  const { data: categoriesRes } = useQuery({
    queryKey: ["habit-categories"],
    queryFn: () => habitsApi.listCategories(),
  });

  const invalidateAll = () => {
    queryClient.invalidateQueries({ queryKey: ["habits"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    queryClient.invalidateQueries({ queryKey: ["calendar"] });
  };

  const createMutation = useMutation({
    mutationFn: habitsApi.createHabit,
    onSuccess: invalidateAll,
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: Partial<CreateHabitPayload> }) =>
      habitsApi.updateHabit(id, payload),
    onSuccess: invalidateAll,
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: string) => {
      setPendingHabitId(id);
      try {
        return await habitsApi.deleteHabit(id);
      } finally {
        setPendingHabitId(null);
      }
    },
    onSuccess: invalidateAll,
  });

  const logMutation = useMutation({
    mutationFn: async (vars: {
      id: string;
      status?: "completed" | "missed";
      actual_value?: number;
      increment?: boolean;
    }) => {
      setPendingHabitId(vars.id);
      try {
        if (!online) {
          enqueueOfflineMutation(vars.id, {
            log_date: new Date().toISOString().slice(0, 10),
            status: vars.status,
            actual_value: vars.actual_value,
            increment: vars.increment,
          });
          refreshQueueCount();
          return null;
        }
        return await habitsApi.recordLog(vars.id, {
          status: vars.status,
          actual_value: vars.actual_value,
          increment: vars.increment,
        });
      } finally {
        setPendingHabitId(null);
      }
    },
    onSuccess: invalidateAll,
  });

  const todayMap = new Map(
    (todayRes?.data.habits ?? []).map((item) => [item.habit.id, item.today_log]),
  );

  const allHabits = habitsRes?.data.results ?? [];
  const habits =
    priorityFilter === "all" ? allHabits : allHabits.filter((h) => h.priority === priorityFilter);
  const categories = categoriesRes?.data.results ?? [];

  return (
    <AppLayout>
      <div className="max-w-6xl mx-auto space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Daily Targets</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Manage your daily targets with simple tracking and priority-themed cards.
            </p>
          </div>
          <button
            onClick={() => {
              setEditingHabit(null);
              setModalOpen(true);
            }}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-md shadow-violet-600/25 hover:opacity-95"
          >
            <Plus className="w-4 h-4" />
            New Daily Target
          </button>
        </div>

        <div className="flex flex-wrap gap-2">
          {(
            [
              ["all", "All Priorities"],
              ["high", "High (Crimson)"],
              ["medium", "Medium (Violet)"],
              ["low", "Low (Teal)"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setPriorityFilter(key)}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold ${
                priorityFilter === key
                  ? "bg-violet-600 text-white"
                  : "surface-card text-slate-600 dark:text-slate-300"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {isLoading ? (
          <p className="text-sm text-slate-500">Loading daily targets...</p>
        ) : habits.length === 0 ? (
          <div className="surface-card p-8 text-center text-sm text-slate-500">
            No daily targets yet. Click &ldquo;+ New Daily Target&rdquo; to create one.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {habits.map((habit) => {
              const theme = PRIORITY_THEMES[habit.priority] ?? PRIORITY_THEMES.medium;
              const todayLog = todayMap.get(habit.id);
              const isCompletedToday = todayLog?.status === "completed";
              const isRowBusy = pendingHabitId === habit.id;
              return (
                <div key={habit.id} className={`${theme.card} p-5 flex flex-col justify-between gap-4`}>
                  <div className="flex items-start justify-between gap-3">
                    <div className="space-y-1.5">
                      <Link to={`/habits/${habit.id}`} className="font-semibold text-base hover:underline">
                        {habit.name}
                      </Link>
                      <div className="flex flex-wrap gap-2 text-xs">
                        <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${theme.badge}`}>
                          {theme.label}
                        </span>
                        {habit.category_detail && (
                          <span
                            className="rounded-full px-2.5 py-0.5 text-white text-[11px] font-medium"
                            style={{ backgroundColor: habit.category_detail.color || "#6366f1" }}
                          >
                            {habit.category_detail.name}
                          </span>
                        )}
                        {habit.tracking_type !== "boolean" && habit.target_value && (
                          <span className="text-slate-600 dark:text-slate-300 font-medium">
                            Goal: {Number(habit.target_value)} {habit.unit}
                          </span>
                        )}
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        title="Edit daily target"
                        onClick={() => {
                          setEditingHabit(habit);
                          setModalOpen(true);
                        }}
                        className="p-1.5 rounded-lg border border-slate-300/60 dark:border-white/15 hover:bg-white/10"
                      >
                        <Pencil className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        title="Delete daily target"
                        onClick={() => deleteMutation.mutate(habit.id)}
                        className="p-1.5 rounded-lg border border-rose-400/40 text-rose-500 hover:bg-rose-500/15"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/60 dark:border-white/10 pt-3">
                    <div className="flex items-center gap-3 text-xs">
                      <span className="flex items-center gap-1 font-semibold text-amber-500">
                        <Flame className="w-3.5 h-3.5" /> {habit.streaks.current_streak}d streak
                      </span>
                      <span className="inline-flex items-center gap-0.5 text-emerald-500">
                        <ShieldCheck className="w-3.5 h-3.5" /> 2d relief
                      </span>
                    </div>

                    {habit.tracking_type === "boolean" ? (
                      <button
                        type="button"
                        disabled={isRowBusy}
                        onClick={() =>
                          logMutation.mutate({
                            id: habit.id,
                            status: isCompletedToday ? "missed" : "completed",
                          })
                        }
                        className={`rounded-lg px-3 py-1.5 text-xs font-semibold text-white transition-opacity disabled:opacity-60 ${
                          isCompletedToday ? "bg-emerald-600 hover:bg-emerald-700" : theme.button
                        }`}
                      >
                        {isRowBusy
                          ? "Saving..."
                          : !online
                            ? "Queue Offline"
                            : isCompletedToday
                              ? "Done Today ✓"
                              : "Mark Done"}
                      </button>
                    ) : (
                      <div className="flex items-center gap-1.5">
                        <input
                          type="number"
                          min={0}
                          step="any"
                          placeholder={habit.unit || "amount"}
                          value={numericInputs[habit.id] ?? ""}
                          onChange={(e) =>
                            setNumericInputs((prev) => ({ ...prev, [habit.id]: e.target.value }))
                          }
                          className="w-24 rounded-lg border border-slate-300 dark:border-white/15 bg-transparent px-2 py-1 text-xs"
                        />
                        <button
                          type="button"
                          disabled={isRowBusy}
                          onClick={() => {
                            const val = Number(numericInputs[habit.id] || 1);
                            logMutation.mutate({ id: habit.id, actual_value: val, increment: true });
                          }}
                          className={`rounded-lg px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-60 ${theme.button}`}
                        >
                          {isRowBusy ? "Saving..." : `+ Log ${habit.unit}`}
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {modalOpen && (
        <HabitFormModal
          categories={categories}
          initialHabit={editingHabit}
          onClose={() => {
            setModalOpen(false);
            setEditingHabit(null);
          }}
          onSubmit={async (payload) => {
            if (editingHabit) {
              await updateMutation.mutateAsync({ id: editingHabit.id, payload });
            } else {
              await createMutation.mutateAsync(payload);
            }
          }}
        />
      )}
    </AppLayout>
  );
}
