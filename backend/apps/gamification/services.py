from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import Achievement, PersonalReward, UserAchievement, UserGamificationProfile, XPEvent

LEVEL_TITLES = {
    1: "Beginner",
    2: "Consistent Learner",
    3: "Habit Builder",
    4: "Productivity Master",
    5: "Discipline Champion",
}


def compute_level(total_xp: int) -> int:
    if total_xp >= 2000:
        return 5
    if total_xp >= 1000:
        return 4
    if total_xp >= 450:
        return 3
    if total_xp >= 150:
        return 2
    return 1


@transaction.atomic
def award_xp_once(*, user, event_type: str, reference_id: str, xp_amount: int) -> bool:
    """Award XP idempotently once per (user, event_type, reference_id)."""
    try:
        with transaction.atomic():
            XPEvent.objects.create(
                user=user,
                event_type=event_type,
                reference_id=reference_id,
                xp_amount=xp_amount,
            )
    except IntegrityError:
        return False

    profile, _ = UserGamificationProfile.objects.select_for_update().get_or_create(user=user)
    profile.total_xp += xp_amount
    profile.level = compute_level(profile.total_xp)
    profile.save(update_fields=["total_xp", "level", "updated_at"])
    user._state.fields_cache["gamification"] = profile
    return True


@transaction.atomic
def unlock_achievement(*, user, code: str) -> UserAchievement | None:
    """Unlock an achievement once and award its XP reward."""
    achievement = Achievement.objects.filter(code=code).first()
    if not achievement:
        return None
    obj, created = UserAchievement.objects.get_or_create(user=user, achievement=achievement)
    if created:
        award_xp_once(
            user=user,
            event_type="achievement_unlock",
            reference_id=achievement.code,
            xp_amount=achievement.xp_reward,
        )
        return obj
    return None


def check_perfect_week_achievement(*, user, as_of_date) -> None:
    """Unlock perfect_week if all scheduled habits over the past 7 days were completed."""
    from apps.habits.models import Habit, HabitLog
    from apps.habits.services import get_active_schedule_for_date, is_habit_scheduled_for_date

    start_date = as_of_date - timedelta(days=6)
    habits = list(
        Habit.objects.filter(user=user, status=Habit.Status.ACTIVE, start_date__lte=start_date)
        .prefetch_related("schedules")
    )
    if not habits:
        return

    logs = HabitLog.objects.filter(
        user=user,
        habit__in=habits,
        log_date__gte=start_date,
        log_date__lte=as_of_date,
        status=HabitLog.Status.COMPLETED,
    )
    completed_pairs = {(log.habit_id, log.log_date) for log in logs}

    scheduled_total = 0
    for day_offset in range(7):
        day = start_date + timedelta(days=day_offset)
        for habit in habits:
            sched = get_active_schedule_for_date(habit, day)
            if is_habit_scheduled_for_date(habit, day, schedule=sched):
                scheduled_total += 1
                if (habit.id, day) not in completed_pairs:
                    return

    if scheduled_total > 0:
        unlock_achievement(user=user, code="perfect_week")


def handle_habit_completed_rewards(*, user, habit, log_date, streaks: dict | None = None) -> None:
    """Award XP and unlock streak/completion achievements for a completed habit log."""
    award_xp_once(
        user=user,
        event_type="habit_complete",
        reference_id=f"{habit.id}:{log_date.isoformat()}",
        xp_amount=10,
    )
    unlock_achievement(user=user, code="first_habit")
    if streaks:
        current = streaks.get("current_streak", 0)
        if current >= 7:
            unlock_achievement(user=user, code="streak_7")
        if current >= 30:
            unlock_achievement(user=user, code="streak_30")
    check_perfect_week_achievement(user=user, as_of_date=log_date)


def handle_timer_completed_rewards(*, user, session) -> None:
    """Award XP and check 100h focus badge when a focus timer completes."""
    if session.accumulated_seconds < 60:
        return
    award_xp_once(
        user=user,
        event_type="timer_complete",
        reference_id=str(session.id),
        xp_amount=15,
    )
    total_focus = (
        user.timer_sessions.filter(status="completed").aggregate(total=Sum("accumulated_seconds"))["total"]
        or 0
    )
    if total_focus >= 360000:
        unlock_achievement(user=user, code="focus_100h")


def handle_goal_completed_rewards(*, user, goal) -> None:
    """Award XP and unlock first_goal achievement when a goal reaches completion."""
    award_xp_once(
        user=user,
        event_type="goal_complete",
        reference_id=str(goal.id),
        xp_amount=50,
    )
    unlock_achievement(user=user, code="first_goal")


@transaction.atomic
def redeem_personal_reward(*, user, reward_id) -> PersonalReward:
    """Redeem a personal reward using available XP inside a transaction."""
    reward = PersonalReward.objects.select_for_update().get(pk=reward_id, user=user)
    if reward.redeemed_at is not None:
        raise ValidationError({"reward": ["This reward has already been redeemed."]})

    profile, _ = UserGamificationProfile.objects.select_for_update().get_or_create(user=user)
    if profile.available_xp < reward.xp_cost:
        raise ValidationError({"xp": ["Insufficient available XP to redeem this reward."]})

    profile.spent_xp += reward.xp_cost
    profile.save(update_fields=["spent_xp", "updated_at"])
    user._state.fields_cache["gamification"] = profile

    reward.redeemed_at = timezone.now()
    reward.save(update_fields=["redeemed_at"])
    return reward
