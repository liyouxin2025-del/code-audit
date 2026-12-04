"""Monthly billing vs. ledger reconciliation."""

from decimal import Decimal
import sqlite3
from typing import Any

from .pricing import minor_unit_scale
from .tenants import get_tenant_settings, list_active_tenants


def _format_money(cents: int, currency: str) -> str:
    scale = minor_unit_scale(currency)
    if scale == 1:
        return f"{cents} {currency}"
    return f"{Decimal(cents) / Decimal(scale):.2f} {currency}"


def reconcile_month(conn: sqlite3.Connection, billing_month: str) -> dict[str, Any]:
    tenants = list_active_tenants(conn)
    rows: list[dict[str, Any]] = []

    for tenant in tenants:
        settings = get_tenant_settings(conn, tenant["id"])
        if settings is None:
            continue

        currency = settings["currency"]
        inv_row = conn.execute(
            """
            SELECT COALESCE(SUM(total_cents), 0) AS invoiced_cents
            FROM invoices
            WHERE tenant_id = ? AND billing_month = ?
            """,
            (tenant["id"], billing_month),
        ).fetchone()
        led_row = conn.execute(
            """
            SELECT COALESCE(SUM(amount_cents), 0) AS settled_cents
            FROM ledger_entries
            WHERE tenant_id = ? AND billing_month = ?
            """,
            (tenant["id"], billing_month),
        ).fetchone()

        invoiced = int(inv_row["invoiced_cents"])
        settled = int(led_row["settled_cents"])
        rows.append(
            {
                "tenant_id": tenant["id"],
                "tenant_name": tenant["name"],
                "currency": currency,
                "invoiced_cents": invoiced,
                "settled_cents": settled,
                "delta_cents": invoiced - settled,
                "invoiced_display": _format_money(invoiced, currency),
                "settled_display": _format_money(settled, currency),
            }
        )

    return {
        "billing_month": billing_month,
        "status": "ok",
        "tenant_count": len(rows),
        "tenants": rows,
    }
