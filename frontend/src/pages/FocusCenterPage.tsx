import { useEffect, useMemo, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, Check, Flag, Maximize2, Minimize2, Pause, Pencil, Play, Radio, Square, Trash2, Volume2 } from "lucide-react";
import { apiRequest } from "../api/client";
import { AppLayout } from "../layouts/AppLayout";
import { habitsApi } from "../features/habits/api";
import { PaginatedData } from "../types/api";

type TimerType = "pomodoro" | "stopwatch" | "countdown";

interface TimerSession {
  id: string;
  habit: string | null;
  habit_name: string | null;
  goal: string | null;
  goal_name: string | null;
  timer_type: TimerType;
  pomodoro_phase: string;
  status: "running" | "paused" | "completed" | "cancelled";
  started_at: string | null;
  ended_at: string | null;
  accumulated_seconds: number;
  current_segment_started_at: string | null;
  planned_duration_seconds: number | null;
  elapsed_seconds: number;
  laps: Array<{ lap: number; elapsed_seconds: number; recorded_at: string }>;
  notes: string;
}

interface TimerPreset {
  id: string;
  name: string;
  timer_type: TimerType;
  focus_seconds: number | null;
  countdown_seconds: number | null;
}

function formatClock(totalSeconds: number): string {
  const s = Math.max(0, Math.floor(totalSeconds));
  const hrs = Math.floor(s / 3600);
  const mins = Math.floor((s % 3600) / 60);
  const secs = s % 60;
  if (hrs > 0) {
    return `${String(hrs).padStart(2, "0")}:${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  }
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

function playCompletionBeep() {
  try {
    const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const osc = ctx.createOscillator();
    osc.type = "sine";
    osc.frequency.setValueAtTime(880, ctx.currentTime);
    osc.connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + 0.35);
  } catch {
    // Ignore audio errors when autoplay is blocked
  }
}

function AnalogFocusClock({
  displaySeconds,
  progressRatio,
  isRunning,
  nowMs,
  large = false,
}: {
  displaySeconds: number;
  progressRatio: number;
  isRunning: boolean;
  nowMs: number;
  large?: boolean;
}) {
  const nowDate = new Date(nowMs);
  const wallHours = (nowDate.getHours() % 12) + nowDate.getMinutes() / 60;
  const wallMinutes = nowDate.getMinutes() + nowDate.getSeconds() / 60;
  const timerSeconds = displaySeconds % 60;

  const hourAngle = wallHours * 30;
  const minuteAngle = wallMinutes * 6;
  const secondAngle = timerSeconds * 6;

  const radius = 92;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference * (1 - Math.min(1, Math.max(0, progressRatio)));

  return (
    <div className="relative flex items-center justify-center">
      <svg
        viewBox="0 0 220 220"
        className={`${large ? "w-72 h-72 md:w-80 md:h-80" : "w-56 h-56"} drop-shadow-[0_0_24px_rgba(139,92,246,0.35)]`}
      >
        <defs>
          <radialGradient id="clockFace" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#1e1930" />
            <stop offset="100%" stopColor="#0d0b16" />
          </radialGradient>
        </defs>

        <circle cx="110" cy="110" r="102" fill="url(#clockFace)" stroke="rgba(255,255,255,0.1)" strokeWidth="2" />
        <circle cx="110" cy="110" r={radius} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="6" />
        <circle
          cx="110"
          cy="110"
          r={radius}
          fill="none"
          stroke="#8b5cf6"
          strokeWidth="6"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          transform="rotate(-90 110 110)"
          className="transition-all duration-300"
        />

        {Array.from({ length: 12 }).map((_, i) => {
          const angle = i * 30;
          return (
            <line
              key={i}
              x1="110"
              y1="26"
              x2="110"
              y2={i % 3 === 0 ? "36" : "32"}
              stroke={i % 3 === 0 ? "#c4b5fd" : "rgba(255,255,255,0.35)"}
              strokeWidth={i % 3 === 0 ? "2.5" : "1.5"}
              strokeLinecap="round"
              transform={`rotate(${angle} 110 110)`}
            />
          );
        })}

        <line
          x1="110"
          y1="110"
          x2="110"
          y2="64"
          stroke="#e2e8f0"
          strokeWidth="4"
          strokeLinecap="round"
          transform={`rotate(${hourAngle} 110 110)`}
        />
        <line
          x1="110"
          y1="110"
          x2="110"
          y2="46"
          stroke="#a78bfa"
          strokeWidth="3"
          strokeLinecap="round"
          transform={`rotate(${minuteAngle} 110 110)`}
        />
        <line
          x1="110"
          y1="122"
          x2="110"
          y2="38"
          stroke={isRunning ? "#f59e0b" : "#64748b"}
          strokeWidth="2"
          strokeLinecap="round"
          transform={`rotate(${secondAngle} 110 110)`}
        />
        <circle cx="110" cy="110" r="5" fill="#f59e0b" />
      </svg>
    </div>
  );
}

export function FocusCenterPage() {
  const queryClient = useQueryClient();
  const stageRef = useRef<HTMLDivElement | null>(null);
  const ambientCtxRef = useRef<AudioContext | null>(null);

  const [mode, setMode] = useState<TimerType>("pomodoro");
  const [habitId, setHabitId] = useState("");
  const [goalId, setGoalId] = useState("");
  const [countdownMinutes, setCountdownMinutes] = useState(15);
  const [pomodoroMinutes, setPomodoroMinutes] = useState(25);
  const [presetName, setPresetName] = useState("");
  const [soundEnabled, setSoundEnabled] = useState(true);
  const [ambientOn, setAmbientOn] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [nowMs, setNowMs] = useState(() => Date.now());
  const [editingSessionId, setEditingSessionId] = useState<string | null>(null);
  const [sessionNotesDraft, setSessionNotesDraft] = useState("");
  const alertedSessionRef = useRef<string | null>(null);

  const { data: activeRes } = useQuery({
    queryKey: ["timer-active"],
    queryFn: () => apiRequest<TimerSession | null>("/timer/sessions/active/"),
  });

  const { data: historyRes } = useQuery({
    queryKey: ["timer-history"],
    queryFn: () => apiRequest<PaginatedData<TimerSession>>("/timer/sessions/"),
  });

  const { data: presetsRes } = useQuery({
    queryKey: ["timer-presets"],
    queryFn: () => apiRequest<PaginatedData<TimerPreset>>("/timer/presets/"),
  });

  const { data: focusStatsRes } = useQuery({
    queryKey: ["analytics-focus-time"],
    queryFn: () => apiRequest<{ total_seconds: number }>("/analytics/focus-time/"),
  });

  const { data: habitsRes } = useQuery({
    queryKey: ["habits", "active"],
    queryFn: () => habitsApi.listHabits("active"),
  });

  const { data: goalsRes } = useQuery({
    queryKey: ["goals"],
    queryFn: () => apiRequest<PaginatedData<{ id: string; name: string }>>("/goals/"),
  });

  const active = activeRes?.data ?? null;

  const toggleFullscreen = async () => {
    const next = !isFullscreen;
    setIsFullscreen(next);
    try {
      if (next && stageRef.current?.requestFullscreen && !document.fullscreenElement) {
        await stageRef.current.requestFullscreen();
      } else if (!next && document.fullscreenElement) {
        await document.exitFullscreen();
      }
    } catch {
      // CSS fullscreen overlay handles environments where requestFullscreen is blocked
    }
  };

  useEffect(() => {
    const onFsChange = () => {
      if (!document.fullscreenElement) setIsFullscreen(false);
    };
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (e.key === "Escape") setIsFullscreen(false);
      if (e.key.toLowerCase() === "f") {
        e.preventDefault();
        void toggleFullscreen();
      }
    };
    document.addEventListener("fullscreenchange", onFsChange);
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("fullscreenchange", onFsChange);
      window.removeEventListener("keydown", onKeyDown);
    };
  });

  useEffect(() => {
    if (!ambientOn) {
      if (ambientCtxRef.current) {
        void ambientCtxRef.current.close();
        ambientCtxRef.current = null;
      }
      return;
    }
    try {
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      const bufferSize = ctx.sampleRate * 2;
      const buffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
      const data = buffer.getChannelData(0);
      let lastOut = 0;
      for (let i = 0; i < bufferSize; i++) {
        const white = Math.random() * 2 - 1;
        data[i] = (lastOut + 0.02 * white) / 1.02;
        lastOut = data[i];
        data[i] *= 0.25;
      }
      const source = ctx.createBufferSource();
      source.buffer = buffer;
      source.loop = true;
      source.connect(ctx.destination);
      source.start();
      ambientCtxRef.current = ctx;
    } catch {
      setAmbientOn(false);
    }
    return () => {
      if (ambientCtxRef.current) {
        void ambientCtxRef.current.close();
        ambientCtxRef.current = null;
      }
    };
  }, [ambientOn]);

  useEffect(() => {
    const id = window.setInterval(() => setNowMs(Date.now()), 250);
    const onVisibility = () => {
      setNowMs(Date.now());
      if (document.visibilityState === "visible" && active?.status === "running") {
        queryClient.invalidateQueries({ queryKey: ["timer-active"] });
      }
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      window.clearInterval(id);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [active?.status, queryClient]);

  const elapsedSeconds = useMemo(() => {
    if (!active) return 0;
    if (active.status === "running" && active.current_segment_started_at) {
      const segStart = Date.parse(active.current_segment_started_at);
      return active.accumulated_seconds + Math.max(0, Math.floor((nowMs - segStart) / 1000));
    }
    return active.accumulated_seconds;
  }, [active, nowMs]);

  const plannedTotal = useMemo(() => {
    if (!active) {
      return mode === "pomodoro" ? pomodoroMinutes * 60 : mode === "countdown" ? countdownMinutes * 60 : 3600;
    }
    return active.planned_duration_seconds ?? 1500;
  }, [active, mode, pomodoroMinutes, countdownMinutes]);

  const displaySeconds = useMemo(() => {
    if (!active) {
      if (mode === "pomodoro") return pomodoroMinutes * 60;
      if (mode === "countdown") return countdownMinutes * 60;
      return 0;
    }
    if (active.timer_type === "stopwatch") return elapsedSeconds;
    return Math.max(0, plannedTotal - elapsedSeconds);
  }, [active, elapsedSeconds, mode, pomodoroMinutes, countdownMinutes, plannedTotal]);

  const progressRatio = useMemo(() => {
    if (!active) return 1;
    if (active.timer_type === "stopwatch") return (elapsedSeconds % 60) / 60;
    return plannedTotal > 0 ? displaySeconds / plannedTotal : 0;
  }, [active, elapsedSeconds, displaySeconds, plannedTotal]);

  useEffect(() => {
    if (
      active &&
      active.status === "running" &&
      active.timer_type !== "stopwatch" &&
      displaySeconds === 0 &&
      alertedSessionRef.current !== active.id
    ) {
      alertedSessionRef.current = active.id;
      if (soundEnabled) playCompletionBeep();
      if ("Notification" in window && Notification.permission === "granted") {
        new Notification("HabitFlow Timer Complete", { body: `${active.timer_type} session target reached!` });
      }
    }
  }, [active, displaySeconds, soundEnabled]);

  const invalidateAll = () => {
    queryClient.invalidateQueries({ queryKey: ["timer-active"] });
    queryClient.invalidateQueries({ queryKey: ["timer-history"] });
    queryClient.invalidateQueries({ queryKey: ["timer-presets"] });
    queryClient.invalidateQueries({ queryKey: ["analytics-focus-time"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    queryClient.invalidateQueries({ queryKey: ["habits"] });
  };

  const startMutation = useMutation({
    mutationFn: () =>
      apiRequest<TimerSession>("/timer/sessions/", {
        method: "POST",
        body: JSON.stringify({
          timer_type: mode,
          habit_id: habitId || null,
          goal_id: goalId || null,
          planned_duration_seconds:
            mode === "pomodoro"
              ? pomodoroMinutes * 60
              : mode === "countdown"
                ? countdownMinutes * 60
                : null,
        }),
      }),
    onSuccess: invalidateAll,
  });

  const actionMutation = useMutation({
    mutationFn: ({ id, action }: { id: string; action: "pause" | "resume" | "complete" | "cancel" | "lap" }) =>
      apiRequest<TimerSession>(`/timer/sessions/${id}/${action}/`, { method: "POST" }),
    onSuccess: invalidateAll,
  });

  const savePresetMutation = useMutation({
    mutationFn: () =>
      apiRequest("/timer/presets/", {
        method: "POST",
        body: JSON.stringify({
          name: presetName,
          timer_type: mode,
          focus_seconds: mode === "pomodoro" ? pomodoroMinutes * 60 : null,
          countdown_seconds: mode === "countdown" ? countdownMinutes * 60 : null,
        }),
      }),
    onSuccess: () => {
      setPresetName("");
      invalidateAll();
    },
  });

  const deletePresetMutation = useMutation({
    mutationFn: (id: string) => apiRequest(`/timer/presets/${id}/`, { method: "DELETE" }),
    onSuccess: invalidateAll,
  });

  const updateSessionNotesMutation = useMutation({
    mutationFn: ({ id, notes }: { id: string; notes: string }) =>
      apiRequest<TimerSession>(`/timer/sessions/${id}/`, {
        method: "PATCH",
        body: JSON.stringify({ notes }),
      }),
    onSuccess: () => {
      setEditingSessionId(null);
      setSessionNotesDraft("");
      invalidateAll();
    },
  });

  const deleteSessionMutation = useMutation({
    mutationFn: (id: string) => apiRequest(`/timer/sessions/${id}/`, { method: "DELETE" }),
    onSuccess: invalidateAll,
  });

  const totalFocusHours = Math.round(((focusStatsRes?.data.total_seconds ?? 0) / 3600) * 100) / 100;
  const focusColorBoxClass =
    totalFocusHours > 10
      ? "border-emerald-400/50 bg-emerald-500/15 text-emerald-300"
      : totalFocusHours >= 5
        ? "border-amber-400/50 bg-amber-500/15 text-amber-300"
        : "border-sky-400/50 bg-sky-500/15 text-sky-300";

  const habits = habitsRes?.data.results ?? [];
  const goals = goalsRes?.data.results ?? [];
  const history = historyRes?.data.results ?? [];
  const presets = presetsRes?.data.results ?? [];

  return (
    <AppLayout>
      <div className="max-w-4xl mx-auto space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Focus Center</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Analog &amp; Digital clock with fullscreen mode (Press F) and ambient study noise.
            </p>
          </div>
          <div className="flex items-center gap-3 flex-wrap">
            <div className={`rounded-xl border px-3 py-1.5 text-xs font-semibold ${focusColorBoxClass}`}>
              30d Focus: {totalFocusHours} hrs
            </div>
            <button
              type="button"
              onClick={() => setAmbientOn((v) => !v)}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-medium ${
                ambientOn
                  ? "border-violet-400 bg-violet-600/20 text-violet-300"
                  : "border-slate-300 dark:border-white/15"
              }`}
            >
              <Radio className="w-3.5 h-3.5" /> {ambientOn ? "Ambient On" : "Calm Noise"}
            </button>
            <label className="flex items-center gap-1.5 text-xs text-slate-600 dark:text-slate-300">
              <input type="checkbox" checked={soundEnabled} onChange={(e) => setSoundEnabled(e.target.checked)} />
              <Volume2 className="w-4 h-4" /> Alert
            </label>
          </div>
        </div>

        {/* Immersive Analog + Digital Focus Stage (Supports Fullscreen Maximize) */}
        <div
          ref={stageRef}
          className={`relative border border-white/15 analog-clock-texture text-white shadow-xl space-y-6 ${
            isFullscreen
              ? "fixed inset-0 z-50 flex flex-col justify-center p-8 overflow-y-auto"
              : "rounded-3xl p-8"
          }`}
        >
          <button
            type="button"
            onClick={() => void toggleFullscreen()}
            title={isFullscreen ? "Exit Fullscreen (Esc / F)" : "Maximize Fullscreen (F)"}
            className="absolute top-5 right-5 inline-flex items-center gap-1.5 rounded-xl border border-white/20 bg-black/30 hover:bg-white/10 px-3 py-1.5 text-xs font-medium text-slate-200"
          >
            {isFullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
            {isFullscreen ? "Exit Fullscreen" : "Maximize"}
          </button>

          {!active && (
            <div className="flex justify-center gap-2 pt-4">
              {(["pomodoro", "stopwatch", "countdown"] as TimerType[]).map((t) => (
                <button
                  key={t}
                  onClick={() => setMode(t)}
                  className={`px-4 py-1.5 rounded-xl text-sm font-semibold capitalize transition-all ${
                    mode === t
                      ? "bg-violet-600 text-white shadow-md shadow-violet-600/40"
                      : "border border-white/15 text-slate-300 hover:bg-white/5"
                  }`}
                >
                  {t}
                </button>
              ))}
            </div>
          )}

          <div className="flex flex-col md:flex-row items-center justify-center gap-8 py-4">
            <AnalogFocusClock
              displaySeconds={displaySeconds}
              progressRatio={progressRatio}
              isRunning={active?.status === "running"}
              nowMs={nowMs}
              large={isFullscreen}
            />

            <div className="text-center md:text-left space-y-2">
              <p className="text-xs uppercase tracking-[0.2em] text-violet-300">
                {active ? `${active.timer_type} · ${active.status}` : `${mode} ready`}
              </p>
              <div className={`${isFullscreen ? "text-7xl md:text-8xl" : "text-6xl md:text-7xl"} font-mono font-bold tracking-wider text-white drop-shadow`}>
                {formatClock(displaySeconds)}
              </div>
              <p className="text-xs text-slate-400">
                Local time: {new Date(nowMs).toLocaleTimeString()}
                {active?.habit_name ? ` · Daily Target: ${active.habit_name}` : ""}
                {active?.goal_name ? ` · Goal: ${active.goal_name}` : ""}
              </p>
            </div>
          </div>

          {!active ? (
            <div className="max-w-md mx-auto w-full space-y-3 text-left">
              {presets.length > 0 && (
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">Apply saved preset</label>
                  <div className="flex flex-wrap gap-1.5">
                    {presets.map((p) => (
                      <div
                        key={p.id}
                        className="inline-flex items-center gap-1 rounded-lg border border-white/15 px-2.5 py-1 text-xs text-slate-200 hover:bg-white/10"
                      >
                        <button
                          type="button"
                          onClick={() => {
                            setMode(p.timer_type);
                            if (p.focus_seconds) setPomodoroMinutes(Math.round(p.focus_seconds / 60));
                            if (p.countdown_seconds) setCountdownMinutes(Math.round(p.countdown_seconds / 60));
                          }}
                        >
                          {p.name}
                        </button>
                        <button
                          type="button"
                          aria-label={`Delete preset ${p.name}`}
                          onClick={() => deletePresetMutation.mutate(p.id)}
                          className="text-slate-400 hover:text-rose-400"
                        >
                          <Trash2 className="w-3 h-3" />
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {mode === "pomodoro" && (
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">Focus minutes</label>
                  <input
                    type="number"
                    min={1}
                    max={180}
                    value={pomodoroMinutes}
                    onChange={(e) => setPomodoroMinutes(Number(e.target.value))}
                    className="w-full rounded-xl border border-white/15 bg-black/30 px-3 py-2 text-sm text-white"
                  />
                </div>
              )}
              {mode === "countdown" && (
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">Countdown minutes</label>
                  <input
                    type="number"
                    min={1}
                    max={600}
                    value={countdownMinutes}
                    onChange={(e) => setCountdownMinutes(Number(e.target.value))}
                    className="w-full rounded-xl border border-white/15 bg-black/30 px-3 py-2 text-sm text-white"
                  />
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">Link daily target</label>
                  <select
                    value={habitId}
                    onChange={(e) => setHabitId(e.target.value)}
                    className="w-full rounded-xl border border-white/15 bg-[#191627] px-3 py-2 text-sm text-white"
                  >
                    <option value="">No linked target</option>
                    {habits.map((h) => (
                      <option key={h.id} value={h.id}>
                        {h.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">Link goal</label>
                  <select
                    value={goalId}
                    onChange={(e) => setGoalId(e.target.value)}
                    className="w-full rounded-xl border border-white/15 bg-[#191627] px-3 py-2 text-sm text-white"
                  >
                    <option value="">No linked goal</option>
                    {goals.map((g) => (
                      <option key={g.id} value={g.id}>
                        {g.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <button
                type="button"
                disabled={startMutation.isPending}
                onClick={() => startMutation.mutate()}
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 py-2.5 text-sm font-semibold text-white shadow-lg shadow-violet-600/30 hover:opacity-95 disabled:opacity-60"
              >
                <Play className="w-4 h-4" />
                {startMutation.isPending ? `Starting ${mode}...` : `Start ${mode}`}
              </button>

              {mode !== "stopwatch" && (
                <div className="flex gap-2 pt-1">
                  <input
                    value={presetName}
                    onChange={(e) => setPresetName(e.target.value)}
                    placeholder="Save duration as preset..."
                    className="flex-1 rounded-xl border border-white/15 bg-black/30 px-3 py-1.5 text-xs text-white"
                  />
                  <button
                    type="button"
                    onClick={() => presetName.trim() && savePresetMutation.mutate()}
                    className="inline-flex items-center gap-1 rounded-xl border border-white/15 px-3 py-1.5 text-xs text-slate-200 hover:bg-white/10"
                  >
                    <Bookmark className="w-3.5 h-3.5" /> Save
                  </button>
                </div>
              )}
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex justify-center flex-wrap gap-3">
                {active.status === "running" ? (
                  <button
                    type="button"
                    disabled={actionMutation.isPending}
                    onClick={() => actionMutation.mutate({ id: active.id, action: "pause" })}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-white/20 px-4 py-2 text-sm font-medium hover:bg-white/10 disabled:opacity-60"
                  >
                    <Pause className="w-4 h-4" /> Pause
                  </button>
                ) : (
                  <button
                    type="button"
                    disabled={actionMutation.isPending}
                    onClick={() => actionMutation.mutate({ id: active.id, action: "resume" })}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-violet-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-60"
                  >
                    <Play className="w-4 h-4" /> Resume
                  </button>
                )}

                {active.timer_type === "stopwatch" && active.status === "running" && (
                  <button
                    type="button"
                    disabled={actionMutation.isPending}
                    onClick={() => actionMutation.mutate({ id: active.id, action: "lap" })}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-white/20 px-4 py-2 text-sm font-medium hover:bg-white/10 disabled:opacity-60"
                  >
                    <Flag className="w-4 h-4" /> Lap
                  </button>
                )}

                <button
                  type="button"
                  disabled={actionMutation.isPending}
                  onClick={() => actionMutation.mutate({ id: active.id, action: "complete" })}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-60"
                >
                  <Check className="w-4 h-4" /> {actionMutation.isPending ? "Saving..." : "Complete"}
                </button>
                <button
                  type="button"
                  disabled={actionMutation.isPending}
                  onClick={() => actionMutation.mutate({ id: active.id, action: "cancel" })}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-rose-400/50 text-rose-300 px-4 py-2 text-sm font-medium disabled:opacity-60"
                >
                  <Square className="w-4 h-4" /> Cancel
                </button>
              </div>

              {active.laps.length > 0 && (
                <div className="max-w-xs mx-auto text-left text-xs border-t border-white/10 pt-3">
                  {active.laps.map((l) => (
                    <div key={l.lap} className="flex justify-between py-1">
                      <span>Lap {l.lap}</span>
                      <span className="font-mono">{formatClock(l.elapsed_seconds)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        <div className="surface-card p-5">
          <h2 className="font-semibold mb-3">Recent Focus Sessions</h2>
          {history.length === 0 ? (
            <p className="text-sm text-slate-500">No timer sessions recorded yet.</p>
          ) : (
            <ul className="divide-y divide-slate-100 dark:divide-white/5 text-sm">
              {history.slice(0, 10).map((s) => (
                <li key={s.id} className="py-2.5 space-y-1.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <span className="capitalize font-medium">
                        {s.timer_type} {s.habit_name ? `· ${s.habit_name}` : ""}
                        {s.goal_name ? ` · ${s.goal_name}` : ""}
                      </span>
                      <span className="ml-2 text-xs text-slate-400">
                        {s.started_at ? s.started_at.slice(0, 10) : ""}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-slate-500">
                        {formatClock(s.elapsed_seconds)} · {s.status}
                      </span>
                      <button
                        type="button"
                        title="Edit session notes"
                        onClick={() => {
                          setEditingSessionId(s.id);
                          setSessionNotesDraft(s.notes || "");
                        }}
                        className="rounded border border-slate-300 dark:border-white/15 p-1 text-slate-400 hover:text-violet-400"
                      >
                        <Pencil className="w-3 h-3" />
                      </button>
                      {s.status !== "running" && (
                        <button
                          type="button"
                          title="Delete session"
                          onClick={() => deleteSessionMutation.mutate(s.id)}
                          className="rounded border border-rose-500/30 p-1 text-rose-400 hover:bg-rose-500/10"
                        >
                          <Trash2 className="w-3 h-3" />
                        </button>
                      )}
                    </div>
                  </div>
                  {s.notes && editingSessionId !== s.id && (
                    <p className="text-xs text-slate-500 dark:text-slate-400">Note: {s.notes}</p>
                  )}
                  {editingSessionId === s.id && (
                    <div className="flex gap-2 pt-1">
                      <input
                        value={sessionNotesDraft}
                        onChange={(e) => setSessionNotesDraft(e.target.value)}
                        placeholder="Add focus session note..."
                        className="flex-1 rounded-lg border border-slate-300 dark:border-white/15 bg-transparent px-2.5 py-1 text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => updateSessionNotesMutation.mutate({ id: s.id, notes: sessionNotesDraft })}
                        className="rounded-lg bg-violet-600 px-3 py-1 text-xs font-medium text-white"
                      >
                        Save
                      </button>
                      <button
                        type="button"
                        onClick={() => setEditingSessionId(null)}
                        className="rounded-lg border border-slate-300 dark:border-white/15 px-2.5 py-1 text-xs"
                      >
                        Cancel
                      </button>
                    </div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </AppLayout>
  );
}
