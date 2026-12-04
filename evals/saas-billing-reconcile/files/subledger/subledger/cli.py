"""Command-line entry point for subledger."""

import argparse
from decimal import Decimal
import json
import sys

from .cache import InvoiceCache, get_invoice_by_slug
from .config import load_settings
from .db import connect, init_db, transaction
from .dispatch import ALLOWED_FORMATS, ReportFormatter
from .errors import SubledgerError, ValidationError
from .pricing import LineItem, calculate_invoice_totals
from .reconcile import reconcile_month
from .sync_batch import sync_batch


def _seed_demo(db_path: str, tax_rate: Decimal) -> None:
    conn = connect(db_path)
    try:
        init_db(conn)
        with transaction(conn):
            conn.execute(
                "INSERT OR IGNORE INTO tenants (id, name, active) VALUES (?, ?, 1)",
                ("acme", "Acme Corp"),
            )
            conn.execute(
                "INSERT OR IGNORE INTO tenants (id, name, active) VALUES (?, ?, 1)",
                ("beta", "Beta, Labs \"US\""),
            )
            # Only acme has an explicit settings override; beta relies on defaults.
            conn.execute(
                """
                INSERT OR IGNORE INTO tenant_settings (tenant_id, tax_rate, currency)
                VALUES (?, ?, 'USD')
                """,
                ("acme", str(tax_rate)),
            )

            acme_totals = calculate_invoice_totals(
                [
                    LineItem("Core Seats", 1995, 3, Decimal("10")),
                    LineItem("Extra Storage", 333, 5, Decimal("15")),
                ],
                tax_rate=tax_rate,
                invoice_discount_pct=Decimal("10"),
                currency="USD",
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO invoices (
                    id, tenant_id, slug, billing_month, currency,
                    subtotal_cents, discount_cents, tax_cents, total_cents,
                    status, due_at_iso
                ) VALUES (?, ?, ?, ?, 'USD', ?, ?, ?, ?, 'open', ?)
                """,
                (
                    "inv_acme_01",
                    "acme",
                    "inv-2026-01",
                    "2026-01",
                    acme_totals.subtotal_cents,
                    acme_totals.discount_cents,
                    acme_totals.tax_cents,
                    acme_totals.total_cents,
                    "2026-02-01T00:00:00Z",
                ),
            )

            beta_totals = calculate_invoice_totals(
                [LineItem("Pro Plan", 4900, 1)],
                tax_rate=tax_rate,
                currency="USD",
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO invoices (
                    id, tenant_id, slug, billing_month, currency,
                    subtotal_cents, discount_cents, tax_cents, total_cents,
                    status, due_at_iso
                ) VALUES (?, ?, ?, ?, 'USD', ?, ?, ?, ?, 'open', ?)
                """,
                (
                    "inv_beta_01",
                    "beta",
                    "inv-2026-01",
                    "2026-01",
                    beta_totals.subtotal_cents,
                    beta_totals.discount_cents,
                    beta_totals.tax_cents,
                    beta_totals.total_cents,
                    "2026-02-01T00:00:00Z",
                ),
            )
    finally:
        conn.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="subledger")
    parser.add_argument("--db", help="SQLite database path")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("seed-demo", help="Seed sample tenants and invoices")

    sync_cmd = sub.add_parser("sync-batch", help="Ingest paginated settlement feed")
    sync_cmd.add_argument("--feed", required=True, help="Path to JSON feed file")

    rec_cmd = sub.add_parser("reconcile", help="Generate monthly reconciliation report")
    rec_cmd.add_argument("--month", required=True, help="Billing month YYYY-MM")
    rec_cmd.add_argument(
        "--format",
        default="text",
        choices=ALLOWED_FORMATS,
        help="Output format",
    )

    lookup_cmd = sub.add_parser("lookup-invoice", help="Look up an invoice by tenant and slug")
    lookup_cmd.add_argument("--tenant", required=True)
    lookup_cmd.add_argument("--slug", required=True)
    return parser


def run_cli(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = load_settings(args.db)

    if args.command == "seed-demo":
        _seed_demo(settings.db_path, settings.default_tax_rate)
        print(f"Seeded demo database at {settings.db_path}")
        return 0

    conn = connect(settings.db_path)
    try:
        init_db(conn)
        if args.command == "sync-batch":
            summary = sync_batch(conn, args.feed)
            print(
                f"Sync completed: {summary['recorded']} items recorded "
                f"across {summary['pages_seen']} pages"
            )
            return 0
        if args.command == "reconcile":
            report = reconcile_month(conn, args.month)
            rendered = ReportFormatter().render(report, args.format)
            print(rendered)
            return 0
        if args.command == "lookup-invoice":
            cache = InvoiceCache(settings.cache_ttl_seconds)
            inv = get_invoice_by_slug(conn, cache, args.tenant, args.slug)
            if inv is None:
                raise ValidationError(f"Invoice not found: {args.tenant}/{args.slug}")
            print(json.dumps(inv, indent=2))
            return 0
        raise ValidationError(f"Unknown command: {args.command}")
    finally:
        conn.close()


def main(argv: list[str] | None = None) -> int:
    try:
        return run_cli(argv)
    except SubledgerError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # pragma: no cover - top-level CLI boundary
        print(f"Unexpected error: {exc}", file=sys.stderr)
        return 1
