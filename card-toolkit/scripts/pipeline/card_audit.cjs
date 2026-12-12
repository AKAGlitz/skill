// Standalone static + keyword-collision audit for any built chara_card_v2 JSON (including legacy cards).
// Usage: node card_audit.cjs <card.json> [out_report.txt]
const fs = require("fs");
const path = require("path");
const L = require("./lib.cjs");

const cardPath = process.argv[2];
if (!cardPath) {
  console.error("usage: node card_audit.cjs <card.json> [out_report.txt]");
  process.exit(1);
}
const card = JSON.parse(fs.readFileSync(path.resolve(cardPath), "utf8"));
const d = card.data || card;
const rawEntries = (d.character_book && d.character_book.entries) || [];
const E = Array.isArray(rawEntries) ? rawEntries : Object.values(rawEntries);
const enabled = (e) => e.enabled !== false && e.disable !== true && e.disabled !== true;
const wrappedRegex = (key) => {
  if (typeof key !== "string" || !key.startsWith("/")) return false;
  const slash = key.lastIndexOf("/");
  if (slash <= 0 || !/^[dgimsuvy]*$/.test(key.slice(slash + 1))) return false;
  try { L.rx(key); return true; } catch (_) { return false; }
};
const positions = new Set(["system_top", "before_char", "after_char", "at_depth", "user_top", "user_bottom", "assistant_top"]);
const S = (d.extensions && d.extensions.regex_scripts) || d.regex_scripts || [];

const out = [];
let fail = 0;
const P = (lv, msg) => {
  if (lv === "ERR") fail++;
  out.push(`[${lv}] ${msg}`);
};

if (card.spec !== "chara_card_v2") P("WARN", `card.spec is ${JSON.stringify(card.spec)} (expected "chara_card_v2")`);
P("INFO", `name=${JSON.stringify(d.name)} entries=${E.length} constant=${E.filter((e) => e.constant && e.enabled !== false).length} regexScripts=${S.length}`);

// 1. Regex scripts check
S.forEach((s, i) => {
  const name = s.name || s.scriptName || `#${i}`;
  const repl = s.replacement !== undefined ? s.replacement : (s.replaceString || "");
  try { L.displayRegex(s); } catch (e) { P("ERR", `regex_script [${name}] invalid: ${e.message}`); }
  const badDollars = [...repl.matchAll(/\$(.?)/g)].map((m) => m[0]).filter((x) => !/^\$(?:\$|[1-9])$/.test(x));
  if (badDollars.length) P("ERR", `regex_script [${name}] risky $ in replacement: ${JSON.stringify(badDollars)}`);
  if (!/^\s*<!doctype/i.test(repl)) {
    for (const m of repl.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/gi)) {
      if (m[1].includes("<")) P("ERR", `regex_script [${name}] raw '<' inside <style> (sanitizer drops style block)`);
    }
  } else {
    const cjk = (repl.match(/[\u4e00-\u9fff]/g) || []).length;
    if (cjk) P("ERR", `opening regex_script [${name}] contains ${cjk} unescaped CJK chars`);
    for (const m of repl.matchAll(/<script>([\s\S]*?)<\/script>/g)) {
      try { new Function(m[1]); } catch (e) { P("ERR", `opening <script> syntax error in [${name}]: ${e.message}`); }
    }
  }
});

// 2. Worldbook entries check
const titleMap = new Map();
E.forEach((e, i) => {
  if (!enabled(e)) return;
  const position = e.position ?? "before_char";
  if (!positions.has(position)) P("ERR", `invalid position #${i} [${e.comment}]: ${position}`);
  if (position === "at_depth" && (!Number.isInteger(e.depth) || e.depth < 0)) P("ERR", `at_depth requires nonnegative integer depth #${i} [${e.comment}]`);
  for (const [a, b] of [["order", "insertion_order"], ["scanDepth", "scan_depth"], ["useRegex", "use_regex"]]) {
    if (Object.hasOwn(e, a) && Object.hasOwn(e, b) && e[a] !== e[b]) P("ERR", `conflicting aliases ${a}/${b} #${i} [${e.comment}]`);
  }
  titleMap.set(e.comment, [...(titleMap.get(e.comment) || []), i]);
  if (!e.content || !e.content.trim()) P("ERR", `empty content #${i} [${e.comment}]`);
  const sd = e.scanDepth ?? e.scan_depth;
  if (!e.constant && sd === 0) P("ERR", `scanDepth=0 on non-constant #${i} [${e.comment}] (never triggers in RP Hub)`);
  const ks = e.keys || [];
  if (!e.constant && !ks.length) P("ERR", `no keys on non-constant #${i} [${e.comment}]`);
  const seen = new Set();
  ks.forEach((k) => {
    if (typeof k !== "string" || !k.trim()) P("ERR", `empty key in #${i} [${e.comment}]`);
    else if (/[,，]/.test(k) && !((e.useRegex ?? e.use_regex) && wrappedRegex(k))) P("ERR", `unprotected comma in key #${i} [${e.comment}]: ${k}`);
    if (seen.has(k)) P("WARN", `duplicate key in #${i} [${e.comment}]: ${k}`);
    seen.add(k);
    if (!e.constant && !(e.useRegex || e.use_regex)) {
      const t = k.trim();
      if ([...t].length === 1 || /^[a-z]{2,3}$/i.test(t)) {
        P("WARN", `high-collision short key in #${i} [${e.comment}]: "${t}"`);
      }
    }
    if (e.useRegex || e.use_regex) {
      try {
        const rx = L.rx(k);
        if (rx.test("")) P("ERR", `regex key matches empty string in #${i} [${e.comment}]: ${k}`);
      } catch (err) {
        P("ERR", `regex key invalid in #${i} [${e.comment}]: ${k} (${err.message})`);
      }
    }
  });
  const allText = `${e.comment} ${ks.join(" ")} ${e.content}`;
  if (L.KANA.test(allText)) {
    const m = [...new Set(allText.match(/[\u3040-\u30ff\u31f0-\u31ff\uff66-\uff9f]+/g) || [])];
    P("WARN", `kana/katakana-dot in #${i} [${e.comment}]: ${m.slice(0, 6).join(", ")}`);
  }
  const trads = [...new Set([...allText].filter((c) => L.TRAD.includes(c)))];
  if (trads.length) P("WARN", `traditional chars in #${i} [${e.comment}]: ${trads.join("")}`);
});
for (const [t, idxs] of titleMap.entries()) {
  if (idxs.length > 1) P("WARN", `duplicate enabled title "${t}" at #${idxs.join(", #")}`);
}

// 3. Check raw first_mes triggering
const fm = String(d.first_mes || "");
const fmHits = E.filter((e) => enabled(e) && !e.constant && (e.scanDepth ?? e.scan_depth ?? 2) > 0 && (e.keys || []).some((k) => {
  try { return k && L.hit(e, k, fm); } catch (_) { return false; }
}));
if (fmHits.length) P("WARN", `first_mes triggers ${fmHits.length} dynamic entries on turn 1: ${fmHits.slice(0, 8).map((e) => e.comment).join(" / ")}`);
else P("OK", "first_mes triggers 0 dynamic entries");

P(fail ? "ERR" : "OK", fail ? `Audit finished with ${fail} errors` : "Audit passed with 0 errors");
if (process.argv[3]) fs.writeFileSync(path.resolve(process.argv[3]), out.join("\n"), "utf8");
console.log(out.join("\n"));
process.exitCode = fail ? 1 : 0;
