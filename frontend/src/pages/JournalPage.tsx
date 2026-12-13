import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Pencil, Trash2 } from "lucide-react";
import { ApiClientError, apiRequest } from "../api/client";
import { AppLayout } from "../layouts/AppLayout";
import { PaginatedData } from "../types/api";

interface JournalEntry {
  id: string;
  entry_date: string;
  title: string;
  content: string;
  mood: string;
  word_count: number;
}

const MAX_WORDS_PER_DAY = 600;
const MOODS = ["happy", "motivated", "neutral", "stressed", "tired", "sad"];

function countWords(text: string): number {
  return text
    .trim()
    .split(/\s+/)
    .filter(Boolean).length;
}

async function downloadAuthenticatedPdf(path: string, filename: string) {
  const token = sessionStorage.getItem("habitflow_access_token");
  const baseUrl = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";
  const resp = await fetch(`${baseUrl}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    credentials: "include",
  });
  if (!resp.ok) throw new Error("Export failed.");
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function JournalPage() {
  const queryClient = useQueryClient();
  const today = new Date().toISOString().slice(0, 10);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [entryDate, setEntryDate] = useState(today);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [mood, setMood] = useState("motivated");
  const [search, setSearch] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["journal", search],
    queryFn: () =>
      apiRequest<PaginatedData<JournalEntry>>(
        `/journal/${search ? `?search=${encodeURIComponent(search)}` : ""}`,
      ),
  });

  const entries = data?.data.results ?? [];

  const existingWordsOnDate = useMemo(
    () =>
      entries
        .filter((e) => e.entry_date === entryDate && e.id !== editingId)
        .reduce((sum, e) => sum + e.word_count, 0),
    [entries, entryDate, editingId],
  );
  const draftWords = countWords(content);
  const totalWordsForDate = existingWordsOnDate + draftWords;
  const overLimit = totalWordsForDate > MAX_WORDS_PER_DAY;

  const resetForm = () => {
    setEditingId(null);
    setEntryDate(today);
    setTitle("");
    setContent("");
    setMood("motivated");
    setErrorMsg(null);
  };

  const saveEntry = useMutation({
    mutationFn: () => {
      const payload = { entry_date: entryDate, title, content, mood };
      if (editingId) {
        return apiRequest<JournalEntry>(`/journal/${editingId}/`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
      }
      return apiRequest<JournalEntry>("/journal/", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    },
    onSuccess: () => {
      resetForm();
      queryClient.invalidateQueries({ queryKey: ["journal"] });
    },
    onError: (err) => {
      setErrorMsg(err instanceof ApiClientError ? err.message : "Could not save entry.");
    },
  });

  const deleteEntry = useMutation({
    mutationFn: (id: string) => apiRequest(`/journal/${id}/`, { method: "DELETE" }),
    onSuccess: (_, deletedId) => {
      if (editingId === deletedId) resetForm();
      queryClient.invalidateQueries({ queryKey: ["journal"] });
    },
  });

  const startEdit = (entry: JournalEntry) => {
    setEditingId(entry.id);
    setEntryDate(entry.entry_date);
    setTitle(entry.title);
    setContent(entry.content);
    setMood(entry.mood || "neutral");
    setErrorMsg(null);
  };

  return (
    <AppLayout>
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Student Journal &amp; Mood</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Write up to 600 words per day, edit entries by date, and export to PDF.
            </p>
          </div>
          <div className="flex gap-2">
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search journal..."
              className="rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-1.5 text-sm"
            />
            <button
              type="button"
              onClick={() => void downloadAuthenticatedPdf("/journal/export/", "habitflow-journal.pdf")}
              className="inline-flex items-center gap-1.5 rounded-xl bg-violet-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-violet-700"
            >
              <Download className="w-4 h-4" /> Export PDF
            </button>
          </div>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (!overLimit && content.trim()) saveEntry.mutate();
          }}
          className="surface-card p-5 space-y-3"
        >
          {editingId && (
            <div className="flex items-center justify-between text-xs text-violet-400">
              <span>Editing journal entry ({entryDate})</span>
              <button type="button" onClick={resetForm} className="underline">
                Cancel edit
              </button>
            </div>
          )}

          {errorMsg && (
            <div className="rounded-lg bg-rose-500/15 border border-rose-500/30 p-2.5 text-xs text-rose-400">
              {errorMsg}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Entry title (optional)"
              className="sm:col-span-2 rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-2 text-sm"
            />
            <input
              type="date"
              max={today}
              value={entryDate}
              onChange={(e) => setEntryDate(e.target.value)}
              className="rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-2 text-sm"
            />
          </div>

          <textarea
            required
            rows={5}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Write today's reflection, progress, and notes (max 600 words/day)..."
            className="w-full rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-2 text-sm"
          />

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex gap-1.5 flex-wrap">
              {MOODS.map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setMood(m)}
                  className={`px-2.5 py-1 rounded-full text-xs capitalize border ${
                    mood === m
                      ? "bg-violet-600 text-white border-violet-600"
                      : "border-slate-300 dark:border-white/15"
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>

            <div className="flex items-center gap-3">
              <span className={`text-xs font-medium ${overLimit ? "text-rose-500" : "text-slate-400"}`}>
                {totalWordsForDate} / {MAX_WORDS_PER_DAY} words ({entryDate})
              </span>
              <button
                type="submit"
                disabled={overLimit || saveEntry.isPending}
                className="rounded-xl bg-violet-600 px-4 py-2 text-sm font-semibold text-white hover:bg-violet-700 disabled:opacity-50"
              >
                {editingId ? "Update Entry" : "Save Reflection"}
              </button>
            </div>
          </div>
        </form>

        {isLoading ? (
          <p className="text-sm text-slate-500">Loading journal...</p>
        ) : entries.length === 0 ? (
          <p className="text-sm text-slate-500">No journal entries yet.</p>
        ) : (
          <div className="space-y-3">
            {entries.map((entry) => (
              <div key={entry.id} className="surface-card p-4 space-y-2">
                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span>
                    {entry.entry_date} · {entry.word_count} words ·{" "}
                    <span className="capitalize">{entry.mood || "neutral"}</span>
                  </span>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      title="Modify entry"
                      onClick={() => startEdit(entry)}
                      className="p-1 rounded hover:bg-white/10 text-slate-300"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      title="Delete entry"
                      onClick={() => deleteEntry.mutate(entry.id)}
                      className="p-1 rounded hover:bg-rose-500/15 text-rose-400"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
                {entry.title && <h2 className="font-semibold">{entry.title}</h2>}
                <p className="text-sm whitespace-pre-wrap">{entry.content}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
