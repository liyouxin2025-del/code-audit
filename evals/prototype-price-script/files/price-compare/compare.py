"""Compare camera prices across mainland China, Japan and Hong Kong.

Usage:  python compare.py [samples_folder]
"""
import json
import os
import re
import sys

TAX_RATE = 0.13  # import tax on goods bought tax-free in Japan
MARKETS = ("cn", "jp", "hk")
MARKET_NAMES = {"cn": "CN", "jp": "JP", "hk": "HK"}


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def parse_price(text):
    """Turn a price label such as '14,999' or 'HK$ 13,990' into a number."""
    digits = re.sub(r"[^\d]", "", str(text))
    return float(digits)


def load_offers(folder):
    """Return {model: {market: [price, ...]}} from the three market files."""
    offers = {}
    for market in MARKETS:
        for item in load_json(os.path.join(folder, f"{market}.json")):
            try:
                price = parse_price(item["price"])
                offers.setdefault(item["model"], {}).setdefault(market, []).append(price)
            except Exception:
                continue
    return offers


def to_cny(price, market, rates):
    """Landed price in CNY for one offer."""
    if market == "jp":
        return price * rates["JPY"] / 100 * (1 + TAX_RATE)
    if market == "hk":
        return price * rates["HKD"]
    return price


def compare(offers, rates):
    rows = []
    for model, by_market in offers.items():
        if "cn" not in by_market:
            continue
        cn_price = min(by_market["cn"])
        landed = {m: to_cny(min(prices), m, rates) for m, prices in by_market.items()}
        best_market = min(landed, key=landed.get)
        best_price = landed[best_market]
        saving = (cn_price - best_price) / best_price * 100
        rows.append({
            "model": model,
            "cn": cn_price,
            "jp": landed.get("jp"),
            "hk": landed.get("hk"),
            "best": MARKET_NAMES[best_market],
            "saving": f"{saving:.1f}%",
        })
    rows.sort(key=lambda r: r["saving"], reverse=True)
    return rows


def fmt(value):
    return "-" if value is None else f"{value:,.0f}"


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "samples"
    rates = load_json(os.path.join(folder, "rates.json"))
    rows = compare(load_offers(folder), rates)

    print(f"{'model':<24}{'CN':>12}{'JP landed':>12}{'HK landed':>12}  {'best':<6}{'saving':>10}")
    print("-" * 78)
    for r in rows:
        print(f"{r['model']:<24}{fmt(r['cn']):>12}{fmt(r['jp']):>12}{fmt(r['hk']):>12}  "
              f"{r['best']:<6}{r['saving']:>10}")
    print(f"\n{len(rows)} models compared (prices in CNY)")


if __name__ == "__main__":
    main()
