// Print and check fact sheets in <project>/facts/*.cjs.
// Usage: node facts.cjs <project> [--name 正则] [--topic 正则] [--src 正则] [--check]
// Name/topic/src filters are read from the query file when given as @file (keeps Chinese off the command line):
//   node facts.cjs <project> @query.cjs   -> uses module.exports.facts = { name, topic, src }
// --check: every row needs t and src, src must be a known code, where must point to an existing sources/ line.
const fs = require("fs");
const path = require("path");
const L = require("./lib.cjs");

const a = L.args(process.argv.slice(2));
const cfg = L.load(a._[0]);
const KNOWN = cfg.factSources || ["萌娘", "PMW", "小说", "广播剧", "漫画", "游戏", "MR", "用户"];
// Sources that are not main canon: prose using them must say where the scene comes from.
const SIDE = cfg.factSideSources || ["MR", "游戏"];

let f = { name: a.name, topic: a.topic, src: a.src };
const at = a._.find((x) => x.startsWith("@"));
if (at) {
  const qp = path.resolve(cfg.dir, at.slice(1));
  delete require.cache[require.resolve(qp)];
  f = { ...f, ...(require(qp).facts || {}) };
}
const re = (s) => (s && s !== true ? new RegExp(s) : null);
const nameRe = re(f.name), topicRe = re(f.topic), srcRe = re(f.src);

const dir = path.join(cfg.dir, "facts");
if (!fs.existsSync(dir)) { console.log("no facts/ folder in " + cfg.dir); process.exit(1); }
const lineCache = new Map();
const srcLines = (file) => {
  if (!lineCache.has(file)) {
    const p = path.join(cfg.dir, file);
    lineCache.set(file, fs.existsSync(p) ? fs.readFileSync(p, "utf8").split(/\r?\n/) : null);
  }
  return lineCache.get(file);
};

let bad = 0, rows = 0;
const err = (...m) => { bad++; console.log("BAD", ...m); };
for (const file of fs.readdirSync(dir).filter((x) => x.endsWith(".cjs") && !x.startsWith("_")).sort()) {
  const p = path.join(dir, file);
  delete require.cache[require.resolve(p)];
  const sheet = require(p);
  const label = sheet.name || file;
  if (nameRe && !nameRe.test(label) && !(sheet.aliases || []).some((x) => nameRe.test(x))) continue;
  const facts = (sheet.facts || []).filter((x) => (!topicRe || topicRe.test(x.topic || "")) && (!srcRe || srcRe.test(x.src || "")));
  if (!a.check) console.log("##### " + label + (sheet.aliases && sheet.aliases.length ? " (" + sheet.aliases.join("、") + ")" : "") + " | " + facts.length + " rows");
  facts.forEach((x, i) => {
    rows++;
    if (a.check) {
      const id = file + " #" + i;
      if (!x.t || !x.src) return err(id, "needs t and src");
      if (!KNOWN.includes(x.src)) err(id, "unknown src " + x.src);
      if (x.src !== "用户") {
        const m = /^(.+?):(\d+)$/.exec(x.where || "");
        if (!m) return err(id, "where should be sources/<file>.txt:<line>");
        const ls = srcLines(m[1]);
        if (!ls) return err(id, "missing file " + m[1]);
        if (+m[2] < 1 || +m[2] > ls.length) err(id, "line out of range " + x.where);
      }
      if (L.KANA.test(x.t)) err(id, "kana in t");
      return;
    }
    const side = SIDE.includes(x.src) ? " [支线:" + x.src + "]" : "";
    console.log("- [" + (x.topic || "-") + "|" + x.src + "]" + side + " " + x.t + (x.note ? "  // " + x.note : ""));
  });
  if (!a.check && (sheet.unknown || []).length) console.log("  未知(不编): " + sheet.unknown.join("；"));
}
if (a.check) console.log(bad ? bad + " problems in " + rows + " rows" : "FACTS OK (" + rows + " rows)");
process.exitCode = bad ? 1 : 0;
