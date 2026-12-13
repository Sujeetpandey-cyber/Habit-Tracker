import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Sparkles } from "lucide-react";
import { apiRequest } from "../api/client";
import { AppLayout } from "../layouts/AppLayout";
import { PaginatedData } from "../types/api";

interface AIRecommendation {
  id: string;
  recommendation_type: string;
  recommendation_text: string;
  status: string;
  created_at: string;
}

export function AICoachPage() {
  const queryClient = useQueryClient();

  const { data: consentRes } = useQuery({
    queryKey: ["ai-consent"],
    queryFn: () => apiRequest<{ consented: boolean }>("/ai-coach/consent/"),
  });

  const { data: recsRes } = useQuery({
    queryKey: ["ai-recs"],
    queryFn: () => apiRequest<PaginatedData<AIRecommendation>>("/ai-coach/recommendations/"),
  });

  const toggleConsent = useMutation({
    mutationFn: (consented: boolean) =>
      apiRequest("/ai-coach/consent/", { method: "POST", body: JSON.stringify({ consented }) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["ai-consent"] }),
  });

  const generate = useMutation({
    mutationFn: () => apiRequest("/ai-coach/generate/", { method: "POST" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["ai-recs"] }),
  });

  const consented = consentRes?.data.consented ?? false;
  const recs = recsRes?.data.results ?? [];

  return (
    <AppLayout>
      <div className="max-w-3xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold">AI Personal Habit Coach</h1>
            <p className="text-sm text-slate-500">Advisory productivity insights with explicit opt-in consent.</p>
          </div>
          {consented && (
            <button
              onClick={() => generate.mutate()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
            >
              <Sparkles className="w-4 h-4" /> Analyze My Week
            </button>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 flex items-center justify-between">
          <div>
            <p className="font-semibold text-sm">Data Analysis Consent</p>
            <p className="text-xs text-slate-500">
              Allow HabitFlow to analyze summarized habit completion rates for advisory suggestions.
            </p>
          </div>
          <button
            onClick={() => toggleConsent.mutate(!consented)}
            className={`rounded-lg px-4 py-2 text-xs font-semibold ${
              consented
                ? "bg-emerald-600 text-white"
                : "border border-slate-300 dark:border-slate-700"
            }`}
          >
            {consented ? "Enabled" : "Enable Opt-In"}
          </button>
        </div>

        <div className="space-y-3">
          {recs.map((rec) => (
            <div
              key={rec.id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4"
            >
              <p className="text-sm">{rec.recommendation_text}</p>
              <p className="mt-2 text-xs text-slate-400">{new Date(rec.created_at).toLocaleString()}</p>
            </div>
          ))}
        </div>
      </div>
    </AppLayout>
  );
}
