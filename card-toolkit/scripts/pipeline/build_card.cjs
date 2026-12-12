// Build the card JSON from a project folder.
// Usage: node build_card.cjs <project> [--out other.json] [--no-backup]
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("node:child_process");
const L = require("./lib.cjs");

// Every non-ASCII char in the opening page is escaped so the greeting cannot hit world-book keys.
function escapeOpening(html) {
  return html.replace(/(<script>)([\s\S]*?)(<\/script>)|([^\x00-\x7f])/gu, (all, a, js, b, ch) => {
    if (ch) return "&#x" + ch.codePointAt(0).toString(16) + ";";
    return a + js.replace(/[^\x00-\x7f]/g, (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0")) + b;
  });
}

function modules(dir) {
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir).filter((f) => f.endsWith(".cjs")).sort().map((f) => {
    const p = path.join(dir, f);
    delete require.cache[require.resolve(p)];
    return [f, require(p)];
  });
}

// Sections split the same way content_report does: each 【header】 runs to the next 【header】.
function sections(text) {
  const re = /【([^】\n]{1,30})】/g, out = [];
  let m;
  while ((m = re.exec(text))) out.push({ head: m[1], start: m.index, bodyStart: re.lastIndex });
  out.forEach((s, i) => { s.end = i + 1 < out.length ? out[i + 1].start : text.length; s.body = text.slice(s.bodyStart, s.end); });
  return out;
}
// "header" matches by header; "header|prefix" also needs the body to start with prefix (whitespace ignored).
function sectionMatches(s, spec) {
  const i = spec.indexOf("|");
  const head = i < 0 ? spec : spec.slice(0, i), pre = i < 0 ? "" : spec.slice(i + 1);
  if (s.head !== head) return false;
  return !pre || s.body.replace(/\s/g, "").startsWith(pre.replace(/\s/g, ""));
}

function loadEntries(cfg) {
  const all = [];
  for (const [f, arr] of modules(path.join(cfg.dir, "data"))) {
    if (!Array.isArray(arr)) throw new Error("data/" + f + " must export an array");
    arr.forEach((e, i) => {
      if (!e.c || !e.t) throw new Error("data/" + f + " #" + i + ": c and t are required");
      all.push({ ...e, k: e.k || [], _file: f });
    });
  }
  const byTitle = new Map();
  all.forEach((e) => {
    if (byTitle.has(e.c)) throw new Error("duplicate title: " + e.c + " (" + byTitle.get(e.c)._file + ", " + e._file + ")");
    byTitle.set(e.c, e);
  });
  // expand/*.cjs: { title: extra text } appended after a blank line.
  for (const [f, map] of modules(path.join(cfg.dir, "expand"))) {
    for (const [title, text] of Object.entries(map)) {
      const e = byTitle.get(title);
      if (!e) throw new Error("expand/" + f + ": unknown entry title " + title);
      e.t = e.t.trimEnd() + "\n\n" + String(text).trim();
    }
  }
  // patch/*.cjs: { title: { drop: ["header|body prefix"], replace: [[from, to]] } }, applied after expand.
  // Every drop and replace must match exactly once, so a stale patch fails the build instead of silently doing nothing.
  for (const [f, map] of modules(path.join(cfg.dir, "patch"))) {
    for (const [title, o] of Object.entries(map)) {
      const e = byTitle.get(title);
      if (!e) throw new Error("patch/" + f + ": unknown entry title " + title);
      for (const [from, to] of o.replace || []) {
        const n = e.t.split(from).length - 1;
        if (n !== 1) throw new Error("patch/" + f + ": replace matched " + n + " times in " + title + ": " + from.slice(0, 40));
        e.t = e.t.replace(from, () => to);
      }
      for (const d of o.drop || []) {
        const spans = sections(e.t).filter((s) => sectionMatches(s, d));
        if (spans.length !== 1) throw new Error("patch/" + f + ": drop matched " + spans.length + " sections in " + title + ": " + d);
        e.t = (e.t.slice(0, spans[0].start).trimEnd() + "\n\n" + e.t.slice(spans[0].end).trimStart()).trim();
      }
    }
  }
  // keys/*.cjs: { title: { k, add, index, regex, constant } }.
  for (const [f, map] of modules(path.join(cfg.dir, "keys"))) {
    for (const [title, o] of Object.entries(map)) {
      const e = byTitle.get(title);
      if (!e) throw new Error("keys/" + f + ": unknown entry title " + title);
      if (o.k) e.k = o.k;
      if (o.add) {
        e.k = [...e.k, ...o.add.filter((x) => !e.k.includes(x))];
        e.protect = [...(e.protect || []), ...o.add];
        if (o.index !== false) e.aliasAdd = [...(e.aliasAdd || []), ...o.add];
      }
      if (o.regex != null) e.regex = o.regex;
      if (o.constant != null) e.constant = o.constant;
    }
  }
  // Constant alias index: every added alias gets a source inside the card.
  const A = cfg.aliasIndex;
  if (A && A.title) {
    const used = new Set(), lines = [A.head];
    for (const [head, pat] of A.groups) {
      const re = new RegExp(pat || "");
      const rows = all.filter((e) => e.aliasAdd && !used.has(e) && re.test(e.c));
      if (!rows.length) continue;
      lines.push("", "【" + head + "】");
      rows.forEach((e) => {
        used.add(e);
        const name = e.c.replace(/^[^：]+：/, "");
        const plain = e.k.filter((k) => !String(k).startsWith("/"));
        lines.push("- " + name + "：" + [...new Set([...plain, ...e.aliasAdd])].join("、"));
      });
    }
    if (used.size) all.push({ c: A.title, k: A.keys, t: lines.join("\n"), constant: true, order: A.order, tag: A.tag });
  }
  return all;
}

function toEntry(cfg, e, idx) {
  const order = e.order != null ? e.order : (e.constant ? 1 : 100);
  const P = cfg.positions;
  const position = e.position || (e.constant ? P.constant : new RegExp(P.rolePattern).test(e.c) ? P.role : P.other);
  return {
    id: idx, comment: e.c, content: e.t.trim(), enabled: true, scope: "character",
    keys: e.k, secondary_keys: [], selective: false,
    useRegex: !!e.regex, use_regex: !!e.regex, constant: !!e.constant,
    position, insertion_order: order, order, scanDepth: e.scanDepth ?? cfg.scanDepth,
    ...(position === "at_depth" && e.depth != null ? { depth: e.depth } : {}),
    probability: 100, useProbability: false,
    extensions: { [cfg.tagField]: e.tag || "", ...(e.category ? { category: e.category } : {}) },
    _protect: e.protect || [],
  };
}

// Drop equivalent keys within one entry. Player-only lookup terms must survive the build.
function pruneKeys(entries) {
  const removed = [];
  entries.forEach((e) => {
    if (e.constant || L.useRx(e) || !Array.isArray(e.keys)) return;
    const keep = new Set((e._protect || []).map((k) => k.trim().toLowerCase()));
    const byKey = new Map();
    for (const raw of e.keys) {
      const key = String(raw ?? "").trim(), normalized = key.toLowerCase();
      if (!key) continue;
      if (byKey.has(normalized)) removed.push(e.comment + " | " + key);
      else byKey.set(normalized, key);
    }
    e.keys = [];
    const normalizedKeys = [...byKey.keys()];
    for (const [normalized, key] of byKey) {
      const redundant = normalizedKeys.some((other) => other !== normalized && normalized.includes(other));
      if (!keep.has(normalized) && redundant) removed.push(e.comment + " | " + key);
      else e.keys.push(key);
    }
  });
  return removed;
}

function regexScript(r) {
  if (r.findRegex) return r;
  const promptOnly = !!r.promptOnly;
  return {
    id: r.id, name: r.name, scriptName: r.name, regex: r.find, findRegex: r.find, flags: r.flags || "",
    replacement: r.rep, replaceString: r.rep, trimStrings: [], placement: r.placement || [2],
    markdownOnly: r.markdownOnly ?? !promptOnly, promptOnly, runOnEdit: false,
    minDepth: null, maxDepth: null, scope: "character", disabled: r.disabled ?? (r.enabled === false),
  };
}
const reEsc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

function strictEntries(cfg) {
  execFileSync("python", ["-X", "utf8", path.join(cfg.dir, "validate_entry.py")], { cwd: cfg.dir, stdio: "inherit" });
  const folder = path.join(cfg.dir, "src", "entries");
  return fs.readdirSync(folder).filter(name => name.endsWith(".json")).sort().map((name, index) => {
    const { category, quality, extensions, ...row } = JSON.parse(fs.readFileSync(path.join(folder, name), "utf8").replace(/^\uFEFF/, ""));
    const entry = toEntry(cfg, {
      c: row.comment, t: row.content, k: row.keys || [], order: row.order, constant: row.constant,
      regex: row.useRegex ?? row.use_regex, position: row.position, tag: category,
    }, index);
    return {
      ...entry, ...row, id: index,
      extensions: { ...entry.extensions, ...extensions, frame_category: category || extensions?.frame_category,
        strict_quality: quality || extensions?.strict_quality },
    };
  });
}

function build(cfg, opt = {}) {
  const entries = cfg.strictWorldbook ? strictEntries(cfg) : loadEntries(cfg).map((e, i) => toEntry(cfg, e, i));
  const removed = cfg.strictWorldbook ? [] : pruneKeys(entries);
  entries.forEach((e) => delete e._protect);

  const kanaHits = entries.filter((e) => L.KANA.test(e.comment) || L.KANA.test(e.content) || e.keys.some((k) => L.KANA.test(k)));
  if (kanaHits.length) throw new Error("kana left in world book: " + kanaHits.map((e) => e.comment).join(" | "));

  const scripts = (cfg.regexScripts || []).map(regexScript);
  let firstMes = cfg.firstMes;
  if (fs.existsSync(cfg.openingPath)) {
    const opening = escapeOpening(fs.readFileSync(cfg.openingPath, "utf8"));
    // String.replace expands $&, $', $1 in a replacement; the page must not contain $.
    if (opening.includes("$")) throw new Error(cfg.opening.file + " contains $; write \\u0024 or String.fromCharCode(36)");
    const openingPattern = "^\\s*" + reEsc(cfg.openingToken) + "\\s*$";
    if (!scripts.some((script) => L.matchesOpeningPrompt(script, cfg.openingToken))) {
      const prompt = L.textField(cfg, "openingPrompt") || cfg.firstMes ||
        "从玩家提交的档案读取所选身份、地点和进度，在眼前一件可以回应的事上开场。";
      scripts.unshift(regexScript({ id: cfg.openingId + "-prompt", name: "开场提示（发给模型）",
        find: openingPattern, rep: prompt.replaceAll("$", () => "$$"), promptOnly: true }));
    }
    // (?=>?) puts a > in the pattern so RP Hub replaces the whole message directly.
    scripts.unshift(regexScript({ id: cfg.openingId, name: cfg.openingName, find: openingPattern + "(?=>?)", flags: "", rep: opening }));
    firstMes = cfg.openingToken;
  }
  const description = L.textField(cfg, "description");
  const personality = L.textField(cfg, "personality");
  for (const field of ["alternateGreetings", "uiTemplates"]) {
    if (cfg[field] != null && !Array.isArray(cfg[field])) throw new Error(field + " must be an array");
  }
  const data = {
    name: cfg.name, description, personality, scenario: cfg.scenario,
    first_mes: firstMes, mes_example: cfg.mesExample,
    creator_notes: L.creatorNotes(cfg),
    system_prompt: cfg.systemPrompt, post_history_instructions: cfg.postHistory,
    alternate_greetings: cfg.alternateGreetings || [], tags: L.flatTags(cfg), creator: cfg.creator, character_version: cfg.version,
    ...(cfg.uiTemplates != null ? { uiTemplates: cfg.uiTemplates } : {}),
    extensions: { ...cfg.cardExtensions, regex_scripts: scripts },
    character_book: {
      name: cfg.bookName || cfg.name + " 世界书", scan_depth: cfg.scanDepth, token_budget: cfg.tokenBudget,
      recursive_scanning: false, extensions: {}, entries,
    },
  };
  const card = { spec: "chara_card_v2", spec_version: "2.0", data };
  const out = opt.out ? path.resolve(opt.out) : cfg.outPath;
  fs.mkdirSync(path.dirname(out), { recursive: true });
  let backup = null;
  if (!opt.noBackup && fs.existsSync(out)) {
    fs.mkdirSync(cfg.backupPath, { recursive: true });
    const stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\..+/, "");
    backup = path.join(cfg.backupPath, path.basename(out, ".json") + "_" + stamp + "_更新前.json");
    fs.copyFileSync(out, backup);
  }
  fs.writeFileSync(out, JSON.stringify(card, null, 2), "utf8");
  return { card, out, backup, removed };
}

module.exports = { build, escapeOpening, loadEntries, pruneKeys };
if (require.main === module) {
  const a = L.args(process.argv.slice(2));
  const cfg = L.load(a._[0]);
  const r = build(cfg, { out: a.out, noBackup: !!a["no-backup"] });
  const es = r.card.data.character_book.entries;
  console.log("written", r.out);
  console.log("entries", es.length, "| constant", es.filter((e) => e.constant).length, "| regex scripts", r.card.data.extensions.regex_scripts.length, "| pruned keys", r.removed.length);
  console.log("backup", r.backup || "(none, first build)");
}
