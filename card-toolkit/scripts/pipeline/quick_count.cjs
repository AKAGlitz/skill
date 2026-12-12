// Strict length check for one or more data/expand files, before a full build.
// Usage: node quick_count.cjs <project> <data/xx.cjs | expand/xx.cjs> ... [--all]
// data file: each entry's own strict length vs its target.
// expand file: built card length + this file's addition vs target (the card must have been built once).
// --all: list every row, not only the ones still below target.
const fs = require("fs");
const path = require("path");
const L = require("./lib.cjs");
const { make } = require("./content_report.cjs");

const a = L.args(process.argv.slice(2));
const cfg = L.load(a._[0]);
const { contentLen, target } = make(cfg);
const files = a._.slice(1);
if (!files.length) { console.log("usage: node quick_count.cjs <project> <data/xx.cjs|expand/xx.cjs> ... [--all]"); process.exit(1); }

// Same shape content_report expects from a built entry.
const asEntry = (e) => ({ comment: e.c, category: e.category, constant: !!e.constant, extensions: { [cfg.tagField]: e.tag || "" } });
let card = null;
const built = () => {
  if (card) return card;
  card = new Map();
  if (fs.existsSync(cfg.outPath)) L.readCard(cfg).data.character_book.entries.forEach((e) => card.set(e.comment, e));
  return card;
};

let short = 0;
const row = (len, t, title, note) => {
  const low = t && len < t;
  if (low) short++;
  if (low || a.all) console.log((low ? "SHORT " : "ok    ") + len + "/" + (t || "-") + (low ? " (-" + (t - len) + ")" : "") + " " + title + (note || ""));
};

for (const f of files) {
  const p = path.resolve(cfg.dir, f);
  delete require.cache[require.resolve(p)];
  const mod = require(p);
  console.log("== " + path.relative(cfg.dir, p));
  if (Array.isArray(mod)) {
    mod.forEach((e) => {
      row(contentLen(e.t || ""), target(asEntry(e)), e.c, " | keys " + (e.k || []).length);
      // Before pruning; the build may still drop dead keys, so this is a lower bound check.
      if (!e.constant && (e.k || []).length < cfg.keys.min) { short++; console.log("KEYS  " + (e.k || []).length + "/" + cfg.keys.min + " " + e.c); }
    });
  } else {
    for (const [title, text] of Object.entries(mod)) {
      const e = built().get(title);
      if (!e) { console.log("MISSING title (not in built card): " + title); short++; continue; }
      // If the built card already contains this text, do not count it twice.
      const add = String(text).trim();
      const base = e.content.includes(add.slice(0, 60)) ? e.content : e.content + "\n\n" + add;
      row(contentLen(base), target(e), title, " | +" + contentLen(add));
    }
  }
}
console.log(short ? short + " problems (short text, too few keys or missing title)" : "all at target");
process.exitCode = short ? 1 : 0;
