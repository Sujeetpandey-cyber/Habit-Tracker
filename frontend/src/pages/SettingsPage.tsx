import { useState } from "react";
import { Link } from "react-router-dom";
import { ApiClientError } from "../api/client";
import { AppLayout } from "../layouts/AppLayout";
import { authApi } from "../features/auth/api";
import { useAuth } from "../features/auth/AuthContext";
import { ThemePreference } from "../features/auth/types";

export function SettingsPage() {
  const { user, refreshProfile, logout } = useAuth();
  const [firstName, setFirstName] = useState(user?.first_name ?? "");
  const [lastName, setLastName] = useState(user?.last_name ?? "");
  const [timezone, setTimezone] = useState(user?.timezone ?? "UTC");
  const [theme, setTheme] = useState<ThemePreference>(user?.theme ?? "system");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [deletePassword, setDeletePassword] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatusMsg(null);
    setErrorMsg(null);
    try {
      await authApi.updateProfile({ first_name: firstName, last_name: lastName, timezone, theme });
      await refreshProfile();
      setStatusMsg("Profile and preferences saved.");
    } catch (err) {
      setErrorMsg(err instanceof ApiClientError ? err.message : "Failed to save profile.");
    }
  };

  const handleAvatarChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setErrorMsg(null);
    try {
      await authApi.uploadAvatar(file);
      await refreshProfile();
      setStatusMsg("Avatar uploaded.");
    } catch (err) {
      setErrorMsg(err instanceof ApiClientError ? err.message : "Avatar upload failed.");
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatusMsg(null);
    setErrorMsg(null);
    try {
      await authApi.changePassword({ current_password: currentPassword, new_password: newPassword });
      setCurrentPassword("");
      setNewPassword("");
      setStatusMsg("Password updated.");
    } catch (err) {
      setErrorMsg(err instanceof ApiClientError ? err.message : "Unable to change password.");
    }
  };

  const handleExport = async () => {
    const res = await authApi.exportAccountData();
    const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "habitflow-account-export.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDeleteAccount = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    try {
      await authApi.deleteAccount(deletePassword);
      await logout();
    } catch (err) {
      setErrorMsg(err instanceof ApiClientError ? err.message : "Account deletion failed.");
    }
  };

  return (
    <AppLayout>
      <div className="max-w-2xl space-y-6">
        <h1 className="text-2xl font-bold">Profile &amp; Settings</h1>

        {statusMsg && (
          <div className="rounded-lg bg-emerald-50 dark:bg-emerald-950/40 p-3 text-sm text-emerald-700 dark:text-emerald-300">
            {statusMsg}
          </div>
        )}
        {errorMsg && (
          <div className="rounded-lg bg-red-50 dark:bg-red-950/40 p-3 text-sm text-red-600 dark:text-red-300">
            {errorMsg}
          </div>
        )}

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            {user?.avatar_url ? (
              <img src={user.avatar_url} alt="Avatar" className="w-14 h-14 rounded-full object-cover" />
            ) : (
              <div className="w-14 h-14 rounded-full bg-brand-50 text-brand-700 flex items-center justify-center font-bold text-lg">
                {(user?.first_name?.[0] ?? user?.email?.[0] ?? "U").toUpperCase()}
              </div>
            )}
            <div>
              <p className="font-semibold text-sm">{user?.email}</p>
              <p className="text-xs text-slate-500">
                {user?.email_verified ? "Verified account" : "Email not verified"}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <label className="cursor-pointer rounded-lg border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-xs font-medium">
              Upload Avatar
              <input type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={handleAvatarChange} />
            </label>
            {user?.avatar_url && (
              <button
                type="button"
                onClick={async () => {
                  await authApi.deleteAvatar();
                  await refreshProfile();
                }}
                className="rounded-lg border border-rose-300 text-rose-600 px-3 py-1.5 text-xs"
              >
                Remove
              </button>
            )}
          </div>
        </div>

        <form
          onSubmit={handleSaveProfile}
          className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">First name</label>
              <input
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Last name</label>
              <input
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Time zone (IANA)</label>
              <input
                value={timezone}
                onChange={(e) => setTimezone(e.target.value)}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Theme</label>
              <select
                value={theme}
                onChange={(e) => setTheme(e.target.value as ThemePreference)}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
              >
                <option value="system">System</option>
                <option value="light">Light</option>
                <option value="dark">Dark</option>
              </select>
            </div>
          </div>

          <div className="flex items-center justify-between pt-2">
            <button type="submit" className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white">
              Save Changes
            </button>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={handleExport}
                className="rounded-lg border border-slate-300 dark:border-slate-700 px-4 py-2 text-sm font-medium"
              >
                Export Data
              </button>
              <button
                type="button"
                onClick={logout}
                className="rounded-lg border border-slate-300 dark:border-slate-700 px-4 py-2 text-sm font-medium"
              >
                Sign Out
              </button>
            </div>
          </div>
        </form>

        <form
          onSubmit={handleChangePassword}
          className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-3"
        >
          <h2 className="font-semibold">Change Password</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <input
              type="password"
              required
              placeholder="Current password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
            <input
              type="password"
              required
              minLength={8}
              placeholder="New password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
          </div>
          <button type="submit" className="rounded-lg border border-slate-300 dark:border-slate-700 px-4 py-2 text-xs font-semibold">
            Update Password
          </button>
        </form>

        <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-semibold text-sm">Admin Access &amp; Login Monitoring</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              {user?.is_staff
                ? "Your account has Admin privileges enabled."
                : "Standard student account. Run `python manage.py make_admin <email>` for Admin Panel access."}
            </p>
          </div>
          {user?.is_staff && (
            <Link
              to="/admin-panel"
              className="rounded-lg bg-amber-500 hover:bg-amber-600 px-4 py-2 text-xs font-semibold text-white"
            >
              Open Admin Panel
            </Link>
          )}
        </div>

        <form
          onSubmit={handleDeleteAccount}
          className="rounded-xl border border-rose-200 dark:border-rose-900/60 bg-white dark:bg-slate-900 p-6 space-y-3"
        >
          <h2 className="font-semibold text-rose-600">Danger Zone: Delete Account</h2>
          <div className="flex gap-3">
            <input
              type="password"
              required
              placeholder="Confirm password to delete"
              value={deletePassword}
              onChange={(e) => setDeletePassword(e.target.value)}
              className="flex-1 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
            <button type="submit" className="rounded-lg bg-rose-600 px-4 py-2 text-xs font-semibold text-white">
              Delete Account
            </button>
          </div>
        </form>
      </div>
    </AppLayout>
  );
}
