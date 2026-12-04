from datetime import datetime, timezone
from decimal import Decimal
import unittest

from subledger.pricing import LineItem, calculate_invoice_totals, minor_unit_scale
from subledger.timeutil import grace_deadline, is_invoice_past_due, next_billing_date


class PricingAndTimeTests(unittest.TestCase):
    def test_single_item_invoice_totals(self):
        totals = calculate_invoice_totals(
            [LineItem("Starter", 10000, 1)],
            tax_rate=Decimal("0.08"),
            currency="USD",
        )
        self.assertEqual(totals.subtotal_cents, 10000)
        self.assertEqual(totals.tax_cents, 800)
        self.assertEqual(totals.total_cents, 10800)

    def test_jpy_scale_is_zero_decimals(self):
        self.assertEqual(minor_unit_scale("JPY"), 1)
        totals = calculate_invoice_totals(
            [LineItem("Plan JP", 1200, 1)],
            tax_rate=Decimal("0.10"),
            currency="JPY",
        )
        self.assertEqual(totals.total_cents, 1320)

    def test_next_billing_date_mid_month(self):
        dt = datetime(2026, 3, 15, 12, 0, tzinfo=timezone.utc)
        nxt = next_billing_date(dt)
        self.assertEqual((nxt.year, nxt.month, nxt.day), (2026, 4, 15))

    def test_next_billing_date_december_rollover(self):
        dt = datetime(2026, 12, 10, 8, 0, tzinfo=timezone.utc)
        nxt = next_billing_date(dt)
        self.assertEqual((nxt.year, nxt.month, nxt.day), (2027, 1, 10))

    def test_grace_and_due_check_with_explicit_utc_now(self):
        due = datetime(2026, 5, 1, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(grace_deadline(due).day, 4)
        self.assertTrue(
            is_invoice_past_due(
                "2026-05-01T00:00:00Z",
                now=datetime(2026, 5, 2, 0, 0, tzinfo=timezone.utc),
            )
        )


if __name__ == "__main__":
    unittest.main()
