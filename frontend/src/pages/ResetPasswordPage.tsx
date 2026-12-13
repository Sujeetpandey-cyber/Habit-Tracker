import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ApiClientError } from "../api/client";
import { authApi } from "../features/auth/api";

export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const uid = params.get("uid") ?? "";
  const token = params.get("token") ?? "";
  const [newPassword, setNewPassword] = useState("");
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await authApi.confirmPasswordReset({ uid, token, new_password: newPassword });
      setDone(true);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Unable to reset password.");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-8 shadow-sm space-y-4">
        <h1 className="text-2xl font-bold">Set a new password</h1>
        {done ? (
          <div className="space-y-3">
            <p className="text-sm text-emerald-600">Password updated successfully.</p>
            <Link
              to="/login"
              className="inline-block rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white"
            >
              Sign In
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && <p className="text-sm text-red-500">{error}</p>}
            <div>
              <label className="block text-sm font-medium mb-1">New password</label>
              <input
                type="password"
                minLength={8}
                required
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              className="w-full rounded-lg bg-brand-600 py-2.5 text-sm font-semibold text-white hover:bg-brand-700"
            >
              Update Password
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
