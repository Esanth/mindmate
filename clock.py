"""Single source of 'now' so tests can freeze time and servers in another time zone
(e.g. UTC on a cloud host) still use the institution's local time.

Set MINDMATE_TZ (for example "Asia/Kolkata") to fix the time zone; otherwise the computer's
own local time is used.
"""
import os
from datetime import datetime
from zoneinfo import ZoneInfo

_override = None


def now() -> datetime:
    if _override is not None:
        return _override
    tz = os.environ.get("MINDMATE_TZ")
    current = datetime.now(ZoneInfo(tz)).replace(tzinfo=None) if tz else datetime.now()
    return current.replace(second=0, microsecond=0)


def set_now(value):
    """Freeze time (tests only). Pass None to return to the real clock."""
    global _override
    _override = value
