"""Payment webhook signature verification and ingestion."""

from datetime import datetime, timezone
import hashlib
import hmac
import json
import sqlite3
from typing import Any

from .db import transaction
from .errors import SignatureError, ValidationError

_SEEN_EVENTS: set[str] = set()


def sign_payload(raw_body: bytes, secret: str) -> str:
    digest = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def verify_signature(raw_body: bytes, header_sig: str, secret: str) -> None:
    if not secret:
        raise SignatureError("Webhook secret is not configured")
    expected = sign_payload(raw_body, secret)
    if not hmac.compare_digest(expected, header_sig or ""):
        raise SignatureError("Invalid webhook signature")


def handle_webhook(
    conn: sqlite3.Connection,
    raw_body: bytes,
    header_sig: str,
    secret: str,
) -> dict[str, Any]:
    verify_signature(raw_body, header_sig, secret)
    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValidationError(f"Invalid webhook JSON: {exc}") from exc

    event_id = payload.get("event_id")
    event_type = payload.get("type")
    data = payload.get("data") or {}
    if not event_id or not event_type:
        raise ValidationError("Missing event_id or type")

    if event_id in _SEEN_EVENTS:
        return {"status": "duplicate", "event_id": event_id}

    if event_type != "invoice.paid":
        _SEEN_EVENTS.add(event_id)
        return {"status": "ignored", "event_id": event_id}

    invoice_id = data.get("invoice_id")
    amount_cents = data.get("amount_cents")
    if not invoice_id or not isinstance(amount_cents, int) or amount_cents <= 0:
        raise ValidationError("Invalid invoice.paid payload")

    row = conn.execute(
        "SELECT id, tenant_id, billing_month, total_cents, status FROM invoices WHERE id = ?",
        (invoice_id,),
    ).fetchone()
    if row is None:
        raise ValidationError(f"Invoice not found: {invoice_id}")

    now_iso = datetime.now(timezone.utc).isoformat()
    with transaction(conn):
        conn.execute(
            """
            INSERT INTO ledger_entries (
                tenant_id, invoice_id, external_tx_id, billing_month,
                amount_cents, kind, created_at_iso
            ) VALUES (?, ?, ?, ?, ?, 'payment', ?)
            """,
            (
                row["tenant_id"],
                row["id"],
                event_id,
                row["billing_month"],
                amount_cents,
                now_iso,
            ),
        )
        conn.execute(
            "UPDATE invoices SET status = 'paid' WHERE id = ?",
            (row["id"],),
        )
    _SEEN_EVENTS.add(event_id)
    return {"status": "recorded", "event_id": event_id, "invoice_id": row["id"]}
