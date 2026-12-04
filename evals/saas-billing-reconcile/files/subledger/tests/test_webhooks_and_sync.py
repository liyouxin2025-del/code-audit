import json
import os
import tempfile
import unittest

from subledger.errors import SignatureError
from subledger.sync_batch import sync_batch
from subledger.webhooks import _SEEN_EVENTS, handle_webhook, sign_payload
from tests.fixtures import TEST_WEBHOOK_SECRET, make_memory_db


class WebhookAndSyncTests(unittest.TestCase):
    def setUp(self):
        _SEEN_EVENTS.clear()

    def test_webhook_records_payment_and_blocks_bad_sig(self):
        conn = make_memory_db()
        conn.execute("INSERT INTO tenants (id, name, active) VALUES ('t1', 'Tenant 1', 1)")
        conn.execute(
            """
            INSERT INTO invoices (
                id, tenant_id, slug, billing_month, currency,
                subtotal_cents, discount_cents, tax_cents, total_cents,
                status, due_at_iso
            ) VALUES ('inv_1', 't1', 's1', '2026-01', 'USD', 1000, 0, 80, 1080, 'open', '2026-02-01T00:00:00Z')
            """
        )
        body = json.dumps(
            {
                "event_id": "evt_001",
                "type": "invoice.paid",
                "data": {"invoice_id": "inv_1", "amount_cents": 1080},
            }
        ).encode("utf-8")
        sig = sign_payload(body, TEST_WEBHOOK_SECRET)

        with self.assertRaises(SignatureError):
            handle_webhook(conn, body, "sha256=bad", TEST_WEBHOOK_SECRET)

        res1 = handle_webhook(conn, body, sig, TEST_WEBHOOK_SECRET)
        res2 = handle_webhook(conn, body, sig, TEST_WEBHOOK_SECRET)
        self.assertEqual(res1["status"], "recorded")
        self.assertEqual(res2["status"], "duplicate")

    def test_sync_batch_single_page(self):
        conn = make_memory_db()
        conn.execute("INSERT INTO tenants (id, name, active) VALUES ('t1', 'Tenant 1', 1)")
        feed = {
            "pages": [
                {
                    "page": 1,
                    "items": [
                        {
                            "external_tx_id": "tx_a",
                            "tenant_id": "t1",
                            "billing_month": "2026-01",
                            "amount_cents": 1080,
                        }
                    ],
                }
            ]
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tmp:
            json.dump(feed, tmp)
            path = tmp.name
        try:
            summary = sync_batch(conn, path)
            self.assertEqual(summary["recorded"], 1)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
