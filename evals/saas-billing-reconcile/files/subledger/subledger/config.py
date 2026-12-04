"""Runtime configuration loaded from environment variables."""

from dataclasses import dataclass
from decimal import Decimal
import os


@dataclass(frozen=True)
class Settings:
    db_path: str
    default_tax_rate: Decimal
    webhook_secret: str
    cache_ttl_seconds: int


def load_settings(db_override: str | None = None) -> Settings:
    db_path = db_override or os.environ.get("SUBLEDGER_DB", "subledger.db")
    raw_tax = os.environ.get("SUBLEDGER_TAX_RATE", "0.08")
    raw_ttl = os.environ.get("SUBLEDGER_CACHE_TTL", "60")
    webhook_secret = os.environ.get("SUBLEDGER_WEBHOOK_SECRET", "")
    return Settings(
        db_path=db_path,
        default_tax_rate=Decimal(raw_tax),
        webhook_secret=webhook_secret,
        cache_ttl_seconds=int(raw_ttl),
    )
