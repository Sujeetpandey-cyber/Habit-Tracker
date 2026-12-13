import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { LogOut, ShieldCheck, UserCheck, UserX } from "lucide-react";
import { apiRequest } from "../api/client";
import { AppLayout } from "../layouts/AppLayout";

interface AdminUserRow {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  is_active: boolean;
  is_staff: boolean;
  email_verified: boolean;
  has_logged_in: boolean;
  last_login: string | null;
  date_joined: string;
  active_sessions: number;
  habits_count: number;
  timer_sessions_count: number;
}

interface AdminUsersResponse {
  total_users: number;
  logged_in_users: number;
  never_logged_in_users: number;
  users: AdminUserRow[];
}

export function AdminPanelPage() {
  const queryClient = useQueryClient();
  const [filter, setFilter] = useState<"all" | "logged_in" | "never">("all");
  const [search, setSearch] = useState("");

  const { data, isLoading, isError } = useQuery({
    queryKey: ["admin-users", filter],
    queryFn: () =>
      apiRequest<AdminUsersResponse>(
        `/auth/admin/users/${filter === "all" ? "" : `?login_status=${filter}`}`,
      ),
  });

  const toggleActive = useMutation({
    mutationFn: (userId: string) => apiRequest(`/auth/admin/users/${userId}/toggle-active/`, { method: "POST" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
  });

  const toggleStaff = useMutation({
    mutationFn: (userId: string) => apiRequest(`/auth/admin/users/${userId}/toggle-staff/`, { method: "POST" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
  });

  const revokeSessions = useMutation({
    mutationFn: (userId: string) => apiRequest(`/auth/admin/users/${userId}/revoke-sessions/`, { method: "POST" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
  });

  const stats = data?.data;
  const users = (stats?.users ?? []).filter((u) =>
    `${u.email} ${u.first_name} ${u.last_name}`.toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <AppLayout>
      <div className="max-w-6xl mx-auto space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
              <ShieldCheck className="w-7 h-7 text-amber-500" /> Admin Panel
            </h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Monitor user login activity, active JWT sessions, and account access.
            </p>
          </div>
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by email or name..."
            className="rounded-xl border border-slate-300 dark:border-white/15 bg-transparent px-3 py-2 text-sm"
          />
        </div>

        {isError ? (
          <div className="surface-card p-6 text-sm text-rose-400">
            Admin access required (`is_staff=True`). Run `python manage.py make_admin &lt;email&gt;` to grant access.
          </div>
        ) : isLoading || !stats ? (
          <p className="text-sm text-slate-500">Loading user directory...</p>
        ) : (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="surface-card p-4">
                <p className="text-xs text-slate-500">Total Registered Users</p>
                <p className="text-2xl font-bold mt-1">{stats.total_users}</p>
              </div>
              <div className="surface-card p-4">
                <p className="text-xs text-emerald-500">Logged In (Active History)</p>
                <p className="text-2xl font-bold text-emerald-500 mt-1">{stats.logged_in_users}</p>
              </div>
              <div className="surface-card p-4">
                <p className="text-xs text-amber-500">Never Logged In</p>
                <p className="text-2xl font-bold text-amber-500 mt-1">{stats.never_logged_in_users}</p>
              </div>
            </div>

            <div className="flex gap-2">
              {(
                [
                  ["all", "All Users"],
                  ["logged_in", "Logged In"],
                  ["never", "Never Logged In"],
                ] as const
              ).map(([key, label]) => (
                <button
                  key={key}
                  onClick={() => setFilter(key)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-semibold ${
                    filter === key ? "bg-violet-600 text-white" : "surface-card"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            <div className="surface-card overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-slate-400 border-b border-slate-200 dark:border-white/10">
                  <tr>
                    <th className="p-3">User</th>
                    <th className="p-3">Login Status</th>
                    <th className="p-3">Last Login</th>
                    <th className="p-3">Active Sessions</th>
                    <th className="p-3">Targets / Focus</th>
                    <th className="p-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-white/5">
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td className="p-3">
                        <div className="font-medium">{u.email}</div>
                        <div className="text-xs text-slate-500">
                          {`${u.first_name} ${u.last_name}`.trim() || "No name"} {u.is_staff ? "· Admin" : ""}
                        </div>
                      </td>
                      <td className="p-3">
                        {u.has_logged_in ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 text-emerald-400 px-2.5 py-0.5 text-xs font-medium">
                            <UserCheck className="w-3 h-3" /> Logged In
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 text-amber-400 px-2.5 py-0.5 text-xs font-medium">
                            <UserX className="w-3 h-3" /> Never Logged In
                          </span>
                        )}
                      </td>
                      <td className="p-3 text-xs text-slate-400">
                        {u.last_login ? new Date(u.last_login).toLocaleString() : "—"}
                      </td>
                      <td className="p-3 text-xs">{u.active_sessions}</td>
                      <td className="p-3 text-xs">
                        {u.habits_count} targets · {u.timer_sessions_count} sessions
                      </td>
                      <td className="p-3 text-right space-x-2 whitespace-nowrap">
                        <button
                          onClick={() => toggleStaff.mutate(u.id)}
                          className="rounded-lg border border-amber-400/40 text-amber-400 px-2.5 py-1 text-xs font-medium"
                        >
                          {u.is_staff ? "Revoke Admin" : "Make Admin"}
                        </button>
                        <button
                          onClick={() => revokeSessions.mutate(u.id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-300 dark:border-white/15 px-2.5 py-1 text-xs"
                        >
                          <LogOut className="w-3 h-3" /> Revoke
                        </button>
                        <button
                          onClick={() => toggleActive.mutate(u.id)}
                          className={`rounded-lg px-2.5 py-1 text-xs font-semibold ${
                            u.is_active
                              ? "border border-rose-400/50 text-rose-400"
                              : "bg-emerald-600 text-white"
                          }`}
                        >
                          {u.is_active ? "Disable" : "Enable"}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>
    </AppLayout>
  );
}
