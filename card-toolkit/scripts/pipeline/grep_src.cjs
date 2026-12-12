// Search sources/ and the built card from a query file, so no Chinese has to go on the command line.
// Usage: node grep_src.cjs <project> [query.cjs|json]   (default <project>/query.cjs)
// Query file:
//   module.exports = {
//     src: [ { files: "沙耶香|Sayaka", re: "母亲|mother", flags: "i", max: 40, width: 220, head: "^Expand|^\\d+(\\.\\d+)* " } ],
//     card: [ { title: "家庭档案", sec: "家|日常", width: 300 } ],   // sec omitted -> outline only
//   };
// files: regex on file names in sources/. head: print the nearest preceding heading line (shows which section a hit is in).
const fs = require("fs");
const path = require("path");
const L = require("./lib.cjs");
const { split, make } = require("./content_report.cjs");

const a = L.args(process.argv.slice(2));
const cfg = L.load(a._[0]);
const qp = path.resolve(cfg.dir, a._[1] || "query.cjs");
if (!fs.existsSync(qp)) { console.log("query file not found: " + qp); process.exit(1); }
delete require.cache[require.resolve(qp)];
const Q = qp.endsWith(".json") ? JSON.parse(fs.readFileSync(qp, "utf8")) : require(qp);
const one = (s, w) => s.replace(/\s+/g, " ").trim().slice(0, w);

const srcDir = path.join(cfg.dir, "sources");
const names = fs.existsSync(srcDir) ? fs.readdirSync(srcDir).filter((f) => f.endsWith(".txt")) : [];
for (const job of Q.src || []) {
  const fre = new RegExp(job.files || "", "i"), re = new RegExp(job.re, job.flags || "i");
  const head = job.head ? new RegExp(job.head) : null, max = job.max || 40, width = job.width || 220;
  const hitFiles = names.filter((f) => fre.test(f));
  if (!hitFiles.length) console.log("== no source file matches /" + job.files + "/");
  for (const f of hitFiles) {
    const lines = fs.readFileSync(path.join(srcDir, f), "utf8").split(/\r?\n/);
    const seen = new Set();
    let n = 0, h = "";
    console.log("===== " + f + "  /" + job.re + "/");
    lines.forEach((l, i) => {
      if (head && head.test(l.trim()) && l.trim().length < 80) h = l.trim();
      if (n >= max || !re.test(l)) return;
      const s = one(l, width);
      if (s.length < 8 || seen.has(s)) return;
      seen.add(s); n++;
      console.log((i + 1) + (head && h ? " [" + h.slice(0, 40) + "]" : "") + ": " + s);
    });
    if (n >= max) console.log("   ... stopped at max " + max);
  }
}

if ((Q.card || []).length) {
  const es = L.readCard(cfg).data.character_book.entries;
  const { RULE, contentLen } = make(cfg);
  for (const job of Q.card) {
    const tre = new RegExp(job.title), sre = job.sec ? new RegExp(job.sec) : null, width = job.width || 300;
    for (const e of es.filter((x) => tre.test(x.comment))) {
      console.log("##### " + e.comment + " | strict " + contentLen(e.content) + " | keys " + (e.keys || []).join(","));
      for (const [hd, body] of split(e.content)) {
        if (!hd) continue;
        const mark = RULE.test(hd) ? " (rule)" : "";
        if (!sre) console.log("  【" + hd + "】" + body.replace(/\s/g, "").length + mark);
        else if (sre.test(hd)) console.log("  【" + hd + "】" + mark + " " + one(body, width));
      }
    }
  }
}
