"""Show stored UTC timestamps in the timezone the site is read in.

Every price is stored in UTC. Printing the raw value made the page read two
hours behind the people using it, so user-facing times go through `localdt`.
"""
from datetime import datetime, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python < 3.9
    ZoneInfo = None

DISPLAY_TZ_NAME = "Africa/Cairo"
try:
    DISPLAY_TZ = ZoneInfo(DISPLAY_TZ_NAME) if ZoneInfo else None
except Exception:  # no tz database on the host - fall back to UTC
    DISPLAY_TZ = None


def _parse(value):
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def localdt(value, fmt="%Y-%m-%d %H:%M"):
    """Format a UTC datetime or ISO string in Cairo time. '—' when missing."""
    dt = _parse(value)
    if dt is None:
        return "—"
    if DISPLAY_TZ is not None:
        dt = dt.astimezone(DISPLAY_TZ)
    return dt.strftime(fmt)
