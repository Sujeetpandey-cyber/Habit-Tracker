from django.urls import path

from .views import (
    AccountExportView,
    AdminUserListView,
    AdminUserRevokeSessionsView,
    AdminUserToggleActiveView,
    AdminUserToggleStaffView,
    AvatarUploadView,
    ChangePasswordView,
    CustomTokenRefreshView,
    DeleteAccountView,
    LoginView,
    LogoutView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    ProfileView,
    RegisterView,
    VerifyEmailView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("token/refresh/", CustomTokenRefreshView.as_view(), name="auth-token-refresh"),
    path("verify-email/", VerifyEmailView.as_view(), name="auth-verify-email"),
    path("password-reset/", PasswordResetRequestView.as_view(), name="auth-password-reset"),
    path("password-reset/confirm/", PasswordResetConfirmView.as_view(), name="auth-password-reset-confirm"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    path("profile/", ProfileView.as_view(), name="auth-profile"),
    path("profile/avatar/", AvatarUploadView.as_view(), name="auth-profile-avatar"),
    path("export/", AccountExportView.as_view(), name="auth-export"),
    path("account/", DeleteAccountView.as_view(), name="auth-delete-account"),
    path("admin/users/", AdminUserListView.as_view(), name="admin-users-list"),
    path("admin/users/<uuid:user_id>/toggle-active/", AdminUserToggleActiveView.as_view(), name="admin-user-toggle"),
    path("admin/users/<uuid:user_id>/toggle-staff/", AdminUserToggleStaffView.as_view(), name="admin-user-toggle-staff"),
    path("admin/users/<uuid:user_id>/revoke-sessions/", AdminUserRevokeSessionsView.as_view(), name="admin-user-revoke"),
]
