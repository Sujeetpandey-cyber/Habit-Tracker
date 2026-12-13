from django.contrib.auth import get_user_model
from django.contrib.auth.models import update_last_login
from django.db.models import Count
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from apps.goals.models import Goal
from apps.habits.models import Habit, HabitLog
from apps.journal.models import JournalEntry, MoodLog
from apps.timer.models import TimerSession
from common.responses import error_response, success_response
from .models import UserProfile
from .serializers import (
    AvatarUploadSerializer,
    ChangePasswordSerializer,
    DeleteAccountSerializer,
    LoginSerializer,
    LogoutSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    UserProfileSerializer,
    VerifyEmailSerializer,
)
from .services import (
    confirm_password_reset,
    register_user,
    send_password_reset_email,
    validate_and_save_avatar,
    verify_user_email,
)
from .throttles import AuthRateThrottle

User = get_user_model()


def _issue_tokens(user) -> dict:
    refresh = RefreshToken.for_user(user)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }


def _get_or_create_profile(user) -> UserProfile:
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]
    serializer_class = RegisterSerializer

    @extend_schema(request=RegisterSerializer, summary="Register user", tags=["Auth"])
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = register_user(**serializer.validated_data)
        profile = _get_or_create_profile(user)
        tokens = _issue_tokens(user)
        return success_response(
            data={
                **tokens,
                "user": UserProfileSerializer(profile, context={"request": request}).data,
            },
            message="Account created successfully.",
            status_code=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]
    serializer_class = LoginSerializer

    @extend_schema(request=LoginSerializer, summary="Login user", tags=["Auth"])
    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        update_last_login(None, user)
        profile = _get_or_create_profile(user)
        tokens = _issue_tokens(user)
        return success_response(
            data={
                **tokens,
                "user": UserProfileSerializer(profile, context={"request": request}).data,
            },
            message="Logged in successfully.",
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LogoutSerializer

    @extend_schema(request=LogoutSerializer, summary="Logout user", tags=["Auth"])
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refresh_token = serializer.validated_data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except TokenError:
                pass
        return success_response(message="Logged out successfully.")


class CustomTokenRefreshView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = TokenRefreshSerializer

    @extend_schema(request=TokenRefreshSerializer, summary="Refresh JWT access token", tags=["Auth"])
    def post(self, request):
        serializer = TokenRefreshSerializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as exc:
            return error_response(
                message="Invalid or expired refresh token.",
                errors={"refresh": [str(exc)]},
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        return success_response(
            data=serializer.validated_data,
            message="Token refreshed successfully.",
        )


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = VerifyEmailSerializer

    @extend_schema(request=VerifyEmailSerializer, summary="Verify email address", tags=["Auth"])
    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        verify_user_email(**serializer.validated_data)
        return success_response(message="Email verified successfully.")


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]
    serializer_class = PasswordResetRequestSerializer

    @extend_schema(request=PasswordResetRequestSerializer, summary="Request password reset", tags=["Auth"])
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        send_password_reset_email(serializer.validated_data["email"])
        return success_response(
            message="If an account with that email exists, a password reset link has been sent."
        )


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]
    serializer_class = PasswordResetConfirmSerializer

    @extend_schema(request=PasswordResetConfirmSerializer, summary="Confirm password reset", tags=["Auth"])
    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        confirm_password_reset(**serializer.validated_data)
        return success_response(message="Password has been reset successfully.")


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ChangePasswordSerializer

    @extend_schema(request=ChangePasswordSerializer, summary="Change current password", tags=["Auth"])
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        return success_response(message="Password updated successfully.")


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=UserProfileSerializer, summary="Get user profile", tags=["Profile"])
    def get(self, request):
        profile = _get_or_create_profile(request.user)
        return success_response(
            data=UserProfileSerializer(profile, context={"request": request}).data,
            message="Profile retrieved successfully.",
        )

    @extend_schema(request=UserProfileSerializer, responses=UserProfileSerializer, summary="Update user profile", tags=["Profile"])
    def patch(self, request):
        profile = _get_or_create_profile(request.user)
        serializer = UserProfileSerializer(
            profile,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(
            data=serializer.data,
            message="Profile updated successfully.",
        )


class AvatarUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    serializer_class = AvatarUploadSerializer

    @extend_schema(request=AvatarUploadSerializer, summary="Upload profile avatar", tags=["Profile"])
    def post(self, request):
        serializer = AvatarUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = _get_or_create_profile(request.user)
        validate_and_save_avatar(
            profile=profile,
            uploaded_file=serializer.validated_data["avatar"],
        )
        return success_response(
            data=UserProfileSerializer(profile, context={"request": request}).data,
            message="Avatar updated successfully.",
        )

    @extend_schema(responses=UserProfileSerializer, summary="Delete profile avatar", tags=["Profile"])
    def delete(self, request):
        profile = _get_or_create_profile(request.user)
        if profile.avatar:
            profile.avatar.delete(save=True)
        return success_response(
            data=UserProfileSerializer(profile, context={"request": request}).data,
            message="Avatar removed successfully.",
        )


class AccountExportView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Export complete user account data", responses=OpenApiTypes.OBJECT, tags=["Profile"])
    def get(self, request):
        profile = _get_or_create_profile(request.user)
        user = request.user
        return success_response(
            data={
                "profile": UserProfileSerializer(profile, context={"request": request}).data,
                "habits": list(
                    Habit.objects.filter(user=user).values(
                        "id", "name", "description", "tracking_type", "target_value", "unit", "status", "start_date", "end_date"
                    )
                ),
                "habit_logs": list(
                    HabitLog.objects.filter(user=user).values(
                        "id", "habit_id", "log_date", "status", "actual_value", "note"
                    )
                ),
                "goals": list(
                    Goal.objects.filter(user=user).values(
                        "id", "name", "measurement_method", "status", "start_date", "deadline", "target_value", "current_value"
                    )
                ),
                "timer_sessions": list(
                    TimerSession.objects.filter(user=user).values(
                        "id", "habit_id", "goal_id", "timer_type", "status", "accumulated_seconds", "started_at", "ended_at"
                    )
                ),
                "journal_entries": list(
                    JournalEntry.objects.filter(user=user).values(
                        "id", "entry_date", "title", "content", "mood"
                    )
                ),
                "mood_logs": list(
                    MoodLog.objects.filter(user=user).values("id", "mood", "note", "recorded_at")
                ),
            },
            message="Account data exported successfully.",
        )


class DeleteAccountView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = DeleteAccountSerializer

    @extend_schema(request=DeleteAccountSerializer, summary="Delete user account", tags=["Profile"])
    def delete(self, request):
        serializer = DeleteAccountSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        profile = getattr(user, "profile", None)
        if profile and profile.avatar:
            profile.avatar.delete(save=False)
        user.delete()
        return success_response(message="Account deleted successfully.")


class AdminUserListView(APIView):
    """Staff-only admin endpoint to monitor login status, activity, and session counts."""

    permission_classes = [IsAdminUser]

    @extend_schema(summary="Admin: list users and login status", responses=OpenApiTypes.OBJECT, tags=["Admin"])
    def get(self, request):
        now = timezone.now()
        login_filter = request.query_params.get("login_status")
        users = (
            User.objects.all()
            .annotate(
                habits_count=Count("habits", distinct=True),
                sessions_count=Count("timer_sessions", distinct=True),
            )
            .order_by("-last_login", "-date_joined")
        )
        if login_filter == "logged_in":
            users = users.filter(last_login__isnull=False)
        elif login_filter == "never":
            users = users.filter(last_login__isnull=True)

        blacklisted_ids = set(BlacklistedToken.objects.values_list("token_id", flat=True))
        active_tokens = OutstandingToken.objects.filter(expires_at__gt=now).exclude(id__in=blacklisted_ids)
        token_counts: dict = {}
        for tok in active_tokens:
            token_counts[tok.user_id] = token_counts.get(tok.user_id, 0) + 1

        rows = [
            {
                "id": str(u.id),
                "email": u.email,
                "first_name": u.first_name,
                "last_name": u.last_name,
                "is_active": u.is_active,
                "is_staff": u.is_staff,
                "email_verified": u.email_verified,
                "has_logged_in": u.last_login is not None,
                "last_login": u.last_login.isoformat() if u.last_login else None,
                "date_joined": u.date_joined.isoformat(),
                "active_sessions": token_counts.get(u.id, 0),
                "habits_count": u.habits_count,
                "timer_sessions_count": u.sessions_count,
            }
            for u in users
        ]
        return success_response(
            data={
                "total_users": len(rows),
                "logged_in_users": sum(1 for r in rows if r["has_logged_in"]),
                "never_logged_in_users": sum(1 for r in rows if not r["has_logged_in"]),
                "users": rows,
            }
        )


class AdminUserToggleActiveView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(summary="Admin: activate or deactivate user", responses=OpenApiTypes.OBJECT, tags=["Admin"])
    def post(self, request, user_id):
        target = User.objects.filter(pk=user_id).first()
        if not target:
            return error_response(message="User not found.", status_code=status.HTTP_404_NOT_FOUND)
        if target.id == request.user.id:
            return error_response(message="You cannot deactivate your own admin account.")
        target.is_active = not target.is_active
        target.save(update_fields=["is_active"])
        return success_response(
            data={"id": str(target.id), "is_active": target.is_active},
            message=f"User {'activated' if target.is_active else 'deactivated'}.",
        )


class AdminUserToggleStaffView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(summary="Admin: grant or revoke staff admin status", responses=OpenApiTypes.OBJECT, tags=["Admin"])
    def post(self, request, user_id):
        target = User.objects.filter(pk=user_id).first()
        if not target:
            return error_response(message="User not found.", status_code=status.HTTP_404_NOT_FOUND)
        if target.id == request.user.id:
            return error_response(message="You cannot remove your own admin privileges.")
        target.is_staff = not target.is_staff
        target.save(update_fields=["is_staff"])
        return success_response(
            data={"id": str(target.id), "is_staff": target.is_staff},
            message=f"Admin privileges {'granted' if target.is_staff else 'revoked'}.",
        )


class AdminUserRevokeSessionsView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(summary="Admin: revoke all active JWT sessions for a user", responses=OpenApiTypes.OBJECT, tags=["Admin"])
    def post(self, request, user_id):
        target = User.objects.filter(pk=user_id).first()
        if not target:
            return error_response(message="User not found.", status_code=status.HTTP_404_NOT_FOUND)
        tokens = OutstandingToken.objects.filter(user=target)
        revoked = 0
        for tok in tokens:
            _, created = BlacklistedToken.objects.get_or_create(token=tok)
            if created:
                revoked += 1
        return success_response(data={"revoked_tokens": revoked}, message="User sessions revoked.")
