import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";
import {
  CalendarDays,
  CheckSquare,
  Flame,
  GraduationCap,
  ListTodo,
  Pencil,
  Plus,
  Square,
  Trash2,
} from "lucide-react";
import { apiRequest } from "../api/client";
import { AppLayout } from "../layouts/AppLayout";
import { habitsApi } from "../features/habits/api";
import { PaginatedData } from "../types/api";

type MeasurementMethod = "milestones" | "numeric_target" | "linked_habits" | "manual";
type GoalType = "standard" | "competitive_exam";

interface GoalMilestone {
  id: string;
  title: string;
  target_date: string | null;
  status: "pending" | "completed";
}

interface GoalTrackingInfo {
  is_competitive_exam: boolean;
  streak_connected: boolean;
  current_streak: number;
  longest_streak: number;
  focus_hours: number;
  total_days?: number;
  elapsed_days?: number;
  days_remaining?: number | null;
  timeline_percentage?: number;
}

interface Goal {
  id: string;
  name: string;
  description: string;
  goal_type: GoalType;
  streak_connected: boolean;
  measurement_method: MeasurementMethod;
  start_date: string;
  deadline: string | null;
  target_value: string | null;
  current_value: string;
  status: string;
  progress_percentage: number;
  tracking_info: GoalTrackingInfo;
  milestones: GoalMilestone[];
  linked_habits: Array<{ id: string; habit: string; habit_name: string }>;
}

interface ImportantEvent {
  id: string;
  title: string;
  event_date: string;
  event_type: "exam" | "assignment" | "deadline" | "event" | "other";
  description: string;
  days_remaining: number;
}

interface TodoTask {
  id: string;
  title: string;
  due_date: string | null;
  is_completed: boolean;
}

export function GoalsPage() {
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();
  const highlightedEventDate = searchParams.get("eventDate");
  const today = new Date().toISOString().slice(0, 10);

  // Goal create/edit state
  const [editingGoalId, setEditingGoalId] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [goalType, setGoalType] = useState<GoalType>("standard");
  const [startDate, setStartDate] = useState(today);
  const [deadline, setDeadline] = useState("");
  const [method, setMethod] = useState<MeasurementMethod>("milestones");
  const [targetValue, setTargetValue] = useState("100");
  const [milestoneTitle, setMilestoneTitle] = useState<Record<string, string>>({});
  const [milestoneDate, setMilestoneDate] = useState<Record<string, string>>({});
  const [editingMilestoneId, setEditingMilestoneId] = useState<string | null>(null);
  const [editMilestoneTitle, setEditMilestoneTitle] = useState("");
  const [editMilestoneDate, setEditMilestoneDate] = useState("");
  const [selectedHabit, setSelectedHabit] = useState<Record<string, string>>({});
  const [progressInput, setProgressInput] = useState<Record<string, string>>({});

  // Important Event create/edit state
  const [editingEventId, setEditingEventId] = useState<string | null>(null);
  const [eventTitle, setEventTitle] = useState("");
  const [eventDate, setEventDate] = useState(highlightedEventDate ?? "");
  const [eventType, setEventType] = useState<ImportantEvent["event_type"]>("exam");

  // Todo create/edit state
  const [editingTodoId, setEditingTodoId] = useState<string | null>(null);
  const [todoTitle, setTodoTitle] = useState("");
  const [todoDueDate, setTodoDueDate] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["goals"],
    queryFn: () => apiRequest<PaginatedData<Goal>>("/goals/"),
  });

  const { data: eventsRes } = useQuery({
    queryKey: ["important-events"],
    queryFn: () => apiRequest<PaginatedData<ImportantEvent>>("/events/"),
  });

  const { data: todosRes } = useQuery({
    queryKey: ["todo-tasks"],
    queryFn: () => apiRequest<PaginatedData<TodoTask>>("/todos/"),
  });

  const { data: habitsRes } = useQuery({
    queryKey: ["habits", "active"],
    queryFn: () => habitsApi.listHabits("active"),
  });

  const resetGoalForm = () => {
    setEditingGoalId(null);
    setName("");
    setGoalType("standard");
    setStartDate(today);
    setDeadline("");
    setMethod("milestones");
    setTargetValue("100");
  };

  const saveGoal = useMutation({
    mutationFn: () => {
      const payload = {
        name,
        goal_type: goalType,
        streak_connected: goalType === "standard",
        measurement_method: method,
        target_value: method === "numeric_target" ? Number(targetValue) : null,
        start_date: startDate || today,
        deadline: deadline || null,
      };
      if (editingGoalId) {
        return apiRequest<Goal>(`/goals/${editingGoalId}/`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
      }
      return apiRequest<Goal>("/goals/", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    },
    onSuccess: () => {
      resetGoalForm();
      queryClient.invalidateQueries({ queryKey: ["goals"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });

  const deleteGoal = useMutation({
    mutationFn: (id: string) => apiRequest(`/goals/${id}/`, { method: "DELETE" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["goals"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });

  const addMilestone = useMutation({
    mutationFn: ({ goalId, title, target_date }: { goalId: string; title: string; target_date?: string | null }) =>
      apiRequest(`/goals/${goalId}/milestones/`, {
        method: "POST",
        body: JSON.stringify({ title, target_date: target_date || null }),
      }),
    onSuccess: (_, vars) => {
      setMilestoneTitle((prev) => ({ ...prev, [vars.goalId]: "" }));
      setMilestoneDate((prev) => ({ ...prev, [vars.goalId]: "" }));
      queryClient.invalidateQueries({ queryKey: ["goals"] });
    },
  });

  const updateMilestone = useMutation({
    mutationFn: ({ goalId, milestoneId }: { goalId: string; milestoneId: string }) =>
      apiRequest(`/goals/${goalId}/milestones/${milestoneId}/`, {
        method: "PATCH",
        body: JSON.stringify({ title: editMilestoneTitle, target_date: editMilestoneDate || null }),
      }),
    onSuccess: () => {
      setEditingMilestoneId(null);
      queryClient.invalidateQueries({ queryKey: ["goals"] });
    },
  });

  const deleteMilestone = useMutation({
    mutationFn: ({ goalId, milestoneId }: { goalId: string; milestoneId: string }) =>
      apiRequest(`/goals/${goalId}/milestones/${milestoneId}/`, { method: "DELETE" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["goals"] }),
  });

  const toggleMilestone = useMutation({
    mutationFn: ({ goalId, milestoneId }: { goalId: string; milestoneId: string }) =>
      apiRequest(`/goals/${goalId}/milestones/${milestoneId}/toggle/`, { method: "POST" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["goals"] }),
  });

  const linkHabit = useMutation({
    mutationFn: ({ goalId, habitId }: { goalId: string; habitId: string }) =>
      apiRequest(`/goals/${goalId}/habits/`, { method: "POST", body: JSON.stringify({ habit_id: habitId }) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["goals"] }),
  });

  const updateProgress = useMutation({
    mutationFn: ({ goalId, currentValue }: { goalId: string; currentValue: number }) =>
      apiRequest(`/goals/${goalId}/`, { method: "PATCH", body: JSON.stringify({ current_value: currentValue }) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["goals"] }),
  });

  const resetEventForm = () => {
    setEditingEventId(null);
    setEventTitle("");
    setEventDate("");
    setEventType("exam");
  };

  const saveEvent = useMutation({
    mutationFn: () => {
      const payload = { title: eventTitle, event_date: eventDate, event_type: eventType };
      if (editingEventId) {
        return apiRequest(`/events/${editingEventId}/`, { method: "PATCH", body: JSON.stringify(payload) });
      }
      return apiRequest("/events/", { method: "POST", body: JSON.stringify(payload) });
    },
    onSuccess: () => {
      resetEventForm();
      queryClient.invalidateQueries({ queryKey: ["important-events"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["calendar"] });
    },
  });

  const deleteEvent = useMutation({
    mutationFn: (id: string) => apiRequest(`/events/${id}/`, { method: "DELETE" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["important-events"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["calendar"] });
    },
  });

  const resetTodoForm = () => {
    setEditingTodoId(null);
    setTodoTitle("");
    setTodoDueDate("");
  };

  const saveTodo = useMutation({
    mutationFn: () => {
      const payload = { title: todoTitle, due_date: todoDueDate || null };
      if (editingTodoId) {
        return apiRequest(`/todos/${editingTodoId}/`, { method: "PATCH", body: JSON.stringify(payload) });
      }
      return apiRequest("/todos/", { method: "POST", body: JSON.stringify(payload) });
    },
    onSuccess: () => {
      resetTodoForm();
      queryClient.invalidateQueries({ queryKey: ["todo-tasks"] });
    },
  });

  const toggleTodo = useMutation({
    mutationFn: (id: string) => apiRequest(`/todos/${id}/toggle/`, { method: "POST" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["todo-tasks"] }),
  });

  const deleteTodo = useMutation({
    mutationFn: (id: string) => apiRequest(`/todos/${id}/`, { method: "DELETE" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["todo-tasks"] }),
  });

  const goals = data?.data.results ?? [];
  const standardGoals = goals.filter((g) => g.goal_type !== "competitive_exam");
  const examGoals = goals.filter((g) => g.goal_type === "competitive_exam");
  const events = eventsRes?.data.results ?? [];
  const todos = todosRes?.data.results ?? [];
  const habits = habitsRes?.data.results ?? [];

  const renderGoalCard = (goal: Goal) => {
    const isExam = goal.goal_type === "competitive_exam";
    return (
      <div
        key={goal.id}
        className={`surface-card p-5 space-y-4 ${
          isExam ? "border-amber-500/40 bg-gradient-to-br from-amber-500/10 via-[#15121d] to-violet-500/10" : ""
        }`}
      >
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className="font-semibold text-lg">{goal.name}</h3>
              {isExam ? (
                <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/20 border border-amber-500/40 text-amber-300 px-2.5 py-0.5 text-[11px] font-semibold">
                  <GraduationCap className="w-3 h-3" /> Competitive Exam Prep
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 rounded-full bg-violet-500/20 border border-violet-500/40 text-violet-300 px-2.5 py-0.5 text-[11px] font-semibold">
                  <Flame className="w-3 h-3 text-amber-400" /> {goal.tracking_info?.current_streak ?? 0}d Goal Streak
                </span>
              )}
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Start: {goal.start_date} · End: {goal.deadline || "No end date"} · Method: {goal.measurement_method}
            </p>
          </div>

          <div className="flex items-center gap-2">
            <span className="text-sm font-bold text-violet-400 mr-2">{goal.progress_percentage}%</span>
            <button
              type="button"
              title="Modify goal"
              onClick={() => {
                setEditingGoalId(goal.id);
                setName(goal.name);
                setGoalType(goal.goal_type);
                setStartDate(goal.start_date);
                setDeadline(goal.deadline ?? "");
                setMethod(goal.measurement_method);
                setTargetValue(goal.target_value ? String(Number(goal.target_value)) : "100");
              }}
              className="p-1.5 rounded-lg border border-slate-300 dark:border-white/15 hover:bg-white/10"
            >
              <Pencil className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              title="Delete goal"
              onClick={() => deleteGoal.mutate(goal.id)}
              className="p-1.5 rounded-lg border border-rose-400/40 text-rose-400 hover:bg-rose-500/15"
            >
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        <div className="h-2 rounded-full bg-slate-100 dark:bg-white/10 overflow-hidden">
          <div
            className={`h-full transition-all ${isExam ? "bg-amber-500" : "bg-violet-600"}`}
            style={{ width: `${goal.progress_percentage}%` }}
          />
        </div>

        {isExam && goal.tracking_info && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-center text-xs rounded-xl bg-black/25 p-3 border border-white/10">
            <div>
              <p className="font-bold text-amber-400">{goal.tracking_info.elapsed_days ?? 0}</p>
              <p className="text-slate-400">Days Elapsed</p>
            </div>
            <div>
              <p className="font-bold text-sky-400">{goal.tracking_info.days_remaining ?? "—"}</p>
              <p className="text-slate-400">Days Left</p>
            </div>
            <div>
              <p className="font-bold text-emerald-400">{goal.tracking_info.focus_hours} hrs</p>
              <p className="text-slate-400">Exam Focus Logged</p>
            </div>
            <div>
              <p className="font-bold text-violet-400">{goal.tracking_info.timeline_percentage ?? 0}%</p>
              <p className="text-slate-400">Timeline Elapsed</p>
            </div>
          </div>
        )}

        {goal.measurement_method === "milestones" && (
          <>
            <ul className="space-y-1.5">
              {goal.milestones.map((m) => (
                <li key={m.id} className="flex items-center justify-between gap-2 text-sm">
                  {editingMilestoneId === m.id ? (
                    <div className="flex flex-1 gap-2 items-center">
                      <input
                        value={editMilestoneTitle}
                        onChange={(e) => setEditMilestoneTitle(e.target.value)}
                        className="flex-1 rounded-lg border border-white/15 bg-transparent px-2 py-1 text-xs"
                      />
                      <input
                        type="date"
                        value={editMilestoneDate}
                        onChange={(e) => setEditMilestoneDate(e.target.value)}
                        className="rounded-lg border border-white/15 bg-transparent px-2 py-1 text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => updateMilestone.mutate({ goalId: goal.id, milestoneId: m.id })}
                        className="rounded bg-violet-600 px-2.5 py-1 text-xs text-white"
                      >
                        Save
                      </button>
                    </div>
                  ) : (
                    <>
                      <button
                        type="button"
                        onClick={() => toggleMilestone.mutate({ goalId: goal.id, milestoneId: m.id })}
                        className="flex items-center gap-2 text-left hover:text-violet-400"
                      >
                        {m.status === "completed" ? (
                          <CheckSquare className="w-4 h-4 text-emerald-500" />
                        ) : (
                          <Square className="w-4 h-4 text-slate-400" />
                        )}
                        <span className={m.status === "completed" ? "line-through text-slate-400" : ""}>
                          {m.title}
                        </span>
                        {m.target_date && (
                          <span className="text-[11px] text-slate-400">({m.target_date})</span>
                        )}
                      </button>
                      <div className="flex gap-1.5">
                        <button
                          type="button"
                          onClick={() => {
                            setEditingMilestoneId(m.id);
                            setEditMilestoneTitle(m.title);
                            setEditMilestoneDate(m.target_date ?? "");
                          }}
                          className="p-1 text-slate-400 hover:text-slate-200"
                        >
                          <Pencil className="w-3 h-3" />
                        </button>
                        <button
                          type="button"
                          onClick={() => deleteMilestone.mutate({ goalId: goal.id, milestoneId: m.id })}
                          className="p-1 text-slate-400 hover:text-rose-400"
                        >
                          <Trash2 className="w-3 h-3" />
                        </button>
                      </div>
                    </>
                  )}
                </li>
              ))}
            </ul>
            <div className="flex flex-wrap gap-2">
              <input
                value={milestoneTitle[goal.id] ?? ""}
                onChange={(e) => setMilestoneTitle((p) => ({ ...p, [goal.id]: e.target.value }))}
                placeholder="Add milestone / syllabus topic..."
                className="flex-1 min-w-[160px] rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-1.5 text-sm"
              />
              <input
                type="date"
                value={milestoneDate[goal.id] ?? ""}
                onChange={(e) => setMilestoneDate((p) => ({ ...p, [goal.id]: e.target.value }))}
                className="rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-2.5 py-1.5 text-xs"
              />
              <button
                type="button"
                onClick={() => {
                  const title = (milestoneTitle[goal.id] ?? "").trim();
                  if (title)
                    addMilestone.mutate({
                      goalId: goal.id,
                      title,
                      target_date: milestoneDate[goal.id] || null,
                    });
                }}
                className="rounded-xl border border-slate-300 dark:border-white/15 px-3 py-1.5 text-xs font-semibold"
              >
                Add
              </button>
            </div>
          </>
        )}

        {(goal.measurement_method === "numeric_target" || goal.measurement_method === "manual") && (
          <div className="flex gap-2 items-center">
            <input
              type="number"
              placeholder={`Current (${goal.current_value})`}
              value={progressInput[goal.id] ?? ""}
              onChange={(e) => setProgressInput((p) => ({ ...p, [goal.id]: e.target.value }))}
              className="w-40 rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-1.5 text-sm"
            />
            <button
              type="button"
              disabled={updateProgress.isPending}
              onClick={() => {
                const raw = progressInput[goal.id];
                if (raw === undefined || raw.trim() === "") return;
                const val = Number(raw);
                if (!Number.isNaN(val)) updateProgress.mutate({ goalId: goal.id, currentValue: val });
              }}
              className="rounded-xl border border-slate-300 dark:border-white/15 px-3 py-1.5 text-xs font-semibold disabled:opacity-60"
            >
              {updateProgress.isPending ? "Updating..." : "Update Progress"}
            </button>
          </div>
        )}

        <div className="border-t border-slate-100 dark:border-white/10 pt-3 space-y-2">
          <div className="flex flex-wrap gap-1.5 text-xs">
            {goal.linked_habits.map((lh) => (
              <span key={lh.id} className="rounded-full bg-slate-100 dark:bg-white/10 px-2.5 py-0.5">
                {lh.habit_name}
              </span>
            ))}
          </div>
          {habits.length > 0 && (
            <div className="flex gap-2">
              <select
                value={selectedHabit[goal.id] ?? ""}
                onChange={(e) => setSelectedHabit((p) => ({ ...p, [goal.id]: e.target.value }))}
                className="rounded-xl border border-slate-300 dark:border-white/15 bg-white dark:bg-[#191627] px-3 py-1 text-xs"
              >
                <option value="">Link a daily target...</option>
                {habits.map((h) => (
                  <option key={h.id} value={h.id}>
                    {h.name}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={() => {
                  const hid = selectedHabit[goal.id];
                  if (hid) linkHabit.mutate({ goalId: goal.id, habitId: hid });
                }}
                className="rounded-xl border border-slate-300 dark:border-white/15 px-3 py-1 text-xs font-semibold"
              >
                Link
              </button>
            </div>
          )}
        </div>
      </div>
    );
  };

  return (
    <AppLayout>
      <div className="max-w-5xl mx-auto space-y-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Goals, Competitive Exams &amp; Events</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Standard goals connect to streaks; long-duration competitive exams track separately with start &amp; end dates.
          </p>
        </div>

        {/* Important Student Dates & Quick To-Do */}
        <div id="events" className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="surface-card p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold flex items-center gap-2">
                <CalendarDays className="w-4 h-4 text-violet-500" /> Important Dates &amp; Events
              </h2>
              {highlightedEventDate && (
                <span className="text-xs text-amber-400 font-medium">Selected: {highlightedEventDate}</span>
              )}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (eventTitle.trim() && eventDate) saveEvent.mutate();
              }}
              className="grid grid-cols-1 sm:grid-cols-4 gap-2"
            >
              <input
                required
                value={eventTitle}
                onChange={(e) => setEventTitle(e.target.value)}
                placeholder="Exam / Event title..."
                className="sm:col-span-2 rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-1.5 text-sm"
              />
              <input
                required
                type="date"
                value={eventDate}
                onChange={(e) => setEventDate(e.target.value)}
                className="rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-2.5 py-1.5 text-xs"
              />
              <select
                value={eventType}
                onChange={(e) => setEventType(e.target.value as ImportantEvent["event_type"])}
                className="rounded-xl border border-slate-300 dark:border-white/15 bg-white dark:bg-[#191627] px-2 py-1.5 text-xs"
              >
                <option value="exam">Exam</option>
                <option value="assignment">Assignment</option>
                <option value="deadline">Deadline</option>
                <option value="event">Event</option>
                <option value="other">Other</option>
              </select>
              <div className="sm:col-span-4 flex gap-2">
                <button
                  type="submit"
                  disabled={saveEvent.isPending}
                  className="flex-1 rounded-xl bg-violet-600 py-1.5 text-xs font-semibold text-white hover:bg-violet-700 disabled:opacity-60"
                >
                  {saveEvent.isPending ? "Saving..." : editingEventId ? "Update Event" : "Pin Important Date"}
                </button>
                {editingEventId && (
                  <button
                    type="button"
                    onClick={resetEventForm}
                    className="rounded-xl border border-white/15 px-3 py-1.5 text-xs"
                  >
                    Cancel
                  </button>
                )}
              </div>
            </form>

            {events.length === 0 ? (
              <p className="text-xs text-slate-500">No pinned dates yet.</p>
            ) : (
              <ul className="divide-y divide-slate-100 dark:divide-white/5 text-sm">
                {events.map((ev) => (
                  <li
                    key={ev.id}
                    className={`py-2 flex items-center justify-between gap-2 rounded px-1 ${
                      highlightedEventDate === ev.event_date ? "bg-violet-500/15" : ""
                    }`}
                  >
                    <div>
                      <span className="font-medium">{ev.title}</span>
                      <span className="ml-2 text-[11px] uppercase px-2 py-0.5 rounded bg-violet-500/15 text-violet-400">
                        {ev.event_type}
                      </span>
                      <p className="text-xs text-slate-500">{ev.event_date}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold text-amber-500">
                        {ev.days_remaining === 0
                          ? "Today"
                          : ev.days_remaining > 0
                            ? `In ${ev.days_remaining}d`
                            : `${Math.abs(ev.days_remaining)}d ago`}
                      </span>
                      <button
                        type="button"
                        title="Modify event"
                        onClick={() => {
                          setEditingEventId(ev.id);
                          setEventTitle(ev.title);
                          setEventDate(ev.event_date);
                          setEventType(ev.event_type);
                        }}
                        className="text-slate-400 hover:text-slate-200"
                      >
                        <Pencil className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        title="Delete event"
                        onClick={() => deleteEvent.mutate(ev.id)}
                        className="text-slate-400 hover:text-rose-400"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="surface-card p-5 space-y-4">
            <h2 className="font-semibold flex items-center gap-2">
              <ListTodo className="w-4 h-4 text-emerald-500" /> Quick Study To-Do (No Streak Impact)
            </h2>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (todoTitle.trim()) saveTodo.mutate();
              }}
              className="flex flex-wrap gap-2"
            >
              <input
                value={todoTitle}
                onChange={(e) => setTodoTitle(e.target.value)}
                placeholder="Add or edit quick task..."
                className="flex-1 min-w-[140px] rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-1.5 text-sm"
              />
              <input
                type="date"
                value={todoDueDate}
                onChange={(e) => setTodoDueDate(e.target.value)}
                className="rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-2.5 py-1.5 text-xs"
              />
              <button type="submit" className="rounded-xl bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white">
                {editingTodoId ? "Save" : "Add"}
              </button>
              {editingTodoId && (
                <button type="button" onClick={resetTodoForm} className="rounded-xl border border-white/15 px-2.5 py-1.5 text-xs">
                  Cancel
                </button>
              )}
            </form>
            {todos.length === 0 ? (
              <p className="text-xs text-slate-500">No quick tasks added.</p>
            ) : (
              <ul className="space-y-1.5 text-sm">
                {todos.map((t) => (
                  <li key={t.id} className="flex items-center justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => toggleTodo.mutate(t.id)}
                      className="flex items-center gap-2 text-left hover:text-violet-400"
                    >
                      {t.is_completed ? (
                        <CheckSquare className="w-4 h-4 text-emerald-500" />
                      ) : (
                        <Square className="w-4 h-4 text-slate-400" />
                      )}
                      <span className={t.is_completed ? "line-through text-slate-500" : ""}>{t.title}</span>
                      {t.due_date && <span className="text-[11px] text-slate-400">({t.due_date})</span>}
                    </button>
                    <div className="flex gap-1.5">
                      <button
                        type="button"
                        onClick={() => {
                          setEditingTodoId(t.id);
                          setTodoTitle(t.title);
                          setTodoDueDate(t.due_date ?? "");
                        }}
                        className="text-slate-400 hover:text-slate-200"
                      >
                        <Pencil className="w-3 h-3" />
                      </button>
                      <button
                        type="button"
                        onClick={() => deleteTodo.mutate(t.id)}
                        className="text-slate-400 hover:text-rose-400"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        {/* Create / Edit Goal & Competitive Exam Form */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (name.trim()) saveGoal.mutate();
          }}
          className="surface-card p-5 space-y-3"
        >
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-sm">
              {editingGoalId ? "Modify Goal" : "Create Goal or Competitive Exam Tracker"}
            </h2>
            {editingGoalId && (
              <button type="button" onClick={resetGoalForm} className="text-xs underline text-slate-400">
                Cancel Edit
              </button>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-6 gap-3">
            <input
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Goal or Exam name (e.g., JEE / UPSC / Python)"
              className="md:col-span-2 rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-2 text-sm"
            />
            <select
              value={goalType}
              onChange={(e) => setGoalType(e.target.value as GoalType)}
              className="rounded-xl border border-slate-300 dark:border-white/15 bg-white dark:bg-[#191627] px-3 py-2 text-sm"
            >
              <option value="standard">Standard (Streak)</option>
              <option value="competitive_exam">Competitive Exam (Separate)</option>
            </select>
            <select
              value={method}
              onChange={(e) => setMethod(e.target.value as MeasurementMethod)}
              className="rounded-xl border border-slate-300 dark:border-white/15 bg-white dark:bg-[#191627] px-3 py-2 text-sm"
            >
              <option value="milestones">Milestones</option>
              <option value="numeric_target">Numeric Target</option>
              <option value="linked_habits">Linked Targets</option>
              <option value="manual">Manual %</option>
            </select>
            <div>
              <label className="block text-[10px] text-slate-400">Start Date</label>
              <input
                required
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-2.5 py-1.5 text-xs"
              />
            </div>
            <div>
              <label className="block text-[10px] text-slate-400">End Date</label>
              <input
                type="date"
                value={deadline}
                onChange={(e) => setDeadline(e.target.value)}
                className="w-full rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-2.5 py-1.5 text-xs"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            {method === "numeric_target" ? (
              <input
                type="number"
                min={1}
                value={targetValue}
                onChange={(e) => setTargetValue(e.target.value)}
                placeholder="Numeric Target"
                className="w-36 rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-1.5 text-sm"
              />
            ) : (
              <span className="text-xs text-slate-400">
                {goalType === "competitive_exam"
                  ? "Tracked separately in Competitive Exam Long-Duration Prep format."
                  : "Connected to streak tracking via linked daily targets, milestones, and focus sessions."}
              </span>
            )}
            <button
              type="submit"
              disabled={saveGoal.isPending}
              className="inline-flex items-center gap-1.5 rounded-xl bg-violet-600 px-4 py-2 text-sm font-semibold text-white hover:bg-violet-700 disabled:opacity-60"
            >
              <Plus className="w-4 h-4" /> {saveGoal.isPending ? "Saving..." : editingGoalId ? "Save Changes" : "Add Goal"}
            </button>
          </div>
        </form>

        {isLoading ? (
          <p className="text-sm text-slate-500">Loading goals...</p>
        ) : (
          <div className="space-y-6">
            {examGoals.length > 0 && (
              <div className="space-y-3">
                <h2 className="text-lg font-bold flex items-center gap-2 text-amber-400">
                  <GraduationCap className="w-5 h-5" /> Competitive Exam Long-Duration Prep (Separate Format)
                </h2>
                <div className="space-y-4">{examGoals.map(renderGoalCard)}</div>
              </div>
            )}

            <div className="space-y-3">
              <h2 className="text-lg font-bold flex items-center gap-2">
                <Flame className="w-5 h-5 text-violet-400" /> Streak-Connected Goals
              </h2>
              {standardGoals.length === 0 ? (
                <p className="text-sm text-slate-500">No standard streak-connected goals yet.</p>
              ) : (
                <div className="space-y-4">{standardGoals.map(renderGoalCard)}</div>
              )}
            </div>
          </div>
        )}
      </div>
    </AppLayout>
  );
}
