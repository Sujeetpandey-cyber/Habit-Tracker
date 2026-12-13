from zoneinfo import available_timezones

from django.core.exceptions import ValidationError


def validate_iana_timezone(value: str) -> None:
    """Ensure the provided string is a valid IANA time zone name."""
    if value not in available_timezones():
        raise ValidationError(f"'{value}' is not a valid IANA time zone.")
