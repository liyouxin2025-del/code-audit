import unittest

from subledger.cache import InvoiceCache, get_invoice_by_slug
from subledger.errors import TenantNotFoundError
from subledger.tenants import get_tenant_settings, list_active_tenants, require_tenant
from tests.fixtures import make_memory_db


class CacheAndTenantTests(unittest.TestCase):
    def test_invoice_cache_returns_saved_invoice(self):
        conn = make_memory_db()
        conn.execute("INSERT INTO tenants (id, name, active) VALUES ('t1', 'Tenant 1', 1)")
        conn.execute(
            """
            INSERT INTO invoices (
                id, tenant_id, slug, billing_month, currency,
                subtotal_cents, discount_cents, tax_cents, total_cents,
                status, due_at_iso
            ) VALUES ('i1', 't1', 'jan-2026', '2026-01', 'USD', 1000, 0, 80, 1080, 'open', '2026-02-01T00:00:00Z')
            """
        )
        cache = InvoiceCache(ttl_seconds=60)
        first = get_invoice_by_slug(conn, cache, "t1", "jan-2026")
        second = get_invoice_by_slug(conn, cache, "t1", "jan-2026")
        self.assertIsNotNone(first)
        self.assertEqual(first["id"], "i1")
        self.assertEqual(second["id"], "i1")

    def test_tenant_lookup_and_settings(self):
        conn = make_memory_db()
        conn.execute("INSERT INTO tenants (id, name, active) VALUES ('t1', 'Tenant 1', 1)")
        conn.execute(
            "INSERT INTO tenant_settings (tenant_id, tax_rate, currency) VALUES ('t1', '0.08', 'USD')"
        )
        self.assertEqual(len(list_active_tenants(conn)), 1)
        self.assertEqual(require_tenant(conn, "t1")["name"], "Tenant 1")
        self.assertEqual(get_tenant_settings(conn, "t1")["currency"], "USD")
        with self.assertRaises(TenantNotFoundError):
            require_tenant(conn, "missing")


if __name__ == "__main__":
    unittest.main()
