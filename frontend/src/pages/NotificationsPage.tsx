import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, Check, Clock } from "lucide-react";
import { apiRequest } from "../api/client";
import { AppLayout } from "../layouts/AppLayout";
import { PaginatedData } from "../types/api";

interface NotificationItem {
  id: string;
  title: string;
  message: string;
  notification_type: string;
  status: "pending" | "sent" | "failed" | "read";
  scheduled_at: string | null;
  created_at: string;
}

interface NotificationPref {
  in_app_enabled: boolean;
  browser_push_enabled: boolean;
  email_enabled: boolean;
  habit_reminders: boolean;
  goal_deadlines: boolean;
  daily_planning_time: string | null;
  evening_review_time: string | null;
}

export function NotificationsPage() {
  const queryClient = useQueryClient();
  const [prefState, setPrefState] = useState<NotificationPref | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  const { data: listRes, isLoading } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => apiRequest<PaginatedData<NotificationItem>>("/notifications/"),
  });

  const { data: prefRes } = useQuery({
    queryKey: ["notification-preferences"],
    queryFn: () => apiRequest<NotificationPref>("/notification-preferences/"),
  });

  useEffect(() => {
    if (prefRes?.data) setPrefState(prefRes.data);
  }, [prefRes]);

  const markRead = useMutation({
    mutationFn: (id: string) => apiRequest(`/notifications/${id}/read/`, { method: "POST" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["notifications"] }),
  });

  const snooze = useMutation({
    mutationFn: (id: string) =>
      apiRequest(`/notifications/${id}/snooze/`, { method: "POST", body: JSON.stringify({ minutes: 15 }) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["notifications"] }),
  });

  const savePrefs = useMutation({
    mutationFn: (payload: NotificationPref) =>
      apiRequest<NotificationPref>("/notification-preferences/", {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      setSavedMsg("Notification preferences saved.");
      queryClient.invalidateQueries({ queryKey: ["notification-preferences"] });
    },
  });

  const enableBrowserAlerts = async () => {
    if ("Notification" in window) {
      await Notification.requestPermission();
    }
  };

  const notifications = listRes?.data.results ?? [];

  return (
    <AppLayout>
      <div className="max-w-4xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold">Notifications &amp; Reminders</h1>
            <p className="text-sm text-slate-500">Manage habit alerts, snoozes, and delivery channels.</p>
          </div>
          <button
            type="button"
            onClick={enableBrowserAlerts}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-xs font-semibold"
          >
            <Bell className="w-4 h-4" /> Allow Browser Alerts
          </button>
        </div>

        {prefState && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setSavedMsg(null);
              savePrefs.mutate(prefState);
            }}
            className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4"
          >
            <h2 className="font-semibold">Preferences</h2>
            {savedMsg && <p className="text-xs text-emerald-600">{savedMsg}</p>}
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3 text-sm">
              {(
                [
                  ["in_app_enabled", "In-app notifications"],
                  ["browser_push_enabled", "Browser push"],
                  ["email_enabled", "Email alerts"],
                  ["habit_reminders", "Habit reminders"],
                  ["goal_deadlines", "Goal deadlines"],
                ] as const
              ).map(([key, label]) => (
                <label key={key} className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={Boolean(prefState[key])}
                    onChange={(e) => setPrefState({ ...prefState, [key]: e.target.checked })}
                  />
                  <span>{label}</span>
                </label>
              ))}
            </div>
            <div className="grid grid-cols-2 gap-3 max-w-md">
              <div>
                <label className="block text-xs text-slate-500 mb-1">Daily planning time</label>
                <input
                  type="time"
                  value={prefState.daily_planning_time ?? ""}
                  onChange={(e) => setPrefState({ ...prefState, daily_planning_time: e.target.value || null })}
                  className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-1.5 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-500 mb-1">Evening review time</label>
                <input
                  type="time"
                  value={prefState.evening_review_time ?? ""}
                  onChange={(e) => setPrefState({ ...prefState, evening_review_time: e.target.value || null })}
                  className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-1.5 text-sm"
                />
              </div>
            </div>
            <button type="submit" className="rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white">
              Save Preferences
            </button>
          </form>
        )}

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <h2 className="font-semibold">Inbox</h2>
          {isLoading ? (
            <p className="text-sm text-slate-500">Loading notifications...</p>
          ) : notifications.length === 0 ? (
            <p className="text-sm text-slate-500">No notifications yet.</p>
          ) : (
            <ul className="divide-y divide-slate-100 dark:divide-slate-800">
              {notifications.map((n) => (
                <li key={n.id} className="py-3 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="font-medium text-sm">{n.title}</p>
                    <p className="text-xs text-slate-500">{n.message}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-[11px] uppercase text-slate-400">{n.status}</span>
                    {n.status !== "read" && (
                      <>
                        <button
                          onClick={() => snooze.mutate(n.id)}
                          className="inline-flex items-center gap-1 rounded border border-slate-300 dark:border-slate-700 px-2 py-1 text-xs"
                        >
                          <Clock className="w-3 h-3" /> 15m
                        </button>
                        <button
                          onClick={() => markRead.mutate(n.id)}
                          className="inline-flex items-center gap-1 rounded bg-emerald-600 px-2 py-1 text-xs text-white"
                        >
                          <Check className="w-3 h-3" /> Read
                        </button>
                      </>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </AppLayout>
  );
}
