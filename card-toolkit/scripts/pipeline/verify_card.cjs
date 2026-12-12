// Structural checks on the built card. Usage: node verify_card.cjs <project>
const fs = require("fs");
const path = require("path");
const L = require("./lib.cjs");

const cfg = L.load(L.args(process.argv.slice(2))._[0]);
const card = L.readCard(cfg);
const d = card.data;
let fail = 0;
const bad = (...m) => { fail++; console.log("FAIL", ...m); };

if (card.spec !== "chara_card_v2" || card.spec_version !== "2.0" || !Array.isArray(d?.character_book?.entries)) {
  bad("not a chara_card_v2 2.0 with world-book entries");
  process.exit(1);
}
const es = d.character_book.entries;
const scripts = d.extensions?.regex_scripts || [];
if (!Array.isArray(scripts)) {
  bad("regex_scripts must be an array");
  process.exit(1);
}

// 1. Opening placeholder and page.
const op = scripts.find((s) => s.id === cfg.openingId);
if (fs.existsSync(cfg.openingPath)) {
  if (!op) bad("opening regex missing");
  else {
    if (op.replacement !== op.replaceString || op.regex !== op.findRegex) bad("opening regex fields split");
    if (scripts[0] !== op) bad("opening regex is not first");
    if (d.first_mes !== cfg.openingToken) bad("first_mes is not the placeholder");
    try {
      if (!op.markdownOnly || op.promptOnly || d.first_mes.replace(L.displayRegex(op), op.replacement) !== op.replacement) {
        bad("opening display rule does not replace the placeholder with the page");
      }
    } catch (err) { bad("opening display regex", err.message); }
    if (!scripts.some((script) => L.matchesOpeningPrompt(script, d.first_mes))) bad("opening prompt rule missing");
    if (op.replacement.includes("$")) bad("opening contains $");
    [...op.replacement.matchAll(/<script>([\s\S]*?)<\/script>/g)].forEach((m, i) => {
      try { new Function(m[1]); console.log("opening script", i, "OK"); } catch (e) { bad("opening script", i, e.message); }
    });
    const cjk = (op.replacement.match(/[\u4e00-\u9fff]/g) || []).length;
    console.log("opening raw CJK chars:", cjk);
    if (cjk) bad("opening page has raw CJK; it will trigger world-book keys");
  }
}

// 2. Regex scripts compile with the host's display syntax.
scripts.forEach((s) => {
  try { L.displayRegex(s); } catch (e) { bad("regex", s.name || s.scriptName, e.message); }
  if (s.markdownOnly && s.promptOnly) bad("conflicting regex display flags", s.name || s.scriptName);
});

// 3. RP Hub importer.
if (cfg.rphub) {
  const src = fs.readFileSync(path.resolve(cfg.dir, cfg.rphub), "utf8");
  const a = src.indexOf("const parseImportedCharacterCard"), b = src.indexOf("const toWorldInfoExportEntry");
  if (a < 0 || b < 0) bad("rphub source does not contain parseImportedCharacterCard");
  else {
    const parse = new Function(src.slice(a, b) + "; return parseImportedCharacterCard;")();
    const r = parse(card);
    const templates = d.uiTemplates || d.ui_templates || d.extensions?.ui_templates || d.extensions?.rp_hub_ui_templates || [];
    console.log("RP Hub =>", r.name, "| 世界书", r.worldInfoEntries.length, "| 正则", r.regexScripts.length, "| 变量模板", r.uiTemplates?.length || 0);
    if (r.name !== d.name || r.first_mes !== (d.first_mes || "") || r.worldInfoEntries.length !== es.length ||
        r.regexScripts.length !== scripts.length || (r.uiTemplates?.length || 0) !== templates.length) {
      bad("RP Hub importer did not retain the card fields");
    }
  }
}

// 4. Entries.
const seen = new Map();
es.filter((e) => e.enabled !== false).forEach((e) => seen.set(e.comment, (seen.get(e.comment) || 0) + 1));
[...seen].filter(([, n]) => n > 1).forEach(([t]) => bad("duplicate title", t));
es.filter((e) => e.enabled !== false && !e.constant && !(e.keys || []).length).forEach((e) => bad("no keys", e.comment));
// RP Hub resolveWorldInfoEntries skips any non-constant entry whose scanDepth is explicitly 0.
es.filter((e) => e.enabled !== false && !e.constant && (e.scanDepth === 0 || e.scan_depth === 0))
  .forEach((e) => bad("scanDepth=0 on non-constant entry (never triggers in RP Hub)", e.comment));
// Keep keys portable across native import and editor versions.
es.filter((e) => e.enabled !== false).forEach((e) => {
  const dup = new Set();
  (e.keys || []).forEach((k) => {
    if (dup.has(k)) bad("duplicate key in entry", e.comment, "|", k);
    dup.add(k);
    if (/[,，]/.test(k)) bad("comma in key (cross-version compatibility)", e.comment, "|", k);
    if (e.useRegex || e.use_regex) {
      if (!e.constant && !k.includes("时锚")) bad("world-book regex is reserved for time anchors", e.comment);
      try { L.rx(k); } catch (err) { bad("regex key does not compile", e.comment, "|", k, err.message); }
    }
  });
});
const opText = op ? L.decodeOpening(op.replacement) : "";
const where = (e, test) => [["title", e.comment], ["keys", (e.keys || []).join(" ")], ["content", e.content]].filter(([, s]) => test(s)).map(([n]) => n);
es.forEach((e) => {
  const k = where(e, (s) => L.KANA.test(s));
  if (k.length) bad("kana in", k.join("/"), e.comment);
  if (cfg.tradChars) {
    const chars = [...new Set([...(e.comment + (e.keys || []).join("") + e.content)].filter((c) => cfg.tradChars.includes(c)))];
    if (chars.length) bad("traditional chars", chars.join(""), "in", e.comment);
  }
  (cfg.banned || []).forEach((w) => { const n = where(e, (s) => s.includes(w)); if (n.length) bad("banned word", w, "in", n.join("/"), e.comment); });
  Object.keys(cfg.renames || {}).forEach((old) => { const n = where(e, (s) => s.includes(old)); if (n.length) bad("old name", old, "->", cfg.renames[old], "in", n.join("/"), e.comment); });
});
Object.keys(cfg.renames || {}).forEach((old) => { if (opText.includes(old) || (d.description || "").includes(old)) bad("old name", old, "in opening/description"); });
(cfg.banned || []).forEach((w) => { if (opText.includes(w)) bad("banned word", w, "in opening"); });

// 5. Card text fields. RP Hub sends only name + personality as [Character]; description ("简短描述") is display-only.
const desc = d.description || "", pers = d.personality || "", notes = d.creator_notes || "";
const NARRATOR = /叙述者|你是这场|状态行|不替玩家|【叙述方式】|【开场】/;
if (NARRATOR.test(desc)) bad("narrator/rule text in display-only description. Put the character or narrator identity in personality.txt and shared rules in constant world info");
if (desc.length > 300) bad("description is " + desc.length + " chars; keep the 简短描述 short");
if (fs.existsSync(cfg.openingPath) && !pers.trim()) bad("personality is empty. Add the character or narrator identity");
[["description", desc], ["personality", pers], ["creator_notes", notes]].forEach(([n, s]) => {
  if (L.KANA.test(s)) bad("kana in", n);
  (cfg.banned || []).forEach((w) => { if (s.includes(w)) bad("banned word", w, "in", n); });
  Object.keys(cfg.renames || {}).forEach((old) => { if (s.includes(old)) bad("old name", old, "in", n); });
});
if (cfg.tagGroups) {
  const tags = cfg.tagGroups.flatMap(([, t]) => t), seenTag = new Set();
  tags.forEach((t) => {
    if (!t || L.TAG_BAD.test(t)) bad("bad tag (no spaces, # or commas)", JSON.stringify(t));
    if (seenTag.has(t)) bad("duplicate tag", t);
    seenTag.add(t);
    if (L.KANA.test(t)) bad("kana in tag", t);
    Object.keys(cfg.renames || {}).forEach((old) => { if (t.includes(old)) bad("old name in tag", t); });
  });
  if (!notes.includes(L.tagLines(cfg.tagGroups))) bad("tag block missing from creator_notes");
  const missing = tags.filter((t) => !(d.tags || []).includes(t));
  if (missing.length) bad("tags missing from data.tags", missing.join(" "));
  console.log("tags", tags.length, "in", cfg.tagGroups.length, "groups");
}
console.log("description", desc.length, "chars | personality", pers.length, "chars | creator_notes", notes.length, "chars");

console.log("entries", es.length, "| constant", es.filter((e) => e.constant).length, "| regex entries", es.filter((e) => e.useRegex || e.use_regex).length, "| regex scripts", scripts.length);
// A raw "<" inside an inline <style> (e.g. @property syntax:"<angle>") makes the HTML sanitizer drop the whole style block.
scripts.forEach((s) => {
  const r = s.replaceString || s.replacement || "";
  if (/^\s*<!doctype/i.test(r)) return;
  for (const m of r.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/gi)) if (m[1].includes("<")) bad("raw < inside <style> (sanitizer drops it; escape as \\3c )", s.scriptName);
});
console.log(fail ? "FAIL " + fail : "ALL OK");
process.exitCode = fail ? 1 : 0;
