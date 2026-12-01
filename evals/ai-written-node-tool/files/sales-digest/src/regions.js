import fs from "node:fs/promises";

const REGIONS_FILE = new URL("../data/regions.json", import.meta.url);

let cache;

/** Map a region code such as "E" to its display name. Unknown codes are returned unchanged. */
export async function lookupRegionName(code) {
  cache ??= fs.readFile(REGIONS_FILE, "utf8").then(JSON.parse);
  const names = await cache;
  return names[code] ?? code;
}
