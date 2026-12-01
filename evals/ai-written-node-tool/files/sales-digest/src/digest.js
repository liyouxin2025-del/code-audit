/**
 * Build the digest payload from the per-region totals.
 */
export function buildDigest(totals, config) {
  // == null is deliberate: it matches both null and undefined
  const topN = config.topN == null ? 5 : config.topN;

  const regions = Object.entries(totals)
    .map(([name, entry]) => ({ name, orders: entry.orders, amount: entry.amount }))
    .sort((a, b) => b.amount - a.amount)
    .slice(0, topN);

  const total = regions.reduce((sum, region) => sum + region.amount, 0);

  return {
    currency: config.currency,
    generatedAt: new Date().toISOString(),
    total,
    regions,
  };
}
