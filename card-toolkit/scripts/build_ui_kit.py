#!/usr/bin/env python3
"""泛用 RP-Hub 开场白 + 轻终端 + 标准 8 正则编译器 (card-toolkit v5.0)

从一份干净的 ui_config.json 编译生成：
  1. 完整 <html lang="zh-CN"> 表单式开场白（iframe 安全路径、CSS transition 换页、零内联事件、
     6 层 triggerSlash 向上查找 + 剪贴板兜底、去原生蓝框、320~390px 手机适配）
  2. 配套轻终端 UI 模板（initialVariableState / variableState / variableSchema / 模板显示位四处一致）
  3. 8 条标准正则（开场白注入 / 正文容器 / 对白上色 / 心声渲染 / UI更新块隐藏 / 数据块兜底隐藏 /
     全局样式注入 / 残留令牌清理），自动保证 replacement == replaceString、enabled: true
  4. 可选 --apply-meta 直接写入工程的 card_meta.json（四路同步字段规范就绪）

用法：
  python3 scripts/build_ui_kit.py --config ui_config.json --out-dir build/ui [--apply-meta card_meta.json]
"""

import argparse
import html
import json
from pathlib import Path
import subprocess
import sys

THEMES = {
    "noir": {
        "name": "暗调悬疑",
        "bg": "#0e1015",
        "panel": "#161a23",
        "panel2": "#1e2431",
        "ink": "#e8ebf2",
        "muted": "#9aa4b8",
        "accent": "#d96b43",
        "accent2": "#e5a95c",
        "border": "rgba(255,255,255,0.12)",
        "quote": "#f3c78a",
        "radius": "10px",
    },
    "parchment": {
        "name": "纸页奇幻",
        "bg": "#f6f1e7",
        "panel": "#fffcf6",
        "panel2": "#efe7d8",
        "ink": "#2b241d",
        "muted": "#726456",
        "accent": "#8c3b2b",
        "accent2": "#3e6259",
        "border": "rgba(43,36,29,0.16)",
        "quote": "#7a2e22",
        "radius": "8px",
    },
    "terminal": {
        "name": "终端科幻",
        "bg": "#091017",
        "panel": "#0f1b27",
        "panel2": "#152637",
        "ink": "#d9f0ff",
        "muted": "#7fa4bd",
        "accent": "#38bdf8",
        "accent2": "#34d399",
        "border": "rgba(56,189,248,0.22)",
        "quote": "#7dd3fc",
        "radius": "6px",
    },
}


def resolve_theme(cfg):
    t = cfg.get("theme", "noir")
    if isinstance(t, dict):
        base = dict(THEMES["noir"])
        base.update(t)
        return base
    return dict(THEMES.get(str(t), THEMES["noir"]))


def build_tokens_css(theme):
    return f""":root {{
  --ct-bg: {theme['bg']};
  --ct-panel: {theme['panel']};
  --ct-panel-2: {theme['panel2']};
  --ct-ink: {theme['ink']};
  --ct-muted: {theme['muted']};
  --ct-accent: {theme['accent']};
  --ct-accent-2: {theme['accent2']};
  --ct-border: {theme['border']};
  --ct-quote: {theme['quote']};
  --ct-radius: {theme['radius']};
}}"""


def build_opening_html(cfg, theme):
    title = html.escape(str(cfg.get("title", "入场档案")))
    subtitle = html.escape(str(cfg.get("subtitle", "选择入场条件并签发")))
    credits = html.escape(str(cfg.get("credits", "")))
    payload_json = json.dumps(
        {
            "title": cfg.get("title", "入场档案"),
            "identities": cfg.get("identities", []),
            "companions": cfg.get("companions", []),
            "starts": cfg.get("starts", []),
        },
        ensure_ascii=False,
    ).replace("</", "<\\/")

    js_code = f"""(function() {{
  const CFG = {payload_json};
  const state = {{
    step: 0,
    playerName: '',
    playerNote: '',
    identity: CFG.identities[0] ? CFG.identities[0].id : '',
    companion: CFG.companions[0] ? CFG.companions[0].id : '',
    start: CFG.starts[0] ? CFG.starts[0].code : 'S01'
  }};

  const panels = Array.from(document.querySelectorAll('.ct-step'));
  const dots = Array.from(document.querySelectorAll('.ct-dot'));

  function byId(id) {{ return document.getElementById(id); }}

  function renderChoices(containerId, list, keyField, selectedVal, onPick) {{
    const box = byId(containerId);
    if (!box) return;
    box.innerHTML = '';
    list.forEach(function(item) {{
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'ct-card' + (item[keyField] === selectedVal ? ' active' : '');
      const h = document.createElement('div');
      h.className = 'ct-card-title';
      h.textContent = item.name || item[keyField];
      const p = document.createElement('div');
      p.className = 'ct-card-desc';
      p.textContent = item.desc || '';
      btn.appendChild(h);
      btn.appendChild(p);
      btn.addEventListener('click', function() {{
        onPick(item[keyField]);
        renderChoices(containerId, list, keyField, item[keyField], onPick);
      }});
      box.appendChild(btn);
    }});
  }}

  function pickObj(list, keyField, val) {{
    return list.find(function(x) {{ return x[keyField] === val; }}) || list[0] || {{ name: '默认', code: 'S01' }};
  }}

  function buildArchiveText() {{
    const idObj = pickObj(CFG.identities, 'id', state.identity);
    const roleObj = pickObj(CFG.companions, 'id', state.companion);
    const stObj = pickObj(CFG.starts, 'code', state.start);
    const lines = [
      '【入场档案】',
      '称呼：' + (state.playerName.trim() || '未署名'),
      '身份：' + (idObj.name || '默认'),
      '同行/主角：' + (roleObj.name || '默认'),
      '阶段：' + (stObj.code || 'S01'),
    ];
    if (state.playerNote.trim()) {{
      lines.push('补充：' + state.playerNote.trim());
    }}
    lines.push('请按以上档案正式开场。');
    return lines.join('\\n');
  }}

  function showStep(idx) {{
    const nextIdx = Math.max(0, Math.min(panels.length - 1, idx));
    state.step = nextIdx;
    panels.forEach(function(el, i) {{
      el.classList.remove('visible');
      el.classList.toggle('active', i === nextIdx);
    }});
    dots.forEach(function(d, i) {{
      d.classList.toggle('active', i === nextIdx);
    }});
    if (nextIdx === 4) {{
      const prev = byId('ct-preview');
      if (prev) prev.textContent = buildArchiveText();
    }}
    setTimeout(function() {{
      if (panels[nextIdx]) panels[nextIdx].classList.add('visible');
    }}, 30);
  }}

  function findTriggerSlash() {{
    let win = window;
    for (let i = 0; i < 6; i++) {{
      try {{
        if (win && typeof win.triggerSlash === 'function') return win.triggerSlash.bind(win);
        if (!win.parent || win.parent === win) break;
        win = win.parent;
      }} catch (e) {{
        break;
      }}
    }}
    return null;
  }}

  function dispatchArchive() {{
    const text = buildArchiveText();
    const fallbackBox = byId('ct-fallback');
    const fallbackText = byId('ct-fallback-text');
    const statusEl = byId('ct-dispatch-status');
    const trigger = findTriggerSlash();
    if (trigger) {{
      try {{
        trigger('/send ' + text);
        if (statusEl) statusEl.textContent = '已送入宿主发送栏，请确认发送进入故事。';
        if (fallbackBox) fallbackBox.style.display = 'none';
        showStep(5);
        return;
      }} catch (e) {{}}
    }}
    if (fallbackText) fallbackText.value = text;
    if (fallbackBox) fallbackBox.style.display = 'block';
    if (statusEl) statusEl.textContent = '当前宿主未提供直发接口，请复制下方档案手动发送。';
    showStep(5);
  }}

  renderChoices('ct-identities', CFG.identities, 'id', state.identity, function(v) {{ state.identity = v; }});
  renderChoices('ct-companions', CFG.companions, 'id', state.companion, function(v) {{ state.companion = v; }});
  renderChoices('ct-starts', CFG.starts, 'code', state.start, function(v) {{ state.start = v; }});

  const nameIn = byId('ct-name');
  if (nameIn) nameIn.addEventListener('input', function(e) {{ state.playerName = e.target.value; }});
  const noteIn = byId('ct-note');
  if (noteIn) noteIn.addEventListener('input', function(e) {{ state.playerNote = e.target.value; }});

  document.querySelectorAll('[data-goto]').forEach(function(btn) {{
    btn.addEventListener('click', function() {{
      showStep(Number(btn.getAttribute('data-goto')));
    }});
  }});

  const sendBtn = byId('ct-send');
  if (sendBtn) sendBtn.addEventListener('click', dispatchArchive);

  const copyBtn = byId('ct-copy');
  if (copyBtn) {{
    copyBtn.addEventListener('click', function() {{
      const ta = byId('ct-fallback-text');
      if (!ta) return;
      ta.focus();
      ta.select();
      try {{ document.execCommand('copy'); }} catch (e) {{}}
      copyBtn.textContent = '已复制';
      setTimeout(function() {{ copyBtn.textContent = '全选复制档案'; }}, 1500);
    }});
  }}

  showStep(0);
}})();"""

    html_doc = f"""<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<style>
{build_tokens_css(theme)}
* {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
::selection {{ background: var(--ct-accent); color: #fff; }}
:focus-visible {{ outline: 2px solid var(--ct-accent-2); outline-offset: 2px; }}
body {{
  margin: 0; padding: 12px; background: var(--ct-bg); color: var(--ct-ink);
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Noto Sans SC", sans-serif;
  line-height: 1.6; max-width: 100%; overflow-x: hidden;
}}
.ct-shell {{
  max-width: 680px; margin: 0 auto; background: var(--ct-panel);
  border: 1px solid var(--ct-border); border-radius: var(--ct-radius); padding: 18px;
}}
.ct-dots {{ display: flex; gap: 6px; margin-bottom: 14px; }}
.ct-dot {{ flex: 1; height: 4px; border-radius: 99px; background: var(--ct-border); transition: background 0.24s ease-out; }}
.ct-dot.active {{ background: var(--ct-accent); }}
.ct-step {{ display: none; opacity: 0; transform: translateY(6px); transition: opacity 0.24s ease-out, transform 0.24s ease-out; }}
.ct-step.active {{ display: block; }}
.ct-step.visible {{ opacity: 1; transform: translateY(0); }}
h1 {{ margin: 0 0 6px; font-size: 20px; color: var(--ct-ink); }}
h2 {{ margin: 0 0 10px; font-size: 16px; color: var(--ct-accent-2); }}
.ct-sub {{ color: var(--ct-muted); font-size: 13px; margin: 0 0 16px; }}
.ct-grid {{ display: grid; grid-template-columns: minmax(0, 1fr); gap: 10px; margin-bottom: 14px; }}
.ct-card {{
  appearance: none; width: 100%; text-align: left; cursor: pointer;
  background: var(--ct-panel-2); color: var(--ct-ink);
  border: 1px solid var(--ct-border); border-radius: var(--ct-radius); padding: 12px;
  transition: border-color 0.2s ease, transform 0.12s ease;
}}
.ct-card:active {{ transform: scale(0.985); }}
.ct-card.active {{ border-color: var(--ct-accent); box-shadow: 0 0 0 1px var(--ct-accent); }}
.ct-card-title {{ font-weight: 600; font-size: 14px; margin-bottom: 4px; }}
.ct-card-desc {{ font-size: 12px; color: var(--ct-muted); }}
.ct-field {{ margin-bottom: 12px; }}
.ct-field label {{ display: block; font-size: 12px; color: var(--ct-muted); margin-bottom: 4px; }}
.ct-input {{
  appearance: none; width: 100%; background: var(--ct-panel-2); color: var(--ct-ink);
  border: 1px solid var(--ct-border); border-radius: var(--ct-radius); padding: 9px 10px; font-size: 14px;
}}
.ct-preview {{
  white-space: pre-wrap; background: var(--ct-panel-2); border: 1px solid var(--ct-border);
  border-radius: var(--ct-radius); padding: 12px; font-size: 13px; margin-bottom: 14px;
}}
.ct-actions {{ display: flex; gap: 10px; flex-wrap: wrap; }}
.ct-btn {{
  appearance: none; cursor: pointer; border-radius: var(--ct-radius); padding: 9px 16px; font-size: 14px; font-weight: 600;
  border: 1px solid var(--ct-border); background: var(--ct-panel-2); color: var(--ct-ink);
  transition: transform 0.12s ease, opacity 0.2s ease;
}}
.ct-btn:active {{ transform: scale(0.97); }}
.ct-btn.primary {{ background: var(--ct-accent); border-color: var(--ct-accent); color: #fff; }}
.ct-credits {{ font-size: 11px; color: var(--ct-muted); margin-top: 14px; border-top: 1px solid var(--ct-border); padding-top: 10px; }}
@media (prefers-reduced-motion: reduce) {{
  .ct-step, .ct-btn, .ct-card {{ transition: none; }}
}}
</style>
</head>
<body>
<div class="ct-shell" data-wpp-reset-guard="1">
  <div class="ct-dots">
    <div class="ct-dot active"></div><div class="ct-dot"></div><div class="ct-dot"></div>
    <div class="ct-dot"></div><div class="ct-dot"></div><div class="ct-dot"></div>
  </div>
  <section class="ct-step active visible">
    <h1>{title}</h1>
    <p class="ct-sub">{subtitle}</p>
    <div class="ct-actions">
      <button type="button" class="ct-btn primary" data-goto="1">开始建档</button>
    </div>
    {f'<div class="ct-credits">{credits}</div>' if credits else ''}
  </section>
  <section class="ct-step">
    <h2>第一步 · 选择身份</h2>
    <div id="ct-identities" class="ct-grid"></div>
    <div class="ct-actions">
      <button type="button" class="ct-btn" data-goto="0">返回</button>
      <button type="button" class="ct-btn primary" data-goto="2">下一步</button>
    </div>
  </section>
  <section class="ct-step">
    <h2>第二步 · 选择人物与称呼</h2>
    <div id="ct-companions" class="ct-grid"></div>
    <div class="ct-field"><label for="ct-name">主角称呼（可留空）</label><input id="ct-name" class="ct-input" type="text" placeholder="输入你的名字"></div>
    <div class="ct-field"><label for="ct-note">背景补充（可选）</label><input id="ct-note" class="ct-input" type="text" placeholder="一句随身物件或入场目的"></div>
    <div class="ct-actions">
      <button type="button" class="ct-btn" data-goto="1">上一步</button>
      <button type="button" class="ct-btn primary" data-goto="3">下一步</button>
    </div>
  </section>
  <section class="ct-step">
    <h2>第三步 · 选择起点</h2>
    <div id="ct-starts" class="ct-grid"></div>
    <div class="ct-actions">
      <button type="button" class="ct-btn" data-goto="2">上一步</button>
      <button type="button" class="ct-btn primary" data-goto="4">预览档案</button>
    </div>
  </section>
  <section class="ct-step">
    <h2>档案预览</h2>
    <div id="ct-preview" class="ct-preview"></div>
    <div class="ct-actions">
      <button type="button" class="ct-btn" data-goto="3">返回修改</button>
      <button type="button" id="ct-send" class="ct-btn primary">签发并进入故事</button>
    </div>
  </section>
  <section class="ct-step">
    <h2>已签发</h2>
    <p id="ct-dispatch-status" class="ct-sub"></p>
    <div id="ct-fallback" style="display:none;">
      <textarea id="ct-fallback-text" class="ct-input" rows="6" readonly></textarea>
      <div class="ct-actions" style="margin-top:10px;">
        <button type="button" id="ct-copy" class="ct-btn primary">全选复制档案</button>
      </div>
    </div>
    <div class="ct-actions" style="margin-top:10px;">
      <button type="button" class="ct-btn" data-goto="4">回到预览</button>
    </div>
  </section>
</div>
<script>
{js_code}
</script>
</body>
</html>"""
    return html_doc, js_code


def build_ui_template(cfg, theme):
    term = cfg.get("terminal") or {}
    tid = str(term.get("id", "card_status_terminal"))
    tname = str(term.get("name", "局势终端"))
    variables = term.get("variables") or []
    init_state = {}
    schema = {}
    rows_html = []
    snap_html = []
    for v in variables:
        k = str(v["key"])
        lbl = html.escape(str(v.get("label", k)))
        vtype = str(v.get("type", "string"))
        default_val = v.get("default", 0 if vtype in ("number", "integer") else "未定")
        init_state[k] = default_val
        schema[k] = {"type": "number" if vtype in ("number", "integer") else "string", "label": v.get("label", k)}
        rows_html.append(f'<div class="ct-t-item"><span class="ct-t-k">{lbl}</span><span class="ct-t-v">{{{{{k}}}}}</span></div>')
        snap_html.append(f'<span data-k="{html.escape(k)}">{{{{{k}}}}}</span>')

    tpl_html = (
        f'<div class="ct-terminal" data-wpp-reset-guard="1" style="background:{theme["panel"]};color:{theme["ink"]};'
        f'border:1px solid {theme["border"]};border-radius:{theme["radius"]};padding:12px;max-width:100%;font-size:13px;">'
        f'<div style="font-weight:700;color:{theme["accent2"]};margin-bottom:8px;letter-spacing:0.5px;">{html.escape(tname)}</div>'
        f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;">'
        + "".join(rows_html)
        + '</div>'
        + '<div class="ct-snapshot" style="display:none;">' + "".join(snap_html) + '</div>'
        + '</div>'
    )
    return {
        "id": tid,
        "name": tname,
        "htmlTemplate": tpl_html,
        "initialVariableState": dict(init_state),
        "variableState": dict(init_state),
        "variableSchema": schema,
    }


def make_regex(rid, name, find, rep, placement, md_only=True, prompt_only=False, min_depth=None):
    obj = {
        "id": rid,
        "scriptName": name,
        "name": name,
        "findRegex": find,
        "replacement": rep,
        "replaceString": rep,
        "placement": placement,
        "enabled": True,
        "disabled": False,
        "markdownOnly": md_only,
        "promptOnly": prompt_only,
    }
    if min_depth is not None:
        obj["minDepth"] = min_depth
    return obj


def build_regex_scripts(cfg, theme, opening_html):
    marker = str(cfg.get("opening_marker", "CARD_OPENING_MARK"))
    safe_marker = "".join(f"\\{c}" if c in r".^$*+?()[]{}|\\" else c for c in marker)
    style_block = (
        f"<style>{build_tokens_css(theme)}"
        f".ct-prose{{background:var(--ct-panel);color:var(--ct-ink);border:1px solid var(--ct-border);"
        f"border-radius:var(--ct-radius);padding:14px 16px;line-height:1.78;max-width:100%;}}"
        f".ct-quote{{color:var(--ct-quote);font-weight:500;}}"
        f".ct-mono{{color:var(--ct-muted);font-style:italic;}}"
        f".ct-t-item{{background:var(--ct-panel-2);padding:6px 8px;border-radius:6px;min-width:0;}}"
        f".ct-t-k{{display:block;font-size:11px;color:var(--ct-muted);}}"
        f".ct-t-v{{display:block;font-size:13px;color:var(--ct-ink);word-break:break-word;}}"
        f"</style>"
    )
    return [
        make_regex("ct-opening-render", "开场白注入", f"/^{safe_marker}$/gm", opening_html, [2], True, False),
        make_regex("ct-ui-updates-hide", "UI更新块隐藏", r"/<ui_template_updates>[\s\S]*?<\/ui_template_updates>/gi", "", [2], True, False),
        make_regex("ct-datablock-hide", "数据块兜底隐藏", r"/<(?:state_sync|hidden_data)>[\s\S]*?<\/(?:state_sync|hidden_data)>/gi", "", [2], True, False),
        make_regex("ct-old-updates-prune", "旧轮UI更新块清理", r"/<ui_template_updates>[\s\S]*?<\/ui_template_updates>/gi", "", [2], False, True, min_depth=1),
        make_regex("ct-prose-shell", "正文容器", r"/^(?!\s*<(?:!doctype|html|style|div\s+class=\"ct-))([\s\S]+)$/i", '<div class="ct-prose">$1</div>', [2], True, False),
        make_regex("ct-quote-color", "对白上色", r"/([“「][^”」\n]{1,220}[”」])/g", '<span class="ct-quote">$1</span>', [2], True, False),
        make_regex("ct-thought-style", "心理独白渲染", r"/（([^）\n]{1,120})）/g", '<span class="ct-mono">（$1）</span>', [2], True, False),
        make_regex("ct-global-style", "全局样式注入", r"/(<div class=\"ct-prose\">)/", style_block + "$1", [2], True, False),
    ]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", required=True, help="ui_config.json 路径")
    ap.add_argument("--out-dir", required=True, help="输出目录")
    ap.add_argument("--apply-meta", help="可选：同步写入工程的 card_meta.json")
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    theme = resolve_theme(cfg)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    opening_html, js_code = build_opening_html(cfg, theme)
    # Syntax-check generated JS with node --check
    js_tmp = out_dir / "opening_check.js"
    js_tmp.write_text(js_code, encoding="utf-8")
    r = subprocess.run(["node", "--check", str(js_tmp)], capture_output=True, text=True)
    js_tmp.unlink(missing_ok=True)
    if r.returncode != 0:
        raise SystemExit(f"开场白 JS 语法校验失败:\n{r.stderr}")

    ui_tpl = build_ui_template(cfg, theme)
    regex_scripts = build_regex_scripts(cfg, theme, opening_html)

    (out_dir / "tokens.css").write_text(build_tokens_css(theme) + "\n", encoding="utf-8")
    (out_dir / "opening.html").write_text(opening_html, encoding="utf-8")
    (out_dir / "ui_templates.json").write_text(json.dumps([ui_tpl], ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "regex_scripts.json").write_text(json.dumps(regex_scripts, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.apply_meta:
        meta_path = Path(args.apply_meta)
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
        meta["first_mes"] = str(cfg.get("opening_marker", "CARD_OPENING_MARK"))
        meta["regex_scripts"] = regex_scripts
        meta["ui_templates"] = [ui_tpl]
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Updated card_meta: {meta_path}")

    print(
        f"UI Kit compiled OK | theme={theme.get('name', cfg.get('theme'))} | "
        f"opening={len(opening_html)}c | terminal_vars={len(ui_tpl['initialVariableState'])} | "
        f"regex={len(regex_scripts)}"
    )


if __name__ == "__main__":
    main()
