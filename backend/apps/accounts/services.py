import io
import os
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.files.base import ContentFile
from django.core.mail import send_mail
from django.db import transaction
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from PIL import Image, UnidentifiedImageError
from rest_framework.exceptions import ValidationError

from .models import UserProfile

User = get_user_model()

MAX_AVATAR_BYTES = 2 * 1024 * 1024  # 2 MB
ALLOWED_AVATAR_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_PIL_FORMATS = {"JPEG", "PNG", "WEBP"}


@transaction.atomic
def register_user(
    *,
    email: str,
    password: str,
    first_name: str = "",
    last_name: str = "",
    timezone: str = "UTC",
) -> User:
    """Create a new user, initialize their profile, and dispatch verification email."""
    normalized_email = email.strip().lower()
    if User.objects.filter(email__iexact=normalized_email).exists():
        raise ValidationError({"email": ["A user with this email already exists."]})

    user = User.objects.create_user(
        email=normalized_email,
        password=password,
        first_name=first_name.strip(),
        last_name=last_name.strip(),
    )
    UserProfile.objects.create(user=user, timezone=timezone or "UTC")

    send_verification_email(user)
    return user


def send_verification_email(user: User) -> None:
    """Send an email verification link with a signed token."""
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    verify_url = f"{settings.FRONTEND_URL}/verify-email?uid={uid}&token={token}"
    send_mail(
        subject="Verify your HabitFlow email",
        message=f"Welcome to HabitFlow! Verify your email here: {verify_url}",
        from_email=None,
        recipient_list=[user.email],
        fail_silently=True,
    )


def verify_user_email(*, uid: str, token: str) -> User:
    """Validate an email verification token and mark the account verified."""
    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(pk=user_id)
    except (ValueError, TypeError, OverflowError, User.DoesNotExist):
        raise ValidationError({"token": ["Invalid verification link."]})

    if not default_token_generator.check_token(user, token):
        raise ValidationError({"token": ["Verification link is invalid or has expired."]})

    if not user.email_verified:
        user.email_verified = True
        user.save(update_fields=["email_verified"])
    return user


def send_password_reset_email(email: str) -> None:
    """Send a password reset link if an active user exists for the given email."""
    user = User.objects.filter(email__iexact=email.strip(), is_active=True).first()
    if not user:
        return

    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    reset_url = f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}"
    send_mail(
        subject="Reset your HabitFlow password",
        message=f"Use the following link to reset your password: {reset_url}",
        from_email=None,
        recipient_list=[user.email],
        fail_silently=True,
    )


def confirm_password_reset(*, uid: str, token: str, new_password: str) -> None:
    """Validate reset token and update the user's password."""
    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(pk=user_id, is_active=True)
    except (ValueError, TypeError, OverflowError, User.DoesNotExist):
        raise ValidationError({"token": ["Invalid password reset link."]})

    if not default_token_generator.check_token(user, token):
        raise ValidationError({"token": ["Password reset link is invalid or has expired."]})

    user.set_password(new_password)
    user.save(update_fields=["password"])


def validate_and_save_avatar(*, profile: UserProfile, uploaded_file) -> UserProfile:
    """Validate uploaded image type/size, sanitize filename, and store avatar."""
    if uploaded_file.size > MAX_AVATAR_BYTES:
        raise ValidationError({"avatar": ["Avatar image must be 2 MB or smaller."]})

    ext = os.path.splitext(uploaded_file.name or "")[1].lower()
    if ext not in ALLOWED_AVATAR_EXTENSIONS:
        raise ValidationError({"avatar": ["Unsupported file extension. Use JPG, PNG, or WEBP."]})

    raw_bytes = uploaded_file.read()
    try:
        img = Image.open(io.BytesIO(raw_bytes))
        img.verify()
        if img.format not in ALLOWED_PIL_FORMATS:
            raise ValidationError({"avatar": ["Invalid image format."]})
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ValidationError({"avatar": ["Uploaded file is not a valid image."]})

    if profile.avatar:
        profile.avatar.delete(save=False)

    safe_ext = ".jpg" if ext == ".jpeg" else ext
    safe_name = f"{uuid.uuid4().hex}{safe_ext}"
    profile.avatar.save(safe_name, ContentFile(raw_bytes), save=True)
    return profile
