import io
import re
import tempfile

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.test import APIClient

from apps.accounts.throttles import AuthRateThrottle

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def auth_throttle_disabled(monkeypatch):
    monkeypatch.setattr(AuthRateThrottle, "allow_request", lambda self, request, view: True)


def make_png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color=(99, 102, 241)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.mark.django_db
def test_register_login_refresh_and_logout(api_client, auth_throttle_disabled):
    register_url = reverse("auth-register")
    payload = {
        "email": "Alice@Example.com",
        "password": "StrongPassword123!",
        "first_name": "Alice",
        "last_name": "Doe",
        "timezone": "Asia/Kolkata",
    }
    resp = api_client.post(register_url, payload, format="json")
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["user"]["email"] == "alice@example.com"
    assert data["user"]["timezone"] == "Asia/Kolkata"
    assert "access" in data and "refresh" in data

    # Duplicate email (case-insensitive) must be rejected
    dup_resp = api_client.post(register_url, payload, format="json")
    assert dup_resp.status_code == 400
    assert dup_resp.json()["success"] is False

    # Login
    login_resp = api_client.post(
        reverse("auth-login"),
        {"email": "alice@example.com", "password": "StrongPassword123!"},
        format="json",
    )
    assert login_resp.status_code == 200
    tokens = login_resp.json()["data"]

    # Refresh token
    refresh_resp = api_client.post(
        reverse("auth-token-refresh"),
        {"refresh": tokens["refresh"]},
        format="json",
    )
    assert refresh_resp.status_code == 200
    new_refresh = refresh_resp.json()["data"]["refresh"]
    new_access = refresh_resp.json()["data"]["access"]

    # Logout blacklists refresh token
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {new_access}")
    logout_resp = api_client.post(
        reverse("auth-logout"),
        {"refresh": new_refresh},
        format="json",
    )
    assert logout_resp.status_code == 200

    # Reusing blacklisted refresh token must fail
    reuse_resp = api_client.post(
        reverse("auth-token-refresh"),
        {"refresh": new_refresh},
        format="json",
    )
    assert reuse_resp.status_code == 401


@pytest.mark.django_db
def test_email_verification_and_password_reset(api_client, auth_throttle_disabled):
    mail.outbox.clear()
    resp = api_client.post(
        reverse("auth-register"),
        {"email": "verify@example.com", "password": "StrongPassword123!"},
        format="json",
    )
    assert resp.status_code == 201
    assert len(mail.outbox) == 1
    match = re.search(r"uid=([^&\s]+)&token=([^\s]+)", mail.outbox[0].body)
    assert match is not None
    uid, token = match.group(1), match.group(2)

    verify_resp = api_client.post(
        reverse("auth-verify-email"),
        {"uid": uid, "token": token},
        format="json",
    )
    assert verify_resp.status_code == 200
    assert User.objects.get(email="verify@example.com").email_verified is True

    # Password reset
    mail.outbox.clear()
    reset_req = api_client.post(
        reverse("auth-password-reset"),
        {"email": "verify@example.com"},
        format="json",
    )
    assert reset_req.status_code == 200
    assert len(mail.outbox) == 1
    match_reset = re.search(r"uid=([^&\s]+)&token=([^\s]+)", mail.outbox[0].body)
    assert match_reset is not None

    confirm_resp = api_client.post(
        reverse("auth-password-reset-confirm"),
        {
            "uid": match_reset.group(1),
            "token": match_reset.group(2),
            "new_password": "EvenNewerPassword456!",
        },
        format="json",
    )
    assert confirm_resp.status_code == 200

    login_resp = api_client.post(
        reverse("auth-login"),
        {"email": "verify@example.com", "password": "EvenNewerPassword456!"},
        format="json",
    )
    assert login_resp.status_code == 200


@pytest.mark.django_db
def test_profile_avatar_export_and_account_deletion(api_client, auth_throttle_disabled):
    # Unauthenticated profile access must fail
    assert api_client.get(reverse("auth-profile")).status_code == 401

    reg = api_client.post(
        reverse("auth-register"),
        {"email": "profile@example.com", "password": "StrongPassword123!"},
        format="json",
    )
    access = reg.json()["data"]["access"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    # Update profile with valid timezone and theme
    patch_resp = api_client.patch(
        reverse("auth-profile"),
        {"first_name": "Sam", "timezone": "America/New_York", "theme": "dark"},
        format="json",
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["data"]["timezone"] == "America/New_York"
    assert patch_resp.json()["data"]["theme"] == "dark"

    # Reject invalid timezone
    bad_tz = api_client.patch(
        reverse("auth-profile"),
        {"timezone": "Mars/Olympus"},
        format="json",
    )
    assert bad_tz.status_code == 400

    with tempfile.TemporaryDirectory() as tmp_media:
        with override_settings(MEDIA_ROOT=tmp_media):
            # Reject spoofed PNG
            fake_png = SimpleUploadedFile("evil.png", b"not-a-real-image", content_type="image/png")
            bad_avatar = api_client.post(reverse("auth-profile-avatar"), {"avatar": fake_png}, format="multipart")
            assert bad_avatar.status_code == 400

            # Accept valid PNG
            good_png = SimpleUploadedFile("avatar.png", make_png_bytes(), content_type="image/png")
            ok_avatar = api_client.post(reverse("auth-profile-avatar"), {"avatar": good_png}, format="multipart")
            assert ok_avatar.status_code == 200
            assert ok_avatar.json()["data"]["avatar_url"] is not None

            # Export data
            export_resp = api_client.get(reverse("auth-export"))
            assert export_resp.status_code == 200
            assert export_resp.json()["data"]["profile"]["email"] == "profile@example.com"

            # Wrong password cannot delete account
            bad_del = api_client.delete(reverse("auth-delete-account"), {"password": "Wrong!"}, format="json")
            assert bad_del.status_code == 400

            # Valid password deletes account
            ok_del = api_client.delete(
                reverse("auth-delete-account"),
                {"password": "StrongPassword123!"},
                format="json",
            )
            assert ok_del.status_code == 200
            assert User.objects.filter(email="profile@example.com").exists() is False
