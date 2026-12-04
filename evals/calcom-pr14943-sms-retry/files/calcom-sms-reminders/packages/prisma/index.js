let rows = [];
let profiles = [];

function matchesCondition(row, where) {
  if (!where) return true;
  if (Array.isArray(where.OR)) {
    const orMatched = where.OR.some((clause) => matchesCondition(row, clause));
    if (!orMatched) return false;
  }
  for (const [key, expected] of Object.entries(where)) {
    if (key === "OR") continue;
    const actual = row[key];
    if (expected !== null && typeof expected === "object" && !(expected instanceof Date)) {
      if ("lte" in expected && !(String(actual) <= String(expected.lte))) return false;
      if ("gt" in expected && !(Number(actual) > Number(expected.gt))) return false;
    } else if (actual !== expected) {
      return false;
    }
  }
  return true;
}

function projectRow(row, select) {
  const clone = structuredClone(row);
  if (!select) return clone;
  const out = {};
  for (const [k, v] of Object.entries(select)) {
    if (v) out[k] = clone[k];
  }
  return out;
}

const prisma = {
  __reset(initialRows = [], initialProfiles = []) {
    rows = structuredClone(initialRows);
    profiles = structuredClone(initialProfiles);
  },
  __getAll() {
    return structuredClone(rows);
  },
  workflowReminder: {
    async deleteMany({ where }) {
      await Promise.resolve();
      const before = rows.length;
      rows = rows.filter((r) => !matchesCondition(r, where));
      return { count: before - rows.length };
    },
    async findMany({ where, select }) {
      await Promise.resolve();
      return rows.filter((r) => matchesCondition(r, where)).map((r) => projectRow(r, select));
    },
    async update({ where, data }) {
      await Promise.resolve();
      const idx = rows.findIndex((r) => r.id === where.id);
      if (idx === -1) {
        throw new Error(`Record to update not found: ${where.id}`);
      }
      const current = rows[idx];
      const next = { ...current };
      for (const [k, v] of Object.entries(data)) {
        if (v !== null && typeof v === "object" && "increment" in v) {
          next[k] = Number(current[k] ?? 0) + Number(v.increment);
        } else {
          next[k] = v;
        }
      }
      rows[idx] = next;
      return structuredClone(next);
    },
  },
  profile: {
    async findFirst({ where }) {
      await Promise.resolve();
      const match = profiles.find((p) => p.userId === where?.userId);
      return match ? structuredClone(match) : null;
    },
  },
};

export default prisma;
