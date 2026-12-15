import { lazy, Suspense, useEffect, useState } from "react";
import { MutationCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { extractApiErrorMessage } from "./api/client";
import { AuthProvider } from "./features/auth/AuthContext";
import { ProtectedRoute } from "./features/auth/ProtectedRoute";
import { CalendarPage } from "./pages/CalendarPage";
import { DashboardPage } from "./pages/DashboardPage";
import { FocusCenterPage } from "./pages/FocusCenterPage";
import { ForgotPasswordPage } from "./pages/ForgotPasswordPage";
import { GoalsPage } from "./pages/GoalsPage";
import { HabitDetailsPage } from "./pages/HabitDetailsPage";
import { HabitsPage } from "./pages/HabitsPage";
import { JournalPage } from "./pages/JournalPage";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { RegisterPage } from "./pages/RegisterPage";
import { ResetPasswordPage } from "./pages/ResetPasswordPage";
import { SettingsPage } from "./pages/SettingsPage";
import { VerifyEmailPage } from "./pages/VerifyEmailPage";

const AdminPanelPage = lazy(() => import("./pages/AdminPanelPage").then((m) => ({ default: m.AdminPanelPage })));
const AnalyticsPage = lazy(() => import("./pages/AnalyticsPage").then((m) => ({ default: m.AnalyticsPage })));
const ChallengesPage = lazy(() => import("./pages/ChallengesPage").then((m) => ({ default: m.ChallengesPage })));
const AICoachPage = lazy(() => import("./pages/AICoachPage").then((m) => ({ default: m.AICoachPage })));

function notifyGlobalMutationError(message: string) {
  window.dispatchEvent(new CustomEvent("habitflow:toast-error", { detail: message }));
}

const queryClient = new QueryClient({
  mutationCache: new MutationCache({
    onError: (error) => {
      notifyGlobalMutationError(extractApiErrorMessage(error));
    },
  }),
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
    },
  },
});

export function App() {
  const [toastError, setToastError] = useState<string | null>(null);

  useEffect(() => {
    const onToast = (e: Event) => {
      const msg = (e as CustomEvent<string>).detail;
      setToastError(msg);
      window.setTimeout(() => setToastError((cur) => (cur === msg ? null : cur)), 5000);
    };
    window.addEventListener("habitflow:toast-error", onToast);
    return () => window.removeEventListener("habitflow:toast-error", onToast);
  }, []);

  return (
    <QueryClientProvider client={queryClient}>
      {toastError && (
        <div
          role="alert"
          className="fixed top-4 right-4 z-[100] max-w-sm rounded-xl border border-rose-500/40 bg-rose-950/95 text-rose-100 px-4 py-3 text-xs font-medium shadow-xl flex items-start gap-3"
        >
          <span className="flex-1">{toastError}</span>
          <button
            type="button"
            onClick={() => setToastError(null)}
            className="text-rose-300 hover:text-white font-bold"
          >
            ✕
          </button>
        </div>
      )}
      <AuthProvider>
        <BrowserRouter>
          <Suspense fallback={<div className="p-8 text-sm text-slate-500">Loading...</div>}>
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route path="/reset-password" element={<ResetPasswordPage />} />
              <Route path="/verify-email" element={<VerifyEmailPage />} />
              <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
              <Route path="/habits" element={<ProtectedRoute><HabitsPage /></ProtectedRoute>} />
              <Route path="/daily-targets" element={<ProtectedRoute><HabitsPage /></ProtectedRoute>} />
              <Route path="/habits/:id" element={<ProtectedRoute><HabitDetailsPage /></ProtectedRoute>} />
              <Route path="/calendar" element={<ProtectedRoute><CalendarPage /></ProtectedRoute>} />
              <Route path="/focus" element={<ProtectedRoute><FocusCenterPage /></ProtectedRoute>} />
              <Route path="/goals" element={<ProtectedRoute><GoalsPage /></ProtectedRoute>} />
              <Route path="/analytics" element={<ProtectedRoute><AnalyticsPage /></ProtectedRoute>} />
              <Route path="/journal" element={<ProtectedRoute><JournalPage /></ProtectedRoute>} />
              <Route path="/challenges" element={<ProtectedRoute><ChallengesPage /></ProtectedRoute>} />
              <Route path="/ai-coach" element={<ProtectedRoute><AICoachPage /></ProtectedRoute>} />
              <Route path="/notifications" element={<ProtectedRoute><NotificationsPage /></ProtectedRoute>} />
              <Route path="/admin-panel" element={<ProtectedRoute><AdminPanelPage /></ProtectedRoute>} />
              <Route path="/profile" element={<ProtectedRoute><SettingsPage /></ProtectedRoute>} />
              <Route path="/settings" element={<ProtectedRoute><SettingsPage /></ProtectedRoute>} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;
