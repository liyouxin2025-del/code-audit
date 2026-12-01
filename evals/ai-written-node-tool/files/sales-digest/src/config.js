import fs from "node:fs/promises";
import path from "node:path";

const DEFAULTS = {
  currency: "CNY",
  webhookUrl: null,
  topN: 5,
};

/**
 * Load digest.config.json from the given directory and merge it over the defaults.
 */
export async function loadConfig(dir = process.cwd()) {
  const file = path.join(dir, "digest.config.json");
  try {
    const userConfig = await fs.readJson(file);
    return { ...DEFAULTS, ...userConfig };
  } catch {
    // No config file (or an unreadable one): use the defaults
    return { ...DEFAULTS };
  }
}
