import { useCallback, useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { flushOfflineQueue, readOfflineQueue } from "../utils/offlineQueue";

export function useOfflineSync() {
  const queryClient = useQueryClient();
  const [online, setOnline] = useState(() => (typeof navigator !== "undefined" ? navigator.onLine : true));
  const [pendingCount, setPendingCount] = useState(() => readOfflineQueue().length);

  const syncNow = useCallback(async () => {
    const synced = await flushOfflineQueue();
    setPendingCount(readOfflineQueue().length);
    if (synced > 0) {
      queryClient.invalidateQueries({ queryKey: ["habits"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["calendar"] });
    }
    return synced;
  }, [queryClient]);

  useEffect(() => {
    const onOnline = () => {
      setOnline(true);
      void syncNow();
    };
    const onOffline = () => setOnline(false);

    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, [syncNow]);

  const refreshQueueCount = useCallback(() => {
    setPendingCount(readOfflineQueue().length);
  }, []);

  return { online, pendingCount, syncNow, refreshQueueCount };
}
