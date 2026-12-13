from django.db import migrations

DEFAULT_ACHIEVEMENTS = [
    ("first_habit", "First Habit Completed", "Complete your very first scheduled habit.", "completions", 1, 25),
    ("streak_7", "7-Day Streak", "Maintain a 7-day habit streak.", "streak", 7, 100),
    ("streak_30", "30-Day Streak", "Maintain a 30-day habit streak.", "streak", 30, 300),
    ("focus_100h", "100 Focus Hours", "Log 100 cumulative hours of focus sessions.", "focus_seconds", 360000, 500),
    ("first_goal", "First Goal Completed", "Complete your first personal goal.", "goals", 1, 150),
    ("perfect_week", "Perfect Week", "Complete 100% of scheduled habits for a full week.", "perfect_week", 1, 200),
]


def seed_achievements(apps, schema_editor):
    Achievement = apps.get_model("gamification", "Achievement")
    for code, name, desc, rule_type, threshold, xp in DEFAULT_ACHIEVEMENTS:
        Achievement.objects.get_or_create(
            code=code,
            defaults={
                "name": name,
                "description": desc,
                "rule_type": rule_type,
                "rule_threshold": threshold,
                "xp_reward": xp,
            },
        )


def unseed_achievements(apps, schema_editor):
    Achievement = apps.get_model("gamification", "Achievement")
    Achievement.objects.filter(code__in=[a[0] for a in DEFAULT_ACHIEVEMENTS]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("gamification", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_achievements, unseed_achievements),
    ]
