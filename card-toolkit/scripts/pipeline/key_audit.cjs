// Usage: node key_audit.cjs <project|card.json> [--turns turns.json] [--scan-depth 2] [--max-depth 0] [-v]
const fs = require("fs");
const path = require("path");
const L = require("./lib.cjs");

const a = L.args(process.argv.slice(2));
const target = path.resolve(a._[0] || ".");
const standalone = fs.statSync(target).isFile();
const read = (file) => JSON.parse(fs.readFileSync(file, "utf8").replace(/^\uFEFF/, ""));
const cfg = standalone ? { ...L.DEF, dir: path.dirname(target), keys: { ...L.DEF.keys, failOnDead: false } } : L.load(target);
const imported = standalone ? read(target) : L.readCard(cfg);
const card = { data: imported.data ?? imported };
const rows = card.data.character_book?.entries;
if (!rows) throw new Error("World book entries are missing");
const allEntries = (Array.isArray(rows) ? rows : Object.values(rows)).map(L.rpHubEntry);
const es = allEntries.filter((e) => e.enabled !== false);
const v = !!a.v;
const opening = L.decodeOpening(L.openingOf(cfg, card));
const consts = es.filter((e) => e.constant), dyn = es.filter((e) => !e.constant);
const knownTexts = [
  ...consts.map((e) => e.content), card.data.personality || "", opening,
  ...(card.data.alternate_greetings || []),
].map((text) => String(text).toLowerCase());
const dynamicTexts = dyn.map((entry) => String(entry.content ?? "").toLowerCase());
let bad = 0;

function nonNegative(value, fallback) {
  const n = Number(value ?? fallback);
  return Number.isFinite(n) ? Math.max(n, 0) : fallback;
}
const globalDepth = nonNegative(a["scan-depth"] ?? cfg.scanDepth, 2);
const maxDepth = nonNegative(a["max-depth"] ?? cfg.maxDepth, 0);
function scanDepth(entry) {
  const depth = nonNegative(entry.scanDepth, globalDepth);
  return maxDepth > 0 ? Math.min(depth, maxDepth) : depth;
}
const probability = (entry) => entry.useProbability ? Math.min(100, nonNegative(entry.probability, 100)) : 100;

const matchKey = (entry, key, text) => {
  try { return L.hit(entry, key, text); } catch { return false; }
};
const matches = (entry, text) => (entry.keys || []).some((key) => matchKey(entry, key, text));

// 1. Reject broken or empty matches. Suggest replaying long scans that can restart mid-message.
for (const entry of dyn) {
  if (!scanDepth(entry)) { bad++; console.log("SCAN DEPTH 0", entry.comment); }
  if (!entry.keys.some(key => String(key ?? "").trim())) { bad++; console.log("NO KEYWORDS", entry.comment); }
  if (probability(entry) === 0) console.log("WARN PROBABILITY 0", entry.comment);
}
dyn.filter(L.useRx).forEach((e) => (e.keys || []).forEach((k) => {
  try {
    const re = L.rx(k);
    if (re.test("")) { bad++; console.log("EMPTY REGEX MATCH", e.comment); }
    if ((!re.source.startsWith("^") || re.multiline) && /\(\?=\[\\s\\S\]\*|\(\?=\.\*/.test(re.source)) {
      console.log("WARN check scan cost", e.comment);
    }
  } catch (err) { bad++; console.log("BAD REGEX", e.comment, err.message); }
}));

// 2. Simulated turns also confirm intentional player-only triggers.
const tp = a.turns ? path.resolve(a.turns) : path.join(cfg.dir, "turns.json");
const pulls = [];
const covered = new Set();
const testedKeys = new Map();
if (a.turns || fs.existsSync(tp)) {
  const titles = new Set(allEntries.map((entry) => entry.comment));
  read(tp).forEach((row) => {
    const { name, messages, roles, expect = [], exclude = [], draw = 0 } = Array.isArray(row)
      ? { name: row[0], messages: [row[1]] } : { ...row, ...row.atMaxDepth?.[maxDepth] };
    if (![messages, expect, exclude].every((values) => Array.isArray(values) && values.every((value) => typeof value === "string"))) {
      throw new Error("turn messages, expect and exclude must be arrays of strings: " + name);
    }
    if (typeof draw !== "number" || draw < 0 || draw >= 100) throw new Error("turn draw must be in [0, 100): " + name);
    if (roles && (!Array.isArray(roles) || roles.length !== messages.length
      || roles.some(role => !["user", "assistant", "system"].includes(role)))) throw new Error("invalid turn roles: " + name);
    const chat = [];
    messages.forEach((content, i) => {
      const role = roles?.[i];
      if (role === "system") return;
      const last = chat.at(-1);
      if (role && last?.role === role) last.content = [last.content, content].filter(Boolean).join("\n\n");
      else chat.push({ role, content });
    });
    const windows = new Map();
    const got = dyn.filter((entry) => {
      const depth = scanDepth(entry);
      if (!depth || !(draw < probability(entry))) return false;
      if (!windows.has(depth)) windows.set(depth, chat.slice(-depth).map(message => message.content).join("\n"));
      const text = windows.get(depth);
      if (L.useRx(entry)) return matches(entry, text);
      const hits = (entry.keys || []).filter((key) => matchKey(entry, key, text));
      if (!hits.length) return false;
      if (!testedKeys.has(entry)) testedKeys.set(entry, new Set());
      hits.forEach((key) => testedKeys.get(entry).add(key));
      return true;
    });
    got.forEach((entry) => covered.add(entry));
    const active = [...consts, ...got];
    const activeTitles = new Set(active.map((entry) => entry.comment));
    for (const [wanted, checks] of [[true, expect], [false, exclude]]) {
      for (const title of checks) {
        if (!titles.has(title) || activeTitles.has(title) !== wanted) {
          bad++;
          console.log("TURN", name, !titles.has(title) ? "unknown title" : wanted ? "missing" : "unexpected", title);
        }
      }
    }
    pulls.push(got.length);
    console.log("turn", name, "->", got.length, "| chars", active.reduce((sum, entry) => sum + (entry.content || "").length, 0));
    if (v) got.forEach((e) => console.log("     ", e.comment));
  });
} else console.log("no turns.json, simulated turns skipped");

// 3. Plain keys: source tier, length, count.
const tier = { A: 0, C: 0, D: 0 }, unverified = [], long = [], few = [], tiny = [];
dyn.forEach((entry, index) => {
  if (L.useRx(entry)) return;
  const keys = entry.keys || [];
  if (keys.length < cfg.keys.min) few.push(keys.length + " " + entry.comment + " | " + keys.join("、"));
  for (const key of keys) {
    const normalized = String(key ?? "").trim().toLowerCase(), len = [...normalized].length;
    const label = entry.comment + " | " + key;
    const observed = testedKeys.get(entry)?.has(key);
    const t = observed || (normalized && knownTexts.some((text) => text.includes(normalized))) ? "A"
      : normalized && dynamicTexts.some((text, other) => index !== other && text.includes(normalized)) ? "C" : "D";
    tier[t]++;
    if (t === "D") unverified.push(label);
    if (len === 1 || /^[a-z]{2,3}$/i.test(normalized)) tiny.push(label);
    if (len > cfg.keys.maxLen) long.push(label);
  }
});
if (cfg.keys.failOnDead) bad += unverified.length;

// 4. Time-anchor isolation: own code fires; guest origin and neighbour codes do not.
const A = cfg.anchor;
if (A) {
  const fill = (s, code) => s.split("{code}").join(code);
  dyn.filter((e) => scanDepth(e) > 0 && new RegExp(A.titlePattern).test(e.comment)).forEach((e) => {
    const m = e.comment.match(new RegExp(A.codePattern));
    if (!m) { bad++; console.log("ANCHOR no code in title", e.comment); return; }
    const code = m[1];
    const r = {
      own: matches(e, fill(A.own, code)),
      guest: A.guest ? matches(e, fill(A.guest, code)) : false,
      neighbour: A.neighbour ? matches(e, fill(A.neighbour, code)) : false,
    };
    if (!r.own || r.guest || r.neighbour) { bad++; console.log("ANCHOR", e.comment, JSON.stringify(r)); }
  });
}

console.log("dynamic", dyn.length, "| constant", consts.length, "| regex entries", dyn.filter(L.useRx).length);
console.log("plain keys tier A", tier.A, "C", tier.C, "D", tier.D, "| keys >" + cfg.keys.maxLen + " chars", long.length, "| entries with <" + cfg.keys.min + " keys", few.length);
if (tiny.length) console.log("WARN high-collision 1-char or short ASCII keys:", tiny.length);
if (pulls.length) {
  console.log("avg pulls per simulated turn", (pulls.reduce((x, y) => x + y, 0) / pulls.length).toFixed(1));
  console.log("dynamic entries observed", covered.size + "/" + dyn.length, "| not covered by these cases", dyn.length - covered.size);
  if (v) for (const entry of dyn.filter(entry => !covered.has(entry))) console.log("    NOT COVERED", entry.comment);
}
if (v || unverified.length) { console.log("-- unverified (tier D)"); unverified.forEach((x) => console.log("   ", x)); }
if (v && tiny.length) { console.log("-- high-collision tiny keys"); tiny.forEach((x) => console.log("   ", x)); }
if (v) { console.log("-- long"); long.forEach((x) => console.log("   ", x)); console.log("-- few"); few.forEach((x) => console.log("   ", x)); }
console.log(bad ? "FAIL " + bad : "AUDIT OK");
process.exitCode = bad ? 1 : 0;
