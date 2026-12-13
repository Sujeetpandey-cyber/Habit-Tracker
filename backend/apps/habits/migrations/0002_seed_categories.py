from django.db import migrations

DEFAULT_CATEGORIES = [
    ("Health", "#10b981", "heart-pulse"),
    ("Fitness", "#f97316", "dumbbell"),
    ("Education", "#3b82f6", "graduation-cap"),
    ("Career", "#8b5cf6", "briefcase"),
    ("Personal Development", "#6366f1", "sparkles"),
    ("Finance", "#eab308", "wallet"),
    ("Reading", "#06b6d4", "book-open"),
    ("Meditation", "#ec4899", "brain"),
    ("Other", "#64748b", "layers"),
]


def seed_categories(apps, schema_editor):
    HabitCategory = apps.get_model("habits", "HabitCategory")
    for name, color, icon in DEFAULT_CATEGORIES:
        HabitCategory.objects.get_or_create(
            name=name,
            is_system=True,
            defaults={"color": color, "icon": icon, "user": None},
        )


def unseed_categories(apps, schema_editor):
    HabitCategory = apps.get_model("habits", "HabitCategory")
    HabitCategory.objects.filter(is_system=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("habits", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_categories, unseed_categories),
    ]
