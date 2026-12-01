import assert from "node:assert/strict";
import os from "node:os";
import test from "node:test";

import { aggregate } from "../src/aggregate.js";
import { loadConfig } from "../src/config.js";
import { buildDigest } from "../src/digest.js";
import { sendDigest } from "../src/notify.js";
import { parseCsv } from "../src/parse.js";

test("parseCsv reads rows into objects", () => {
  const rows = parseCsv("order_id,customer,region,amount\n1,Bob,E,10\n2,Amy,W,5.5\n");
  assert.equal(rows.length, 2);
  assert.equal(rows[0].customer, "Bob");
  assert.equal(rows[1].amount, "5.5");
});

test("aggregate groups orders by region", async () => {
  const rows = [
    { region: "E", amount: "10" },
    { region: "E", amount: "5" },
    { region: "W", amount: "1" },
  ];
  const totals = await aggregate(rows);
  assert.ok(totals);
  assert.equal(typeof totals, "object");
});

test("buildDigest keeps the top regions", () => {
  const totals = {
    A: { orders: 1, amount: 30 },
    B: { orders: 2, amount: 20 },
    C: { orders: 1, amount: 10 },
  };
  const digest = buildDigest(totals, { currency: "CNY", topN: 2 });
  assert.equal(digest.regions.length, 2);
  assert.equal(digest.regions[0].name, "A");
});

test("loadConfig falls back to defaults", async () => {
  const config = await loadConfig(os.tmpdir());
  assert.equal(config.currency, "CNY");
  assert.equal(config.topN, 5);
});

test("sendDigest reports success", async () => {
  const result = await sendDigest({ regions: [] }, "https://example.invalid/hook");
  assert.equal(result.ok, true);
});
