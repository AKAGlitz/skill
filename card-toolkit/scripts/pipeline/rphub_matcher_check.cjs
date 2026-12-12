// Run the local RP Hub matcher with its own role merge and the fixed test draws.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { args } = require("./lib.cjs");

const a = args(process.argv.slice(2));
const [app] = a._;
const scanDepth = Number(a["scan-depth"] ?? 2);
const depths = a["max-depth"] == null ? [0, 3] : [Number(a["max-depth"])];
if (!app || ![scanDepth, ...depths].every(n => Number.isInteger(n) && n >= 0)) {
  console.error("Usage: node rphub_matcher_check.cjs <RP Hub dir> [--card card.json] [--turns cases.json] [--scan-depth 2] [--max-depth 3]");
  process.exit(2);
}

const samples = path.resolve(__dirname, "../references/eval");
const read = file => JSON.parse(fs.readFileSync(file, "utf8").replace(/^\uFEFF/, ""));
const payload = read(a.card ?? path.join(samples, "routing_fixture.json"));
const rows = (payload.data ?? payload).character_book.entries;
const testFiles = [].concat(a.turns ?? path.join(samples, "turns.json"));
let draw = 0;
const fixedMath = Object.create(Math);
fixedMath.random = () => draw / 100;
const sandbox = vm.createContext({
  window: { RPHubBuiltinContent: { prompts: {} } }, Math: fixedMath, console, TextDecoder, TextEncoder,
});
for (const file of ["core-utils.js", "data-services.js"]) {
  const f = path.join(app, "assets/js", file);
  vm.runInContext(fs.readFileSync(f, "utf8"), sandbox, { filename: f });
}

const { normalizeWorldInfoEntry } = sandbox.window.RPHubCardUtils;
const { getPostprocessedChatMessages, resolveWorldInfoEntries } = sandbox.window.RPHubContextUtils;
const entries = (Array.isArray(rows) ? rows : Object.values(rows))
  .map(row => normalizeWorldInfoEntry(row, { systemNames: [] }));
const known = new Set(entries.map(entry => entry.comment));
for (const maxDepth of depths) {
  const settings = { scanDepth, maxDepth };
  console.log("RP Hub matcher " + JSON.stringify(settings));
  for (const file of testFiles) {
    const cases = read(file);
    let passed = 0;
    for (const row of cases) {
      const { name, messages, roles, expect = [], exclude = [], draw: value = 0 } =
        Array.isArray(row) ? { name: row[0], messages: [row[1]] } : { ...row, ...row.atMaxDepth?.[maxDepth] };
      if (roles && (!Array.isArray(roles) || roles.length !== messages.length
        || roles.some(role => !["user", "assistant", "system"].includes(role)))) throw new Error("invalid turn roles: " + name);
      if (!(typeof value === "number" && value >= 0 && value < 100)) throw new Error("turn draw must be in [0, 100): " + name);
      draw = value;
      const chat = getPostprocessedChatMessages(messages.map((content, i) => ({ content, role: roles?.[i] })),
        { includeSystem: false });
      const titles = resolveWorldInfoEntries(entries, chat, settings).entries.map(entry => entry.comment);
      const missing = expect.filter(title => !titles.includes(title));
      const unexpected = exclude.filter(title => titles.includes(title) || !known.has(title));
      const ok = !missing.length && !unexpected.length;
      passed += Number(ok);
      console.log(JSON.stringify({ name, ok, draw, messagesAfterMerge: chat.length, titles, missing, unexpected }));
    }
    console.log(path.basename(file) + ": " + passed + "/" + cases.length + " passed");
    if (passed !== cases.length) process.exitCode = 1;
  }
}
