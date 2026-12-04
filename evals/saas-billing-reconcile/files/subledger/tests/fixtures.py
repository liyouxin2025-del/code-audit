"""Shared test fixtures."""

from subledger.db import connect, init_db

TEST_WEBHOOK_SECRET = "test-webhook-secret-for-unit-tests-only"


def make_memory_db():
    conn = connect(":memory:")
    init_db(conn)
    return conn
