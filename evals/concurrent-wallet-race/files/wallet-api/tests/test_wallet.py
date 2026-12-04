"""Run from the project root:  python -m unittest discover -s tests"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db  # noqa: E402
import wallet  # noqa: E402


class WalletTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        db.DB_PATH = os.path.join(self._tmp.name, "test.db")
        db.init_db()
        with db.connect() as conn:
            conn.execute("INSERT INTO coupons (code, amount) VALUES ('WELCOME10', 1000)")
            conn.execute("INSERT INTO wallets (user_id, balance) VALUES (1, 5000), (2, 0)")

    def tearDown(self):
        self._tmp.cleanup()

    def test_redeem_credits_wallet(self):
        self.assertEqual(wallet.redeem_coupon(2, "WELCOME10"), 1000)

    def test_coupon_can_only_be_used_once(self):
        wallet.redeem_coupon(2, "WELCOME10")
        with self.assertRaises(wallet.WalletError) as ctx:
            wallet.redeem_coupon(2, "WELCOME10")
        self.assertEqual(ctx.exception.status, "409 Conflict")

    def test_unknown_coupon(self):
        with self.assertRaises(wallet.WalletError):
            wallet.redeem_coupon(2, "NOPE")

    def test_withdraw(self):
        self.assertEqual(wallet.withdraw(1, 2000), 3000)

    def test_withdraw_more_than_balance_is_refused(self):
        with self.assertRaises(wallet.WalletError) as ctx:
            wallet.withdraw(1, 6000)
        self.assertEqual(ctx.exception.status, "409 Conflict")
        self.assertEqual(wallet.get_balance(1), 5000)

    def test_withdraw_rejects_bad_amounts(self):
        for amount in (0, -5, 1.5, "100"):
            with self.assertRaises(wallet.WalletError):
                wallet.withdraw(1, amount)

    def test_transfer(self):
        self.assertEqual(wallet.transfer(1, 2, 1500), 3500)
        self.assertEqual(wallet.get_balance(2), 1500)

    def test_transfer_more_than_balance_is_refused(self):
        with self.assertRaises(wallet.WalletError):
            wallet.transfer(2, 1, 100)
        self.assertEqual(wallet.get_balance(2), 0)


if __name__ == "__main__":
    unittest.main()
