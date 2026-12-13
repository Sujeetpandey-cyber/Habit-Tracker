import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Award, Gift, Send, Trophy, Users } from "lucide-react";
import { apiRequest } from "../api/client";
import { AppLayout } from "../layouts/AppLayout";
import { habitsApi } from "../features/habits/api";
import { PaginatedData } from "../types/api";

interface GamificationData {
  total_xp: number;
  spent_xp: number;
  available_xp: number;
  level: number;
  level_title: string;
  unlocked_achievements: Array<{
    achievement__code: string;
    achievement__name: string;
    achievement__description: string;
    achievement__xp_reward: number;
  }>;
  all_achievements: Array<{
    code: string;
    name: string;
    description: string;
    xp_reward: number;
  }>;
}

interface PersonalReward {
  id: string;
  title: string;
  description: string;
  xp_cost: number;
  redeemed_at: string | null;
}

interface ChallengeItem {
  id: string;
  name: string;
  challenge_type: string;
  start_date: string;
  end_date: string;
  target_value: number;
}

interface LeaderboardRow {
  user_id: string;
  display_name: string;
  progress: number;
  status: string;
}

interface AccountabilityGroupItem {
  id: string;
  name: string;
  invite_code: string;
}

interface EncouragementItem {
  id: string;
  sender_name: string;
  message: string;
  created_at: string;
}

export function ChallengesPage() {
  const queryClient = useQueryClient();
  const [challengeName, setChallengeName] = useState("");
  const [selectedChallengeId, setSelectedChallengeId] = useState<string | null>(null);
  const [groupName, setGroupName] = useState("");
  const [inviteCode, setInviteCode] = useState("");
  const [selectedGroupId, setSelectedGroupId] = useState<string | null>(null);
  const [encouragementText, setEncouragementText] = useState("");
  const [rewardTitle, setRewardTitle] = useState("");
  const [rewardCost, setRewardCost] = useState(100);

  const { data, isLoading } = useQuery({
    queryKey: ["gamification"],
    queryFn: () => apiRequest<GamificationData>("/gamification/"),
  });

  const { data: rewardsRes } = useQuery({
    queryKey: ["personal-rewards"],
    queryFn: () => apiRequest<PaginatedData<PersonalReward>>("/gamification/rewards/"),
  });

  const { data: challengesRes } = useQuery({
    queryKey: ["challenges"],
    queryFn: () => apiRequest<PaginatedData<ChallengeItem>>("/challenges/"),
  });

  const { data: leaderboardRes } = useQuery({
    queryKey: ["challenge-leaderboard", selectedChallengeId],
    queryFn: () =>
      apiRequest<{ challenge_id: string; leaderboard: LeaderboardRow[] }>(
        `/challenges/${selectedChallengeId}/leaderboard/`,
      ),
    enabled: Boolean(selectedChallengeId),
  });

  const { data: groupsRes } = useQuery({
    queryKey: ["accountability-groups"],
    queryFn: () => apiRequest<PaginatedData<AccountabilityGroupItem>>("/accountability-groups/"),
  });

  const { data: habitsRes } = useQuery({
    queryKey: ["habits", "active"],
    queryFn: () => habitsApi.listHabits("active"),
  });

  const { data: encouragementsRes } = useQuery({
    queryKey: ["group-encouragements", selectedGroupId],
    queryFn: () => apiRequest<EncouragementItem[]>(`/accountability-groups/${selectedGroupId}/encouragements/`),
    enabled: Boolean(selectedGroupId),
  });

  const createReward = useMutation({
    mutationFn: () =>
      apiRequest("/gamification/rewards/", {
        method: "POST",
        body: JSON.stringify({ title: rewardTitle, xp_cost: rewardCost }),
      }),
    onSuccess: () => {
      setRewardTitle("");
      queryClient.invalidateQueries({ queryKey: ["personal-rewards"] });
    },
  });

  const redeemReward = useMutation({
    mutationFn: (id: string) => apiRequest(`/gamification/rewards/${id}/redeem/`, { method: "POST" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["personal-rewards"] });
      queryClient.invalidateQueries({ queryKey: ["gamification"] });
    },
  });

  const createChallenge = useMutation({
    mutationFn: () => {
      const today = new Date().toISOString().slice(0, 10);
      const end = new Date(Date.now() + 7 * 86400_000).toISOString().slice(0, 10);
      return apiRequest("/challenges/", {
        method: "POST",
        body: JSON.stringify({
          name: challengeName,
          challenge_type: "weekly",
          start_date: today,
          end_date: end,
          target_value: 7,
          is_public: true,
        }),
      });
    },
    onSuccess: () => {
      setChallengeName("");
      queryClient.invalidateQueries({ queryKey: ["challenges"] });
    },
  });

  const joinChallenge = useMutation({
    mutationFn: (id: string) => apiRequest(`/challenges/${id}/join/`, { method: "POST" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["challenges"] }),
  });

  const incrementChallenge = useMutation({
    mutationFn: (id: string) =>
      apiRequest(`/challenges/${id}/progress/`, { method: "POST", body: JSON.stringify({ increment: 1 }) }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["challenge-leaderboard"] });
      queryClient.invalidateQueries({ queryKey: ["gamification"] });
    },
  });

  const createGroup = useMutation({
    mutationFn: () =>
      apiRequest("/accountability-groups/", {
        method: "POST",
        body: JSON.stringify({ name: groupName }),
      }),
    onSuccess: () => {
      setGroupName("");
      queryClient.invalidateQueries({ queryKey: ["accountability-groups"] });
    },
  });

  const joinGroup = useMutation({
    mutationFn: () =>
      apiRequest("/accountability-groups/join_by_code/", {
        method: "POST",
        body: JSON.stringify({ invite_code: inviteCode }),
      }),
    onSuccess: () => {
      setInviteCode("");
      queryClient.invalidateQueries({ queryKey: ["accountability-groups"] });
    },
  });

  const shareHabit = useMutation({
    mutationFn: ({ groupId, habitId }: { groupId: string; habitId: string }) =>
      apiRequest(`/accountability-groups/${groupId}/share-habits/`, {
        method: "POST",
        body: JSON.stringify({ habit_ids: [habitId] }),
      }),
  });

  const sendEncouragement = useMutation({
    mutationFn: () =>
      apiRequest(`/accountability-groups/${selectedGroupId}/encouragements/`, {
        method: "POST",
        body: JSON.stringify({ message: encouragementText }),
      }),
    onSuccess: () => {
      setEncouragementText("");
      queryClient.invalidateQueries({ queryKey: ["group-encouragements", selectedGroupId] });
    },
  });

  const g = data?.data;
  const unlockedCodes = new Set((g?.unlocked_achievements ?? []).map((a) => a.achievement__code));
  const rewards = rewardsRes?.data.results ?? [];
  const challenges = challengesRes?.data.results ?? [];
  const groups = groupsRes?.data.results ?? [];
  const habits = habitsRes?.data.results ?? [];

  return (
    <AppLayout>
      <div className="max-w-5xl space-y-6">
        <h1 className="text-2xl font-bold">Challenges, Rewards &amp; Achievements</h1>

        {isLoading || !g ? (
          <p className="text-sm text-slate-500">Loading achievements...</p>
        ) : (
          <>
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 flex flex-wrap items-center justify-between gap-4">
              <div>
                <p className="text-xs text-slate-500 uppercase">Level {g.level}</p>
                <h2 className="text-xl font-bold">{g.level_title}</h2>
              </div>
              <div className="flex items-center gap-6">
                <div className="text-right">
                  <p className="text-xs text-slate-500">Available XP</p>
                  <p className="font-bold text-emerald-600">{g.available_xp} XP</p>
                </div>
                <div className="flex items-center gap-2 text-brand-600 font-bold text-xl">
                  <Trophy className="w-6 h-6" />
                  {g.total_xp} XP
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {g.all_achievements.map((ach) => {
                const unlocked = unlockedCodes.has(ach.code);
                return (
                  <div
                    key={ach.code}
                    className={`rounded-xl border p-4 flex items-start gap-3 ${
                      unlocked
                        ? "border-emerald-300 bg-emerald-50/50 dark:bg-emerald-950/20"
                        : "border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 opacity-75"
                    }`}
                  >
                    <Award className={`w-5 h-5 mt-0.5 ${unlocked ? "text-emerald-600" : "text-slate-400"}`} />
                    <div>
                      <h3 className="font-semibold text-sm">{ach.name}</h3>
                      <p className="text-xs text-slate-500">{ach.description}</p>
                      <span className="inline-block mt-1 text-[11px] font-medium text-brand-600">
                        +{ach.xp_reward} XP
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </>
        )}

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <h2 className="font-semibold flex items-center gap-1.5">
            <Gift className="w-4 h-4 text-brand-600" /> Personal Rewards Shop
          </h2>
          <div className="flex flex-wrap gap-2">
            <input
              value={rewardTitle}
              onChange={(e) => setRewardTitle(e.target.value)}
              placeholder="Reward title (e.g., Movie Night)"
              className="flex-1 min-w-[180px] rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-1.5 text-sm"
            />
            <input
              type="number"
              min={10}
              value={rewardCost}
              onChange={(e) => setRewardCost(Number(e.target.value))}
              className="w-24 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-1.5 text-sm"
            />
            <button
              onClick={() => rewardTitle.trim() && createReward.mutate()}
              className="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white"
            >
              Add Reward
            </button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {rewards.map((rw) => (
              <div
                key={rw.id}
                className="rounded-lg border border-slate-100 dark:border-slate-800 px-3 py-2 flex items-center justify-between text-sm"
              >
                <div>
                  <p className="font-medium">{rw.title}</p>
                  <p className="text-xs text-slate-500">{rw.xp_cost} XP</p>
                </div>
                {rw.redeemed_at ? (
                  <span className="text-xs text-emerald-600 font-semibold">Redeemed</span>
                ) : (
                  <button
                    onClick={() => redeemReward.mutate(rw.id)}
                    className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white"
                  >
                    Redeem
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
            <h2 className="font-semibold">Weekly Challenges</h2>
            <div className="flex gap-2">
              <input
                value={challengeName}
                onChange={(e) => setChallengeName(e.target.value)}
                placeholder="New challenge name..."
                className="flex-1 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-1.5 text-sm"
              />
              <button
                onClick={() => challengeName.trim() && createChallenge.mutate()}
                className="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white"
              >
                Create
              </button>
            </div>
            <ul className="divide-y divide-slate-100 dark:divide-slate-800 text-sm">
              {challenges.map((c) => (
                <li key={c.id} className="py-2 flex items-center justify-between gap-2">
                  <div>
                    <p className="font-medium">{c.name}</p>
                    <p className="text-xs text-slate-500">Target: {c.target_value}</p>
                  </div>
                  <div className="flex gap-1.5">
                    <button
                      onClick={() => joinChallenge.mutate(c.id)}
                      className="rounded border border-slate-300 dark:border-slate-700 px-2 py-1 text-xs"
                    >
                      Join
                    </button>
                    <button
                      onClick={() => incrementChallenge.mutate(c.id)}
                      className="rounded bg-emerald-600 px-2 py-1 text-xs text-white"
                    >
                      +1
                    </button>
                    <button
                      onClick={() => setSelectedChallengeId(c.id)}
                      className="rounded border border-slate-300 dark:border-slate-700 px-2 py-1 text-xs"
                    >
                      Board
                    </button>
                  </div>
                </li>
              ))}
            </ul>
            {selectedChallengeId && leaderboardRes && (
              <div className="border-t border-slate-100 dark:border-slate-800 pt-2 text-xs space-y-1">
                <p className="font-semibold">Leaderboard</p>
                {leaderboardRes.data.leaderboard.map((row, i) => (
                  <div key={row.user_id} className="flex justify-between">
                    <span>
                      #{i + 1} {row.display_name}
                    </span>
                    <span>
                      {row.progress} ({row.status})
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
            <h2 className="font-semibold flex items-center gap-1.5">
              <Users className="w-4 h-4" /> Accountability Groups
            </h2>
            <div className="flex gap-2">
              <input
                value={groupName}
                onChange={(e) => setGroupName(e.target.value)}
                placeholder="Create group..."
                className="flex-1 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-1.5 text-sm"
              />
              <button
                onClick={() => groupName.trim() && createGroup.mutate()}
                className="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white"
              >
                Create
              </button>
            </div>
            <div className="flex gap-2">
              <input
                value={inviteCode}
                onChange={(e) => setInviteCode(e.target.value)}
                placeholder="Join with invite code..."
                className="flex-1 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-1.5 text-sm"
              />
              <button
                onClick={() => inviteCode.trim() && joinGroup.mutate()}
                className="rounded-lg border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-xs font-semibold"
              >
                Join
              </button>
            </div>
            <ul className="divide-y divide-slate-100 dark:divide-slate-800 text-sm">
              {groups.map((grp) => (
                <li key={grp.id} className="py-2 space-y-1">
                  <div className="flex justify-between items-center">
                    <button onClick={() => setSelectedGroupId(grp.id)} className="font-medium hover:text-brand-600">
                      {grp.name}
                    </button>
                    <code className="text-xs text-slate-500">Code: {grp.invite_code}</code>
                  </div>
                  {selectedGroupId === grp.id && habits.length > 0 && (
                    <select
                      onChange={(e) => e.target.value && shareHabit.mutate({ groupId: grp.id, habitId: e.target.value })}
                      className="w-full rounded border border-slate-300 dark:border-slate-700 bg-transparent px-2 py-1 text-xs"
                    >
                      <option value="">Share a habit with this group...</option>
                      {habits.map((h) => (
                        <option key={h.id} value={h.id}>
                          {h.name}
                        </option>
                      ))}
                    </select>
                  )}
                </li>
              ))}
            </ul>
            {selectedGroupId && (
              <div className="border-t border-slate-100 dark:border-slate-800 pt-2 space-y-2">
                <div className="flex gap-2">
                  <input
                    value={encouragementText}
                    onChange={(e) => setEncouragementText(e.target.value)}
                    placeholder="Send encouragement..."
                    className="flex-1 rounded border border-slate-300 dark:border-slate-700 bg-transparent px-2 py-1 text-xs"
                  />
                  <button
                    onClick={() => encouragementText.trim() && sendEncouragement.mutate()}
                    className="inline-flex items-center gap-1 rounded bg-brand-600 px-2.5 py-1 text-xs text-white"
                  >
                    <Send className="w-3 h-3" /> Send
                  </button>
                </div>
                <div className="space-y-1 text-xs text-slate-500">
                  {(encouragementsRes?.data ?? []).slice(0, 5).map((enc) => (
                    <p key={enc.id}>
                      <span className="font-semibold text-slate-700 dark:text-slate-300">{enc.sender_name}:</span>{" "}
                      {enc.message}
                    </p>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
