import { apiRequest } from "../api/client";

export interface OfflineMutation {
  operation_id: string;
  habit_id: string;
  payload: Record<string, unknown>;
  created_at: string;
}

const QUEUE_KEY = "habitflow_offline_queue";

export function readOfflineQueue(): OfflineMutation[] {
  try {
    const raw = localStorage.getItem(QUEUE_KEY);
    return raw ? (JSON.parse(raw) as OfflineMutation[]) : [];
  } catch {
    return [];
  }
}

export function enqueueOfflineMutation(habitId: string, payload: Record<string, unknown>): OfflineMutation {
  const item: OfflineMutation = {
    operation_id: crypto.randomUUID(),
    habit_id: habitId,
    payload,
    created_at: new Date().toISOString(),
  };
  const queue = readOfflineQueue();
  queue.push(item);
  localStorage.setItem(QUEUE_KEY, JSON.stringify(queue));
  return item;
}

export async function flushOfflineQueue(): Promise<number> {
  const queue = readOfflineQueue();
  if (queue.length === 0 || !navigator.onLine) return 0;

  await apiRequest("/habits/sync/", {
    method: "POST",
    body: JSON.stringify({ operations: queue }),
  });
  localStorage.removeItem(QUEUE_KEY);
  return queue.length;
}
