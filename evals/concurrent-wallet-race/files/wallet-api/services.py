"""Stand-ins for the external services the wallet talks to.

In production these are HTTP calls with typical latencies of 30-80 ms. Here they only wait for a
similar time and record what they were asked to do, so the service can run on its own.
"""
import time

SENT_PAYOUTS = []


def check_coupon_campaign(code):
    """Ask the promotions service whether the campaign behind a coupon is still active."""
    time.sleep(0.05)
    return True


def send_payout(user_id, amount):
    """Ask the payment provider to pay `amount` cents out to the user's bank account."""
    time.sleep(0.05)
    SENT_PAYOUTS.append((user_id, amount))
    return {"status": "accepted"}
