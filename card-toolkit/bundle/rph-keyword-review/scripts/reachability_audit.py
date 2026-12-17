#!/usr/bin/env python3
"""可达性深度审核：逐条判断世界书条目在需要时刻有没有一条真实通路。

用法：
  python3 reachability_audit.py <card.json> [--out 账本.md]

输入是 chara_card_v2/v3 的 JSON（PNG 先用工具箱的封包工具解出 JSON）。
输出是每条动态条目的账本：根可达 / 链可达 / 未达，以及证据等级。
只做静态推演，不证明 AI 会写、玩家会打、宿主会注入；未达不等于永久死键。
"""
import json, re, sys, collections, os

def load(path):
    c = json.load(open(path))
    return c.get('data', c)

def sources(d, es):
    face = '\n'.join(str(d.get(k) or '') for k in
        ['description','personality','scenario','first_mes','mes_example','system_prompt','post_history_instructions'])
    face += '\n' + '\n'.join(d.get('alternate_greetings') or [])
    const = '\n'.join(e['content'] for e in es if e.get('constant'))
    t = (d.get('uiTemplates') or [{}])[0] if (d.get('uiTemplates') or [{}]) else {}
    ivs = t.get('initialVariableState'); vs = t.get('variableSchema')
    ui = (json.dumps(ivs, ensure_ascii=False) if not isinstance(ivs, str) else str(ivs or ''))
    ui += '\n' + (vs if isinstance(vs, str) else json.dumps(vs, ensure_ascii=False))
    html = str(t.get('htmlTemplate') or '')
    return face, const, ui, html

def main():
    path = sys.argv[1]
    out = None
    if '--out' in sys.argv:
        out = sys.argv[sys.argv.index('--out') + 1]
    d = load(path); es = (d.get('character_book') or {}).get('entries', [])
    face, const, ui, html = sources(d, es)
    root_text = face + '\n' + const + '\n' + ui
    others = '\n'.join(e['content'] for e in es if not e.get('constant'))

    def tier(k):
        if k in root_text: return 'A'
        if k in html: return 'B'
        if k in others: return 'C'
        return 'D'

    k2e = collections.defaultdict(list)
    for e in es:
        if e.get('constant'): continue
        for k in set(e.get('keys') or []):
            k2e[k].append(e)

    root = {id(e) for e in es if not e.get('constant') and any(tier(k) == 'A' for k in (e.get('keys') or []))}
    edges = collections.defaultdict(set)
    for x in es:
        if x.get('constant'): continue
        for k, ys in k2e.items():
            if k in x['content']:
                for y in ys:
                    if id(y) != id(x): edges[id(x)].add(id(y))
    seen = set(root); q = list(root)
    while q:
        cur = q.pop()
        for nxt in edges.get(cur, ()):
            if nxt not in seen:
                seen.add(nxt); q.append(nxt)

    rows = []
    for e in es:
        if e.get('constant') or not e.get('keys'): continue
        ts = [tier(k) for k in e['keys']]
        if id(e) in root: route = '根可达'
        elif id(e) in seen: route = '链可达'
        else: route = '未达'
        cnt = collections.Counter(ts)
        if route == '未达' and cnt['D'] == len(ts): hint = '自指死键（全键只在自己条目里）'
        elif route == '未达' and cnt['B']: hint = '仅 UI 静态，查是否真发送'
        elif route == '未达': hint = '链式但上游不可达'
        elif cnt['D'] == len(ts): hint = '根可达（来自上层正文联动）'
        else: hint = '可达'
        rows.append((route != '根可达', route, len(e['content']), e['comment'] or '',
                     f"A{cnt['A']}/B{cnt['B']}/C{cnt['C']}/D{cnt['D']}", hint,
                     '; '.join(str(k)[:40] for k in e['keys'][:3])))
    rows.sort(key=lambda r: (r[1] != '未达', r[1] != '链可达', -r[2]))
    lines = ['# 可达性账本', '',
             f'卡：{d.get("name")}', f'动态条目：{len(rows)}｜根可达：{sum(1 for r in rows if r[1]=="根可达")}｜链可达：{sum(1 for r in rows if r[1]=="链可达")}｜未达：{sum(1 for r in rows if r[1]=="未达")}', '',
             '| 结论 | 字数 | 条目 | 键分级 | 提示 | 键(前3) |', '|---|---|---|---|---|---|']
    for _, route, n, c, tc, hint, ks in rows:
        lines.append(f'| {route} | {n} | {c} | {tc} | {hint} | {ks} |')
    text = '\n'.join(lines) + '\n'
    if out:
        open(out, 'w').write(text)
        print('saved', out)
    print('\n'.join(lines[:8]))
    counts = collections.Counter(r[1] for r in rows)
    print('summary:', dict(counts))

if __name__ == '__main__':
    main()
