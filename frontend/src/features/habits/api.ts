import { apiRequest } from "../../api/client";
import { PaginatedData } from "../../types/api";
import { FrequencyType, Habit, HabitCategory, HabitLog, HabitPriority, HabitStatus, TodayHabitItem, TrackingType } from "./types";

export interface CreateHabitPayload {
  name: string;
  description?: string;
  category?: string | null;
  tracking_type: TrackingType;
  target_value?: number | null;
  unit?: string;
  priority: HabitPriority;
  start_date: string;
  end_date?: string | null;
  color?: string;
  schedule: {
    frequency_type: FrequencyType;
    weekdays?: number[];
    weekly_target?: number | null;
    effective_from: string;
  };
}

export const habitsApi = {
  listCategories: () => apiRequest<PaginatedData<HabitCategory>>("/habit-categories/"),
  createCategory: (payload: { name: string; color?: string; icon?: string }) =>
    apiRequest<HabitCategory>("/habit-categories/", { method: "POST", body: JSON.stringify(payload) }),
  listHabits: (status?: HabitStatus) =>
    apiRequest<PaginatedData<Habit>>(`/habits/${status ? `?status=${status}` : ""}`),
  getHabit: (id: string) => apiRequest<Habit>(`/habits/${id}/`),
  createHabit: (payload: CreateHabitPayload) =>
    apiRequest<Habit>("/habits/", { method: "POST", body: JSON.stringify(payload) }),
  updateHabit: (id: string, payload: Partial<CreateHabitPayload>) =>
    apiRequest<Habit>(`/habits/${id}/`, { method: "PATCH", body: JSON.stringify(payload) }),
  deleteHabit: (id: string) => apiRequest<null>(`/habits/${id}/?hard=true`, { method: "DELETE" }),
  archiveHabit: (id: string) => apiRequest<Habit>(`/habits/${id}/archive/`, { method: "POST" }),
  pauseHabit: (id: string) => apiRequest<Habit>(`/habits/${id}/pause/`, { method: "POST" }),
  resumeHabit: (id: string) => apiRequest<Habit>(`/habits/${id}/resume/`, { method: "POST" }),
  getToday: () => apiRequest<{ date: string; habits: TodayHabitItem[] }>("/habits/today/"),
  listLogs: (id: string) => apiRequest<PaginatedData<HabitLog>>(`/habits/${id}/logs/`),
  recordLog: (
    id: string,
    payload: { log_date?: string; status?: "completed" | "missed"; actual_value?: number; increment?: boolean; note?: string },
  ) => apiRequest<{ log: HabitLog; habit: Habit }>(`/habits/${id}/logs/`, { method: "POST", body: JSON.stringify(payload) }),
};
