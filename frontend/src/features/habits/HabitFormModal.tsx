import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { FrequencyType, Habit, HabitCategory, HabitPriority, TrackingType } from "./types";
import { CreateHabitPayload, habitsApi } from "./api";

const WEEKDAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

interface HabitFormModalProps {
  categories: HabitCategory[];
  initialHabit?: Habit | null;
  onClose: () => void;
  onSubmit: (payload: CreateHabitPayload) => Promise<void>;
}

export function HabitFormModal({ categories, initialHabit, onClose, onSubmit }: HabitFormModalProps) {
  const queryClient = useQueryClient();
  const today = new Date().toISOString().slice(0, 10);
  const initialSchedule = initialHabit?.schedules?.[0];

  const [name, setName] = useState(initialHabit?.name ?? "");
  const [category, setCategory] = useState(initialHabit?.category ?? "");
  const [newCatOpen, setNewCatOpen] = useState(false);
  const [newCatName, setNewCatName] = useState("");
  const [newCatColor, setNewCatColor] = useState("#8b5cf6");
  const [trackingType, setTrackingType] = useState<TrackingType>(initialHabit?.tracking_type ?? "boolean");
  const [targetValue, setTargetValue] = useState(
    initialHabit?.target_value ? String(Number(initialHabit.target_value)) : "1",
  );
  const [unit, setUnit] = useState(initialHabit?.unit ?? "");
  const [priority, setPriority] = useState<HabitPriority>(initialHabit?.priority ?? "medium");
  const [startDate, setStartDate] = useState(initialHabit?.start_date ?? today);
  const [endDate, setEndDate] = useState(initialHabit?.end_date ?? "");
  const [frequencyType, setFrequencyType] = useState<FrequencyType>(initialSchedule?.frequency_type ?? "daily");
  const [weekdays, setWeekdays] = useState<number[]>(initialSchedule?.weekdays?.length ? initialSchedule.weekdays : [0, 1, 2, 3, 4]);
  const [weeklyTarget, setWeeklyTarget] = useState(String(initialSchedule?.weekly_target ?? 3));
  const [submitting, setSubmitting] = useState(false);

  const toggleWeekday = (idx: number) => {
    setWeekdays((prev) => (prev.includes(idx) ? prev.filter((d) => d !== idx) : [...prev, idx].sort()));
  };

  const handleTrackingTypeChange = (nextType: TrackingType) => {
    setTrackingType(nextType);
    if (nextType === "duration") {
      setUnit((prev) => (prev === "hours" || prev === "minutes" || prev === "seconds" ? prev : "hours"));
      if (!targetValue || targetValue === "0") setTargetValue("1");
    } else if (nextType === "numeric") {
      if (unit === "hours" || unit === "minutes" || unit === "seconds") setUnit("");
      if (!targetValue || targetValue === "0") setTargetValue("1");
    } else {
      setUnit("");
    }
  };

  const handleCreateCategory = async () => {
    if (!newCatName.trim()) return;
    const res = await habitsApi.createCategory({ name: newCatName.trim(), color: newCatColor });
    await queryClient.invalidateQueries({ queryKey: ["habit-categories"] });
    setCategory(res.data.id);
    setNewCatName("");
    setNewCatOpen(false);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await onSubmit({
        name: name.trim(),
        category: category || null,
        tracking_type: trackingType,
        target_value: trackingType === "boolean" ? null : Number(targetValue),
        unit: trackingType === "boolean" ? "" : unit.trim() || (trackingType === "duration" ? "hours" : "times"),
        priority,
        start_date: startDate || today,
        end_date: endDate || null,
        schedule: {
          frequency_type: frequencyType,
          weekdays: frequencyType === "weekdays" ? weekdays : [],
          weekly_target: frequencyType === "weekly_target" ? Number(weeklyTarget) : null,
          effective_from: startDate || today,
        },
      });
      onClose();
    } finally {
      setSubmitting(false);
    }
  };

  const selectClass =
    "w-full rounded-xl border border-slate-300 dark:border-white/15 bg-white dark:bg-[#191627] text-slate-900 dark:text-slate-100 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-violet-500";

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
      <div className="w-full max-w-lg rounded-2xl bg-white dark:bg-[#14121d] border border-slate-200 dark:border-white/15 p-6 space-y-4 shadow-2xl max-h-[92vh] overflow-y-auto">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold">{initialHabit ? "Edit Daily Target" : "New Daily Target"}</h2>
          <button type="button" onClick={onClose} className="text-sm text-slate-400 hover:text-slate-200">
            Cancel
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">Target Name</label>
            <input
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g., Study Physics, Drink Water, Read"
              className="w-full rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-2 text-sm"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="block text-sm font-medium">Category</label>
                <button
                  type="button"
                  onClick={() => setNewCatOpen((v) => !v)}
                  className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-violet-500 hover:text-violet-400"
                >
                  <Plus className="w-3 h-3" /> Add Category
                </button>
              </div>
              <select value={category} onChange={(e) => setCategory(e.target.value)} className={selectClass}>
                <option value="">None</option>
                {categories.map((cat) => (
                  <option key={cat.id} value={cat.id}>
                    {cat.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">Priority Theme</label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value as HabitPriority)}
                className={selectClass}
              >
                <option value="high">High Priority (Crimson Theme)</option>
                <option value="medium">Medium Priority (Violet Theme)</option>
                <option value="low">Low Priority (Teal Theme)</option>
              </select>
            </div>
          </div>

          {newCatOpen && (
            <div className="rounded-xl border border-violet-500/30 bg-violet-500/10 p-3 flex items-center gap-2">
              <input
                value={newCatName}
                onChange={(e) => setNewCatName(e.target.value)}
                placeholder="Custom category name..."
                className="flex-1 rounded-lg border border-slate-300 dark:border-white/15 bg-white dark:bg-[#191627] px-2.5 py-1.5 text-xs"
              />
              <input
                type="color"
                value={newCatColor}
                onChange={(e) => setNewCatColor(e.target.value)}
                className="w-8 h-8 rounded cursor-pointer bg-transparent"
              />
              <button
                type="button"
                onClick={() => void handleCreateCategory()}
                className="rounded-lg bg-violet-600 px-3 py-1.5 text-xs font-semibold text-white"
              >
                Save
              </button>
            </div>
          )}

          <div>
            <label className="block text-sm font-medium mb-1.5">How do you track this target?</label>
            <div className="grid grid-cols-3 gap-2 text-xs">
              {[
                { id: "boolean", title: "Checkmark", sub: "Done / Not Done" },
                { id: "numeric", title: "Quantity", sub: "e.g., 8 glasses" },
                { id: "duration", title: "Time", sub: "e.g., 2 hours" },
              ].map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => handleTrackingTypeChange(opt.id as TrackingType)}
                  className={`rounded-xl border p-2.5 text-left transition-all ${
                    trackingType === opt.id
                      ? "border-violet-500 bg-violet-600/20 text-violet-300"
                      : "border-slate-300 dark:border-white/15 hover:border-violet-400/50"
                  }`}
                >
                  <div className="font-semibold">{opt.title}</div>
                  <div className="text-[10px] opacity-75">{opt.sub}</div>
                </button>
              ))}
            </div>
          </div>

          {trackingType !== "boolean" && (
            <div className="grid grid-cols-2 gap-3 rounded-xl border border-slate-200 dark:border-white/10 p-3 bg-slate-50/50 dark:bg-white/[0.03]">
              <div>
                <label className="block text-xs font-medium mb-1">
                  {trackingType === "duration" ? "Daily Time Goal" : "Daily Goal Amount"}
                </label>
                <input
                  type="number"
                  min={0.1}
                  step="any"
                  required
                  value={targetValue}
                  onChange={(e) => setTargetValue(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">
                  {trackingType === "duration" ? "Time Unit" : "What are you counting?"}
                </label>
                {trackingType === "duration" ? (
                  <select value={unit || "hours"} onChange={(e) => setUnit(e.target.value)} className={selectClass}>
                    <option value="hours">hours (hr)</option>
                    <option value="minutes">minutes (min)</option>
                    <option value="seconds">seconds (sec)</option>
                  </select>
                ) : (
                  <input
                    value={unit}
                    onChange={(e) => setUnit(e.target.value)}
                    placeholder="e.g., pages, glasses, reps"
                    className="w-full rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-2 text-sm"
                  />
                )}
              </div>
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm font-medium mb-1">Start Date</label>
              <input
                type="date"
                required
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">End Date (optional)</label>
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="w-full rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium mb-1">Schedule</label>
            <select
              value={frequencyType}
              onChange={(e) => setFrequencyType(e.target.value as FrequencyType)}
              className={selectClass}
            >
              <option value="daily">Every Day</option>
              <option value="weekdays">Specific Days of Week</option>
              <option value="weekly_target">Times per Week</option>
            </select>
          </div>

          {frequencyType === "weekdays" && (
            <div className="flex gap-1.5 flex-wrap">
              {WEEKDAY_LABELS.map((label, idx) => (
                <button
                  key={label}
                  type="button"
                  onClick={() => toggleWeekday(idx)}
                  className={`px-2.5 py-1 rounded-md text-xs font-medium border ${
                    weekdays.includes(idx)
                      ? "bg-violet-600 text-white border-violet-600"
                      : "border-slate-300 dark:border-white/15"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          )}

          {frequencyType === "weekly_target" && (
            <div>
              <label className="block text-sm font-medium mb-1">Times per week</label>
              <input
                type="number"
                min={1}
                max={7}
                value={weeklyTarget}
                onChange={(e) => setWeeklyTarget(e.target.value)}
                className="w-full rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-2 text-sm"
              />
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 py-2.5 text-sm font-semibold text-white hover:opacity-95 disabled:opacity-60"
          >
            {submitting ? "Saving..." : initialHabit ? "Save Changes" : "Create Daily Target"}
          </button>
        </form>
      </div>
    </div>
  );
}
