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
# A number such as 14,999 or 13,990.00 inside a label like "HK$ 13,990.00" or "248,000円"
PRICE = re.compile(r"\d[\d,]*(?:\.\d+)?")


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def parse_price(text):
    """Return the number in a price label, or None when the label holds no price."""
    match = PRICE.search(str(text))
    return float(match.group(0).replace(",", "")) if match else None


def load_offers(folder):
    """Return ({model: {market: [price, ...]}}, [skipped offers])."""
    offers, skipped = {}, []
    for market in MARKETS:
        for item in load_json(os.path.join(folder, f"{market}.json")):
            price = parse_price(item.get("price"))
            if price is None:
                skipped.append(f"{MARKET_NAMES[market]} {item.get('model')}: {item.get('price')!r}")
                continue
            offers.setdefault(item["model"], {}).setdefault(market, []).append(price)
    return offers, skipped


def jp_to_cny(price, rates):
    # rates["JPY"] is quoted per 100 yen
    return price * rates["JPY"] / 100 * (1 + TAX_RATE)


def hk_to_cny(price, rates):
    return price * rates["HKD"]


CONVERT = {"cn": lambda price, rates: price, "jp": jp_to_cny, "hk": hk_to_cny}


def compare(offers, rates):
    rows, no_cn = [], []
    for model, by_market in offers.items():
        landed = {m: CONVERT[m](min(prices), rates) for m, prices in by_market.items()}
        if "cn" not in landed:
            no_cn.append(model)
            continue
        best_market = min(landed, key=landed.get)
        saving = (landed["cn"] - landed[best_market]) / landed["cn"] * 100
        rows.append({
            "model": model,
            "cn": landed["cn"],
            "jp": landed.get("jp"),
            "hk": landed.get("hk"),
            "best": MARKET_NAMES[best_market],
            "saving": saving,
        })
    rows.sort(key=lambda r: r["saving"], reverse=True)
    return rows, no_cn


def fmt(value):
    return "-" if value is None else f"{value:,.0f}"


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "samples"
    rates = load_json(os.path.join(folder, "rates.json"))
    offers, skipped = load_offers(folder)
    rows, no_cn = compare(offers, rates)

    print(f"{'model':<24}{'CN':>12}{'JP landed':>12}{'HK landed':>12}  {'best':<6}{'saving':>10}")
    print("-" * 78)
    for r in rows:
        print(f"{r['model']:<24}{fmt(r['cn']):>12}{fmt(r['jp']):>12}{fmt(r['hk']):>12}  "
              f"{r['best']:<6}{r['saving']:>9.1f}%")
    print(f"\n{len(rows)} models compared (prices in CNY)")
    for line in skipped:
        print(f"skipped offer with no price: {line}", file=sys.stderr)
    for model in no_cn:
        print(f"not compared, no CN price: {model}", file=sys.stderr)


if __name__ == "__main__":
    main()
