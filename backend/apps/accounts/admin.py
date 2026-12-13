from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User, UserProfile


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ["-last_login", "-date_joined"]
    list_display = [
        "email",
        "first_name",
        "last_name",
        "has_logged_in",
        "last_login",
        "is_active",
        "is_staff",
        "email_verified",
    ]
    list_filter = ["is_active", "is_staff", "email_verified"]
    search_fields = ["email", "first_name", "last_name"]

    @admin.display(boolean=True, description="Logged In")
    def has_logged_in(self, obj):
        return obj.last_login is not None
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "email_verified", "groups", "user_permissions")}),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password1", "password2"),
            },
        ),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "timezone", "theme", "preferred_language", "updated_at"]
    search_fields = ["user__email"]
