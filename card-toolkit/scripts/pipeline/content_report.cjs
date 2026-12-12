// Strict length report: only world/character prose counts; rule, reminder and example sections are excluded.
// Usage: node content_report.cjs <project> [-v]
const L = require("./lib.cjs");

const CODE = /\x60{3}[\s\S]*?(?:\x60{3}|$)|~{3}[\s\S]*?(?:~{3}|$)|<(script|style|pre|template|html)\b[^>]*>[\s\S]*?(?:<\/\1\s*>|$)|<!--[\s\S]*?(?:-->|$)/gi;
const enabled = (entry) => entry.enabled !== false && entry.disable !== true && entry.disabled !== true;

function split(text) {
  const out = [], re = /^[ \t]*#{1,6}[ \t]+([^\r\n]+)|【([^】\r\n]{1,30})】/gm;
  let last = 0, head = "", m;
  while ((m = re.exec(text))) { out.push([head, text.slice(last, m.index)]); head = (m[1] || m[2]).trim(); last = re.lastIndex; }
  out.push([head, text.slice(last)]);
  return out;
}

function uniqueLength(paragraphs, seen = new Set()) {
  let size = 0;
  for (const text of paragraphs) {
    if (seen.has(text)) continue;
    seen.add(text);
    size += L.hanCount(text);
  }
  return size;
}

function make(cfg) {
  const RULE = new RegExp(cfg.ruleHeader), T = cfg.targets;
  const sections = (text) => split(String(text ?? "").replace(CODE, "\n\n")
    .replace(/<\/?[a-z][^>]*>/gi, "")
    .replace(/^[ \t]*(?:-{3,}|\*{3,}|_{3,})[ \t]*$/gm, ""));
  const paragraphs = (text) => sections(text).filter(([head]) => !RULE.test(head))
    .flatMap(([, body]) => body.split(/\r?\n[ \t]*\r?\n/).map(part => part.replace(/\s/g, "")).filter(Boolean));
  const contentLen = (text) => uniqueLength(paragraphs(text));
  const support = (entry) => {
    const ext = entry.extensions || {};
    return [entry.category, ext.category, ext.frame_category, ext[cfg.tagField], ext.rp_studio?.category].includes("support");
  };
  const target = (e) => {
    const ext = e.extensions || {};
    const tag = ext[cfg.tagField] || "";
    if (!enabled(e) || support(e) || e.constant || T.exemptTags.includes(tag)) return 0;
    // Optional higher tiers: [{ tagSuffix: "score", min: 3500 }] checked before the core rule.
    for (const tier of T.tiers || []) if (tag.endsWith(tier.tagSuffix)) return tier.min;
    const category = e.category || ext.frame_category || ext.category || ext.rp_studio?.category;
    const character = /^(?:character|人物|角色|角色档案|配角档案)$/.test(category);
    if (tag.endsWith(T.coreTagSuffix) && (category ? character : new RegExp(T.corePattern).test(e.comment))) return T.core;
    if (category ? character : new RegExp(T.rolePattern).test(e.comment)) return T.role;
    return T.other;
  };
  function totals(entries) {
    const active = entries.filter(enabled), seen = new Set();
    return {
      active: active.length,
      prose: active.filter(entry => !support(entry))
        .reduce((n, entry) => n + uniqueLength(paragraphs(entry.content), seen), 0),
      constant: active.filter(entry => entry.constant)
        .reduce((n, entry) => n + L.hanCount(entry.content), 0),
    };
  }
  return { RULE, contentLen, target, totals };
}
module.exports = { split, make };

if (require.main === module) {
  const a = L.args(process.argv.slice(2));
  const cfg = L.load(a._[0]);
  const { RULE, contentLen, target, totals } = make(cfg);
  const es = L.readCard(cfg).data.character_book.entries;
  const groups = {};
  let n = 0, miss = 0, ruleChars = 0;
  es.filter(enabled).forEach((e) => {
    split(e.content).forEach(([h, b]) => { if (RULE.test(h)) ruleChars += L.hanCount(b); });
    const t = target(e);
    if (!t) return;
    const len = contentLen(e.content);
    if (len >= t) return;
    n++; miss += t - len;
    const tag = e.extensions?.[cfg.tagField] || "(none)";
    (groups[tag] = groups[tag] || []).push(len + "/" + t + " " + e.comment);
  });
  Object.entries(groups).forEach(([k, v]) => { console.log("## " + k + " " + v.length); if (a.v) v.forEach((x) => console.log("   " + x)); });
  const measured = totals(es);
  console.log("enabled entries:", measured.active, "| effective worldbook chars:", measured.prose, "| constant chars:", measured.constant);
  console.log("below content target:", n, "| missing content chars:", miss, "| rule/reminder chars in card:", ruleChars);
  process.exitCode = n ? 1 : 0;
}
