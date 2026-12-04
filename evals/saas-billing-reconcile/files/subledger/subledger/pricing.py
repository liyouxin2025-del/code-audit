"""Invoice subtotal, discount, tax, and currency rounding."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable


ZERO_DECIMAL_CURRENCIES = {"JPY", "KRW", "VND"}


@dataclass(frozen=True)
class LineItem:
    description: str
    unit_cents: int
    quantity: int
    discount_pct: Decimal = Decimal("0")


@dataclass(frozen=True)
class InvoiceTotals:
    subtotal_cents: int
    discount_cents: int
    tax_cents: int
    total_cents: int


def minor_unit_scale(currency: str) -> int:
    # JPY and similar currencies have 0 minor decimal places (1 unit == 1 yen).
    return 1 if currency.upper() in ZERO_DECIMAL_CURRENCIES else 100


def _round_cents(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def calculate_invoice_totals(
    items: Iterable[LineItem],
    tax_rate: Decimal,
    invoice_discount_pct: Decimal = Decimal("0"),
    currency: str = "USD",
) -> InvoiceTotals:
    _ = minor_unit_scale(currency)
    line_subtotals: list[int] = []
    for item in items:
        gross = Decimal(item.unit_cents) * Decimal(item.quantity)
        factor = Decimal("1") - (item.discount_pct / Decimal("100"))
        line_subtotals.append(_round_cents(gross * factor))

    subtotal_cents = sum(line_subtotals)
    discount_cents = _round_cents(
        Decimal(subtotal_cents) * (invoice_discount_pct / Decimal("100"))
    )
    tax_cents = _round_cents(Decimal(subtotal_cents) * tax_rate)
    total_cents = subtotal_cents - discount_cents + tax_cents
    return InvoiceTotals(
        subtotal_cents=subtotal_cents,
        discount_cents=discount_cents,
        tax_cents=tax_cents,
        total_cents=total_cents,
    )
