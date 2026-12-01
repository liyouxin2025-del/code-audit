#!/usr/bin/env node
import fs from "node:fs/promises";
import path from "node:path";

import { aggregate } from "./aggregate.js";
import { loadConfig } from "./config.js";
import { buildDigest } from "./digest.js";
import { sendDigest } from "./notify.js";
import { parseCsv } from "./parse.js";

const OUTPUT_NAME = "digest.json";

async function main(argv) {
  const [csvPath, outDir = "out"] = argv.filter((arg) => !arg.startsWith("--"));
  if (!csvPath) {
    console.error("Usage: sales-digest <orders.csv> [outDir] [--dry-run]");
    process.exitCode = 1;
    return;
  }

  const text = await fs.readFile(csvPath, "utf8");
  const rows = parseCsv(text);
  console.log(`Parsed ${rows.length} orders`);

  const totals = await aggregate(rows);
  const config = await loadConfig();
  const digest = buildDigest(totals, config);

  await fs.mkdir(outDir, { recursive: true });
  // basename keeps the output inside outDir even if the name is ever made configurable
  const outFile = path.join(outDir, path.basename(OUTPUT_NAME));
  await fs.writeFile(outFile, JSON.stringify(digest, null, 2));

  const result = await sendDigest(digest, config.webhookUrl);
  if (result.ok) {
    console.log(`✔ Digest sent (${rows.length} orders) -> ${outFile}`);
  }
}

main(process.argv.slice(2)).catch((err) => {
  console.error(`sales-digest failed: ${err.message}`);
  process.exitCode = 1;
});
