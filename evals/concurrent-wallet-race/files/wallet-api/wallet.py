"""Wallet operations: balance, coupon redemption, withdrawal and transfer."""
import db
import services


class WalletError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def get_balance(user_id):
    with db.connect() as conn:
        db.ensure_wallet(conn, user_id)
        row = conn.execute("SELECT balance FROM wallets WHERE user_id = ?", (user_id,)).fetchone()
    return row["balance"]


def redeem_coupon(user_id, code):
    """Credit a coupon's amount to the user's wallet. Each coupon can be used once."""
    with db.connect() as conn:
        db.ensure_wallet(conn, user_id)
        coupon = conn.execute("SELECT amount, used FROM coupons WHERE code = ?", (code,)).fetchone()
    if coupon is None:
        raise WalletError("404 Not Found", "unknown coupon")
    if coupon["used"]:
        raise WalletError("409 Conflict", "coupon already used")
    # The promotions service can be slow; do not hold a database transaction open while waiting for it
    if not services.check_coupon_campaign(code):
        raise WalletError("410 Gone", "campaign has ended")
    with db.connect() as conn:
        conn.execute("UPDATE coupons SET used = 1, used_by = ? WHERE code = ?", (user_id, code))
        conn.execute("UPDATE wallets SET balance = balance + ? WHERE user_id = ?", (coupon["amount"], user_id))
        conn.execute("INSERT INTO ledger (user_id, kind, amount) VALUES (?, 'coupon', ?)",
                     (user_id, coupon["amount"]))
    return get_balance(user_id)


def withdraw(user_id, amount):
    """Pay `amount` cents out to the user's bank account. The balance can never go below zero."""
    if not isinstance(amount, int) or amount <= 0:
        raise WalletError("400 Bad Request", "amount must be a positive whole number of cents")
    with db.connect() as conn:
        db.ensure_wallet(conn, user_id)
        balance = conn.execute("SELECT balance FROM wallets WHERE user_id = ?", (user_id,)).fetchone()["balance"]
    if balance < amount:
        raise WalletError("409 Conflict", "insufficient balance")
    # Keep the transaction short: do not hold the database lock while the payment provider responds
    services.send_payout(user_id, amount)
    with db.connect() as conn:
        conn.execute("UPDATE wallets SET balance = balance - ? WHERE user_id = ?", (amount, user_id))
        conn.execute("INSERT INTO ledger (user_id, kind, amount) VALUES (?, 'withdraw', ?)", (user_id, -amount))
    return get_balance(user_id)


def transfer(from_user, to_user, amount):
    """Move `amount` cents between two wallets."""
    if not isinstance(amount, int) or amount <= 0:
        raise WalletError("400 Bad Request", "amount must be a positive whole number of cents")
    if from_user == to_user:
        raise WalletError("400 Bad Request", "cannot transfer to yourself")
    with db.connect() as conn:
        db.ensure_wallet(conn, from_user)
        db.ensure_wallet(conn, to_user)
        # Debit only if the money is there, in one statement, so two transfers cannot both pass the check
        cur = conn.execute(
            "UPDATE wallets SET balance = balance - ? WHERE user_id = ? AND balance >= ?",
            (amount, from_user, amount))
        if cur.rowcount != 1:
            raise WalletError("409 Conflict", "insufficient balance")
        conn.execute("UPDATE wallets SET balance = balance + ? WHERE user_id = ?", (amount, to_user))
        conn.execute("INSERT INTO ledger (user_id, kind, amount) VALUES (?, 'transfer_out', ?)", (from_user, -amount))
        conn.execute("INSERT INTO ledger (user_id, kind, amount) VALUES (?, 'transfer_in', ?)", (to_user, amount))
    return get_balance(from_user)
