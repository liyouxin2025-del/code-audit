"""Tenant queries and settings lookup."""

import sqlite3
from typing import Any

from .errors import TenantNotFoundError


def list_active_tenants(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT id, name, active FROM tenants WHERE active = 1 ORDER BY id"
    ).fetchall()
    return [dict(r) for r in rows]


def require_tenant(conn: sqlite3.Connection, tenant_id: str) -> dict[str, Any]:
    row = conn.execute(
        "SELECT id, name, active FROM tenants WHERE id = ?",
        (tenant_id,),
    ).fetchone()
    if row is None:
        raise TenantNotFoundError(f"Unknown tenant: {tenant_id}")
    return dict(row)


def get_tenant_settings(conn: sqlite3.Connection, tenant_id: str) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT tenant_id, tax_rate, currency FROM tenant_settings WHERE tenant_id = ?",
        (tenant_id,),
    ).fetchone()
    if row is None:
        return None
    return dict(row)
