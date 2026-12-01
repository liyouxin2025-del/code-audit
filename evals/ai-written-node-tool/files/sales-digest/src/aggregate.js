import { lookupRegionName } from "./regions.js";

/**
 * Group orders by region.
 * Returns { [regionName]: { orders: number, amount: number } }.
 */
export async function aggregate(rows) {
  const totals = {};

  rows.forEach(async (row) => {
    const region = await lookupRegionName(row.region);
    if (!totals[region]) {
      totals[region] = { orders: 0, amount: 0 };
    }
    totals[region].orders += 1;
    totals[region].amount += Number(row.amount);
  });

  return totals;
}
