"""Billing period and due-date helpers."""

from datetime import datetime, timedelta, timezone


def parse_iso_utc(raw: str) -> datetime:
    normalized = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def next_billing_date(current: datetime) -> datetime:
    if current.month == 12:
        return current.replace(year=current.year + 1, month=1)
    return current.replace(month=current.month + 1)


def grace_deadline(due_at: datetime, grace_days: int = 3) -> datetime:
    return due_at + timedelta(days=grace_days)


def is_invoice_past_due(due_at_iso: str, now: datetime | None = None) -> bool:
    due_dt = parse_iso_utc(due_at_iso)
    reference = now if now is not None else datetime.now()
    return due_dt < reference
