export type TrackingType = "boolean" | "numeric" | "duration";
export type HabitPriority = "low" | "medium" | "high";
export type HabitStatus = "active" | "paused" | "archived";
export type FrequencyType = "daily" | "weekdays" | "weekly_target" | "custom";

export interface HabitCategory {
  id: string;
  name: string;
  color: string;
  icon: string;
  is_system: boolean;
}

export interface HabitSchedule {
  id: string;
  frequency_type: FrequencyType;
  weekdays: number[];
  weekly_target: number | null;
  custom_interval_days: number | null;
  reminder_time: string | null;
  effective_from: string;
  effective_until: string | null;
}

export interface HabitStreaks {
  current_streak: number;
  longest_streak: number;
  total_completions: number;
  completion_rate: number;
}

export interface Habit {
  id: string;
  category: string | null;
  category_detail: HabitCategory | null;
  name: string;
  description: string;
  tracking_type: TrackingType;
  target_value: string | null;
  unit: string;
  priority: HabitPriority;
  start_date: string;
  end_date: string | null;
  status: HabitStatus;
  color: string;
  icon: string;
  schedules: HabitSchedule[];
  streaks: HabitStreaks;
  created_at: string;
  updated_at: string;
}

export interface HabitLog {
  id: string;
  habit: string;
  log_date: string;
  status: "completed" | "partial" | "missed";
  actual_value: string | null;
  progress_percentage: number;
  note: string;
}

export interface TodayHabitItem {
  habit: Habit;
  today_log: HabitLog | null;
}
