"""Shared validation, date parsing, and pagination utilities."""

from datetime import datetime, timezone


def parse_iso_datetime(value: str):
    """Parse an ISO-8601 date or datetime string into timezone-aware UTC datetime."""
    if not value or not isinstance(value, str):
        return None
    cleaned = value.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def parse_non_negative_float(value, field_name: str, default=None):
    """Validate and convert a numeric field to a non-negative float."""
    if value is None or value == "":
        return default
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a valid number.") from exc
    if parsed < 0:
        raise ValueError(f"{field_name} must be zero or positive.")
    return parsed


def parse_non_negative_int(value, field_name: str, default=None):
    """Validate and convert an integer field to a non-negative int."""
    if value is None or value == "":
        return default
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a whole number.") from exc
    if parsed < 0:
        raise ValueError(f"{field_name} must be zero or positive.")
    return parsed


def paginate_query(query, page: int, per_page: int):
    """Paginate an SQLAlchemy query safely."""
    page = max(1, page)
    per_page = min(max(1, per_page), 100)
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    return {
        "items": items,
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": max(1, (total + per_page - 1) // per_page),
    }
