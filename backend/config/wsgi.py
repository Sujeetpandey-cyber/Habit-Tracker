import logging
import os

from django.core.management import call_command
from django.core.wsgi import get_wsgi_application
from django.db import connections

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")
application = get_wsgi_application()

logger = logging.getLogger("habitflow.startup")


def _ensure_render_migrations() -> None:
    if os.environ.get("RENDER", "").lower() not in ("1", "true", "yes"):
        return
    conn = connections["default"]
    lock_id = 8842109
    try:
        if conn.vendor == "postgresql":
            with conn.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_lock(%s)", [lock_id])
            try:
                call_command("migrate", interactive=False, verbosity=1)
            finally:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT pg_advisory_unlock(%s)", [lock_id])
        else:
            call_command("migrate", interactive=False, verbosity=1)
    except Exception:
        logger.exception("Automatic startup migration failed")


_ensure_render_migrations()
