from rest_framework.throttling import AnonRateThrottle


class AuthRateThrottle(AnonRateThrottle):
    """Rate limit anonymous authentication attempts (login, register, reset)."""

    scope = "auth"
