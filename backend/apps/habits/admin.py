from django.contrib import admin

from .models import Habit, HabitCategory, HabitLog, HabitSchedule


@admin.register(HabitCategory)
class HabitCategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "is_system", "user", "color"]
    list_filter = ["is_system"]


@admin.register(Habit)
class HabitAdmin(admin.ModelAdmin):
    list_display = ["name", "user", "tracking_type", "priority", "status", "start_date"]
    list_filter = ["status", "tracking_type", "priority"]
    search_fields = ["name", "user__email"]


@admin.register(HabitSchedule)
class HabitScheduleAdmin(admin.ModelAdmin):
    list_display = ["habit", "frequency_type", "weekly_target", "effective_from", "effective_until"]


@admin.register(HabitLog)
class HabitLogAdmin(admin.ModelAdmin):
    list_display = ["habit", "user", "log_date", "status", "actual_value"]
    list_filter = ["status", "log_date"]
