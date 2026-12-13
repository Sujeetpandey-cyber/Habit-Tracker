from django.contrib import admin

from .models import Goal, GoalHabit, GoalMilestone


@admin.register(Goal)
class GoalAdmin(admin.ModelAdmin):
    list_display = ["name", "user", "measurement_method", "status", "deadline"]


@admin.register(GoalMilestone)
class GoalMilestoneAdmin(admin.ModelAdmin):
    list_display = ["title", "goal", "status", "target_date"]


@admin.register(GoalHabit)
class GoalHabitAdmin(admin.ModelAdmin):
    list_display = ["goal", "habit", "created_at"]
