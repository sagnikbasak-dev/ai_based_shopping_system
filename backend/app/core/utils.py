import re
from datetime import datetime, timezone


def ensure_utc(dt: datetime) -> datetime:
    """Normalize SQLite-loaded datetimes to timezone-aware UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def slugify(text: str) -> str:
    """Generate a URL-friendly slug from text."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return cleaned or "item"
