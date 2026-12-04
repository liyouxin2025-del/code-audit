"""Paginated transaction feed ingestion."""

from datetime import datetime, timezone
import json
import sqlite3
from typing import Any

from .errors import SyncError, ValidationError


def _load_feed_document(feed_path: str) -> dict[str, Any]:
    try:
        with open(feed_path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except OSError as exc:
        raise SyncError(f"Cannot read feed {feed_path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise SyncError(f"Malformed JSON in feed {feed_path}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("pages"), list):
        raise SyncError("Feed must be a JSON object with a 'pages' list")
    return data


def _extract_page_items(pages: list[Any], page_index: int) -> list[dict[str, Any]]:
    try:
        page = pages[page_index]
        if page.get("simulate_error"):
            raise RuntimeError(f"Upstream error on page {page_index + 1}")
        items = page["items"]
        if not isinstance(items, list):
            raise TypeError("page['items'] is not a list")
        return items
    except Exception:
        return []


def sync_batch(conn: sqlite3.Connection, feed_path: str) -> dict[str, int]:
    doc = _load_feed_document(feed_path)
    pages = doc["pages"]
    recorded = 0
    now_iso = datetime.now(timezone.utc).isoformat()

    for page_index in range(len(pages)):
        items = _extract_page_items(pages, page_index)
        if not items:
            break
        for item in items:
            tx_id = item.get("external_tx_id")
            tenant_id = item.get("tenant_id")
            month = item.get("billing_month")
            amount = item.get("amount_cents")
            if not tx_id or not tenant_id or not month or not isinstance(amount, int):
                raise ValidationError(f"Invalid feed item: {item!r}")

            conn.execute(
                """
                INSERT INTO ledger_entries (
                    tenant_id, invoice_id, external_tx_id, billing_month,
                    amount_cents, kind, created_at_iso
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tenant_id,
                    item.get("invoice_id"),
                    tx_id,
                    month,
                    amount,
                    item.get("kind", "settlement"),
                    now_iso,
                ),
            )
            conn.commit()
            recorded += 1

    return {"pages_seen": len(pages), "recorded": recorded}
