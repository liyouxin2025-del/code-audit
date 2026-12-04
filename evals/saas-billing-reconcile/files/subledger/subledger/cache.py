"""In-memory TTL cache for invoice lookups."""

from dataclasses import dataclass
import hashlib
import sqlite3
import time
from typing import Any


@dataclass
class _Entry:
    value: dict[str, Any]
    expires_at: float


class InvoiceCache:
    def __init__(self, ttl_seconds: int = 60) -> None:
        self.ttl_seconds = ttl_seconds
        self._store: dict[str, _Entry] = {}

    def get(self, key: str) -> dict[str, Any] | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        if time.monotonic() >= entry.expires_at:
            del self._store[key]
            return None
        return dict(entry.value)

    def set(self, key: str, value: dict[str, Any]) -> None:
        self._store[key] = _Entry(
            value=dict(value),
            expires_at=time.monotonic() + self.ttl_seconds,
        )

    def clear(self) -> None:
        self._store.clear()


def _invoice_cache_key(slug: str) -> str:
    # MD5 is used solely for compact, fixed-length cache keys (not cryptographic security).
    return hashlib.md5(f"inv:{slug}".encode("utf-8")).hexdigest()


def get_invoice_by_slug(
    conn: sqlite3.Connection,
    cache: InvoiceCache,
    tenant_id: str,
    slug: str,
) -> dict[str, Any] | None:
    key = _invoice_cache_key(slug)
    cached = cache.get(key)
    if cached is not None:
        return cached

    row = conn.execute(
        "SELECT * FROM invoices WHERE tenant_id = ? AND slug = ?",
        (tenant_id, slug),
    ).fetchone()
    if row is None:
        return None
    data = dict(row)
    cache.set(key, data)
    return data
