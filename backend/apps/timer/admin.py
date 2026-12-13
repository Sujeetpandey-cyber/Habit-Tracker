from django.contrib import admin

from .models import TimerPreset, TimerSession


@admin.register(TimerSession)
class TimerSessionAdmin(admin.ModelAdmin):
    list_display = ["user", "timer_type", "status", "accumulated_seconds", "started_at", "ended_at"]
    list_filter = ["timer_type", "status"]


@admin.register(TimerPreset)
class TimerPresetAdmin(admin.ModelAdmin):
    list_display = ["name", "user", "timer_type"]
