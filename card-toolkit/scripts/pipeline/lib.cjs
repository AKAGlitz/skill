// Shared helpers: project config loading, RP Hub key matching, text checks.
const fs = require("fs");
const path = require("path");

// Common traditional-only characters. Seeing one in the world book almost always means an unconverted source.
const TRAD = "這們來說時會對過還無與為學國開關門問間東車長見頁風飛馬魚鳥龍龜體愛聽讀寫話語認識電視網紅藍綠黃錢銀鐵鐘隊陽陰陸際險隨難雲靈頭顏顯願類飯飲養館鬥麗點齊齒戰歲劍夢憶樂氣現經個後裡讓帶變樣實寶戀葉華復園圓術歡動畫劇夠嗎醫貓夥歷";
const KANA = /[\u3040-\u30ff\u31f0-\u31ff\uff66-\uff9f]/;
const CJK = /[\u4e00-\u9fff]/;
const hanCount = (text) => String(text ?? "").match(/\p{Script=Han}/gu)?.length ?? 0;

const RULE_HEADER = "^(?:规则|提醒|检查|示例|用法|写法(?:建议|提醒|指引)?|写作(?:建议|提示|规则|要求)|RP(?:写法|规则)|作者说明|使用说明|核对清单|检查清单|触发(?:条件|规则|样例)|时锚(?:条件|核对|检查)|状态行格式|输出格式|错误写法|禁止写法)(?=$|[：:（(·])";

const DEF = {
  name: "未命名卡",
  out: "../../outputs/未命名卡.json",
  backupDir: null,
  version: "1.0",
  // RP Hub: description = "简短描述" (shown on the card, NOT sent to the model);
  // personality = "人设/设定" (sent as "Personality:" in [Character]); creator_notes = "作者注释".
  // Narrator instructions go in personality.txt; the player-facing pitch goes in description.txt.
  description: "description.txt",
  personality: "personality.txt",
  scenario: "", creatorNotes: "", creator: "", tags: [],
  // Tag groups for the author note (creator_notes) and the flat card tags. See references/10_card_meta.md.
  tagGroups: null,
  systemPrompt: "", postHistory: "", mesExample: "",
  bookName: null, scanDepth: 2, tokenBudget: 200000,
  cardExtensions: { rp_hub_watermark: "rp-hub" },
  tagField: "card_tag",
  firstMes: "",
  openingToken: "[CARD_OPENING]",
  openingId: "card-opening",
  openingName: "开场档案页（占位符替换）",
  positions: { constant: "system_top", rolePattern: "^(角色档案|配角档案)", role: "after_char", other: "before_char" },
  aliasIndex: {
    title: "称呼与别名速查：常用叫法",
    keys: ["别名", "称呼"], order: 14, tag: "rule",
    head: "【称呼与别名速查】正文、玩家输入或状态行里出现下面任一叫法时，指的就是冒号前的那一项。同一个叫法对应多项时，按当前时间与场景判断是谁。",
    groups: [["人物的常用称呼", "^(角色档案|配角档案)"], ["地点的常用叫法", "^地点"], ["事件与日常场景的常用叫法", "^(事件|日常写法)"], ["设定的常用叫法", ""]],
  },
  regexScripts: [],
  targets: { core: 2600, role: 1700, other: 1400, corePattern: "^角色档案", coreTagSuffix: "core", rolePattern: "^(角色档案|配角档案)", exemptTags: ["core", "rule", "random", "faction"] },
  ruleHeader: RULE_HEADER,
  banned: ["极其"],
  renames: {},
  tradChars: TRAD,
  keys: { min: 3, maxLen: 4, failOnDead: true },
  anchor: null,
  rphub: null,
  opening: { file: "opening.html", hooks: { run: "__cardRun", all: "__cardAll", build: "__cardBuild" }, fields: {} },
  chrome: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  shotWidths: [320, 360, 390, 430, 768, 1280, 1920],
  moeBase: "https://mzh.moegirl.org.cn/",
};
const NESTED = ["positions", "aliasIndex", "targets", "keys", "opening", "cardExtensions"];

function load(dir) {
  dir = path.resolve(dir || ".");
  const p = path.join(dir, "card.config.cjs");
  if (!fs.existsSync(p)) throw new Error("card.config.cjs not found in " + dir);
  delete require.cache[require.resolve(p)];
  const user = require(p);
  const cfg = { ...DEF, ...user };
  NESTED.forEach((k) => { cfg[k] = { ...DEF[k], ...(user[k] || {}) }; });
  if (user.aliasIndex === false) cfg.aliasIndex = null;
  cfg.opening.hooks = { ...DEF.opening.hooks, ...((user.opening || {}).hooks || {}) };
  cfg.dir = dir;
  cfg.outPath = path.resolve(dir, cfg.out);
  cfg.backupPath = cfg.backupDir ? path.resolve(dir, cfg.backupDir) : path.join(path.dirname(cfg.outPath), "backup");
  cfg.openingPath = path.join(dir, cfg.opening.file);
  return cfg;
}

function readCard(cfg) {
  if (!fs.existsSync(cfg.outPath)) throw new Error("card not built yet: " + cfg.outPath);
  return JSON.parse(fs.readFileSync(cfg.outPath, "utf8"));
}

function regexParts(s, f, allowedFlags = /^[dgimsuvy]*$/) {
  if (s.startsWith("/") && s.lastIndexOf("/") > 0) {
    const i = s.lastIndexOf("/"), pf = s.slice(i + 1);
    if (allowedFlags.test(pf)) { s = s.slice(1, i); f = pf; }
  }
  return [s, f];
}

// Same rule as RP Hub createWorldInfoRegex: /pattern/flags literal, g removed, i forced.
function rx(p) {
  let [s, f] = regexParts(String(p).trim(), "i");
  f = f.replace(/g/g, "");
  if (!f.includes("i")) f += "i";
  if (/\\[pP]\{/.test(s) && !f.includes("u")) f += "u";
  return new RegExp(s, f);
}
const useRx = (e) => !!(e.use_regex ?? e.useRegex);
const hit = (e, key, text) => {
  const k = String(key ?? "").trim();
  return !!(k && text && (useRx(e) ? rx(k).test(text) : text.toLowerCase().includes(k.toLowerCase())));
};

// Fields used by the RP Hub 2.0.6 world-book matcher after import.
function rpHubEntry(entry) {
  const merged = { ...entry };
  for (const [key, value] of Object.entries(entry.extensions || {})) {
    if (value != null) merged[key] = value;
  }
  const bool = (value) => typeof value === "string" && value.toLowerCase() === "false" ? false : Boolean(value);
  const numeric = (value, fallback) => value == null || value === "" || !Number.isFinite(Number(value))
    ? fallback : Number(value);
  const keys = merged.keys || merged.key;
  return {
    ...merged,
    keys: Array.isArray(keys) ? keys : typeof keys === "string" ? keys.split(/[,，]/).map(key => key.trim()).filter(Boolean) : [],
    enabled: bool(merged.enabled ?? true) && !bool(merged.disable ?? merged.disabled),
    constant: bool(merged.constant),
    use_regex: bool(merged.use_regex ?? merged.useRegex),
    useProbability: bool(merged.useProbability ?? merged.use_probability ?? true),
    scanDepth: numeric(merged.scan_depth ?? merged.scanDepth, null),
    probability: numeric(merged.probability, 100),
  };
}

function displayRegex(script) {
  const pattern = script.regex || script.findRegex;
  if (typeof pattern !== "string" || !pattern) throw new Error("empty regex pattern");
  let [source, flags] = regexParts(pattern, script.flags || script.regexFlags || "g", /^[gimsuy]*$/);
  for (const flag of ["s", "i", "m"]) {
    const marker = "(?" + flag + ")";
    if (!source.includes(marker)) continue;
    source = source.replaceAll(marker, "");
    if (!flags.includes(flag)) flags += flag;
  }
  return new RegExp(source, flags);
}

function matchesOpeningPrompt(script, token) {
  const enabled = script.disabled === undefined ? script.enabled !== false : !script.disabled;
  const placement = Array.isArray(script.placement) ? script.placement : [1, 2];
  if (!enabled || !script.promptOnly || script.markdownOnly ||
      !placement.includes(2) || script.minDepth > 0 || script.maxDepth < 0) return false;
  try { return displayRegex(script).test(token); } catch { return false; }
}

// Opening regex replacement back to readable text (entities and \u escapes).
function decodeOpening(s) {
  return String(s || "").replace(/\\u([0-9a-fA-F]{4})/g, (_, h) => String.fromCharCode(parseInt(h, 16)))
    .replace(/&#x([0-9a-fA-F]+);/g, (_, h) => String.fromCodePoint(parseInt(h, 16)));
}
function openingOf(cfg, card) {
  const s = (card.data.extensions?.regex_scripts || []).find((x) => x.id === cfg.openingId);
  return s ? s.replacement ?? s.replaceString : card.data.first_mes || "";
}

// --flag value / --flag=value / repeated flags collected into arrays.
function args(argv) {
  const o = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith("-")) { o._.push(a); continue; }
    let k = a.replace(/^-+/, ""), v = true;
    if (k.includes("=")) { v = k.slice(k.indexOf("=") + 1); k = k.slice(0, k.indexOf("=")); }
    else if (i + 1 < argv.length && !argv[i + 1].startsWith("-")) v = argv[++i];
    if (o[k] === undefined) o[k] = v; else o[k] = [].concat(o[k], v);
  }
  return o;
}
const list = (v) => (v === undefined || v === true ? [] : [].concat(v));

// A card text field: a file name relative to the project, or the literal text when no such file exists.
function textField(cfg, key) {
  const v = String(cfg[key] || "");
  if (/\.(txt|md)$/i.test(v)) {
    const p = path.join(cfg.dir, v);
    return fs.existsSync(p) ? fs.readFileSync(p, "utf8").replace(/\r\n/g, "\n").trim() : "";
  }
  return v.trim();
}

// tagGroups: [[label, ["tag", ...]], ...]. The first group is untitled (genre tags); later groups get "label：".
const TAG_BAD = /[\s#,，、]/;
function tagLines(groups) {
  return (groups || []).map(([label, tags], i) => {
    const line = tags.map((t) => "#" + t).join(" ");
    return i === 0 || !label ? line : label + "：\n" + line;
  }).join("\n\n");
}
function flatTags(cfg) {
  const all = (cfg.tagGroups || []).flatMap(([, tags]) => tags);
  return [...new Set([...(cfg.tags || []), ...all])];
}
// creator_notes = optional notes text, then the tag block, then the version line.
function creatorNotes(cfg) {
  const parts = [textField(cfg, "creatorNotes"), tagLines(cfg.tagGroups), cfg.version ? "v" + cfg.version : ""].filter(Boolean);
  return parts.join("\n\n");
}

module.exports = { load, readCard, rx, hit, useRx, rpHubEntry, displayRegex, matchesOpeningPrompt, decodeOpening, openingOf, args, list, textField, tagLines, flatTags, creatorNotes, TAG_BAD, hanCount,
  KANA, CJK, TRAD, RULE_HEADER, DEF };
