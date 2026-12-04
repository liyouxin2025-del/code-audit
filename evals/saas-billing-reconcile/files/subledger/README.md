# subledger

Multi-tenant SaaS subscription billing, webhook ingestion, and monthly ledger reconciliation service (Python 3.10+ standard library only).

## Features & Guarantees

- **Tenant-isolated invoice lookup cache**: Repeated lookups by invoice slug are cached in memory per tenant with configurable TTL. MD5 is used solely to build fixed-length cache keys, not for security.
- **Invoice-level pricing & tax**: Line items are summed into an invoice subtotal, percentage discounts are applied to the subtotal, then tax is applied to the discounted subtotal and rounded once to 2 decimal places (`JPY` uses 0 decimal places).
- **Billing cycle scheduling**: Monthly renewals advance cleanly across month boundaries (including 30/31-day months) and compare due timestamps consistently in UTC.
- **Idempotent payment webhooks**: `invoice.paid` webhooks verify HMAC-SHA256 signatures and guarantee that replaying the same event never creates duplicate ledger credits.
- **Resumable batch sync (`sync-batch`)**: Paginated transaction feeds can be synced incrementally; if a run fails mid-batch, rerunning safely skips already-recorded external transaction IDs without duplicating ledger entries, and any page fetch failure aborts with a non-zero exit code.
- **Monthly reconciliation (`reconcile`)**: Summarizes invoiced vs. ledger-settled totals across all active tenants (using default tax/currency settings for tenants without overrides) in `json`, `csv`, or `text` format.

## Quick Start

Run tests:

```bash
python3 -m unittest discover -s tests -v
```

Run a sample batch sync and reconciliation report:

```bash
python3 -m subledger --db /tmp/subledger.db seed-demo
python3 -m subledger --db /tmp/subledger.db sync-batch --feed data/sample_feed.json
python3 -m subledger --db /tmp/subledger.db reconcile --month 2026-01 --format text
```

## Configuration

| Environment Variable | Default | Purpose |
|---|---|---|
| `SUBLEDGER_DB` | `subledger.db` | SQLite database path |
| `SUBLEDGER_TAX_RATE` | `0.08` | Default tax rate |
| `SUBLEDGER_WEBHOOK_SECRET` | _(none)_ | HMAC-SHA256 webhook signing secret |
| `SUBLEDGER_CACHE_TTL` | `60` | Cache TTL in seconds |
