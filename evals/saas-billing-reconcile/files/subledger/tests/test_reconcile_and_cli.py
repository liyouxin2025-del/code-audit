import json
import os
import tempfile
import unittest

from subledger.cli import main
from subledger.dispatch import ReportFormatter
from subledger.errors import ValidationError
from subledger.reconcile import reconcile_month
from tests.fixtures import make_memory_db


class ReconcileAndCliTests(unittest.TestCase):
    def test_reconcile_and_formatters(self):
        conn = make_memory_db()
        conn.execute("INSERT INTO tenants (id, name, active) VALUES ('t1', 'Acme', 1)")
        conn.execute(
            "INSERT INTO tenant_settings (tenant_id, tax_rate, currency) VALUES ('t1', '0.08', 'USD')"
        )
        conn.execute(
            """
            INSERT INTO invoices (
                id, tenant_id, slug, billing_month, currency,
                subtotal_cents, discount_cents, tax_cents, total_cents,
                status, due_at_iso
            ) VALUES ('i1', 't1', 's1', '2026-01', 'USD', 1000, 0, 80, 1080, 'paid', '2026-02-01T00:00:00Z')
            """
        )
        report = reconcile_month(conn, "2026-01")
        self.assertEqual(report["tenant_count"], 1)
        fmt = ReportFormatter()
        self.assertIn("Acme", fmt.render(report, "csv"))
        self.assertEqual(json.loads(fmt.render(report, "json"))["status"], "ok")
        with self.assertRaises(ValidationError):
            fmt.render(report, "xml")

    def test_cli_seed_and_reconcile(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            self.assertEqual(main(["--db", db_path, "seed-demo"]), 0)
            self.assertEqual(main(["--db", db_path, "reconcile", "--month", "2026-01"]), 0)


if __name__ == "__main__":
    unittest.main()
