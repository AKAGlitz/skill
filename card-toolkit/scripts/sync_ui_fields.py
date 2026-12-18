#!/usr/bin/env python3
"""UI 多字段同步器 + 分叉检测（RP-Hub 卡通用防复发闸门）

用法：
    python3 sync_ui_fields.py 卡.json            # 检测模式：报告分叉，非零退出
    python3 sync_ui_fields.py 卡.json --fix      # 修复模式：以 extensions.rp_hub_ui_templates 为源同步三字段

三个字段位阶（RP-Hub 导入解析顺序，core-utils.js:709）：
    1. data.uiTemplates                  ← 宿主实际读的第一优先
    2. data.ui_templates
    ...
    6. data.extensions.rp_hub_ui_templates ← 历史上各 build 改的那份

规则：三份内容必须 byte 级一致。任何分叉 = 交付禁止。
"""
import json, sys, hashlib

FIELDS = [
    ('data.uiTemplates', lambda d: d.get('uiTemplates')),
    ('data.ui_templates', lambda d: d.setdefault('ui_templates', [])),
    ('ext.ui_templates', lambda d: d.setdefault('extensions', {}).setdefault('ui_templates', [])),
    ('ext.rp_hub_ui_templates', lambda d: d.setdefault('extensions', {}).setdefault('rp_hub_ui_templates', [])),
]

def digest(t):
    if not isinstance(t, list) or not t:
        return None
    m = hashlib.sha256()
    for x in t:
        # 排除平台导入时本来就会剥掉/重置的 ephemeral 字段
        e = {k: v for k, v in x.items() if k not in {'changeLog', 'runtimeByCharacter', 'id'}}
        m.update(json.dumps(e, ensure_ascii=False, sort_keys=True).encode())
    return m.hexdigest()[:16], len(json.dumps(t, ensure_ascii=False))

def main():
    path = sys.argv[1]
    fix = '--fix' in sys.argv
    d = json.loads(open(path, encoding='utf-8').read())['data']
    # 确保三条路径至少是 list
    vals = {}
    for name, getter in FIELDS:
        cur = getter(d)
        vals[name] = digest(cur)
    sigs = {v[0] for v in vals.values() if v}
    if len(sigs) <= 1:
        nonnull = [v for v in vals.values() if v]
        if not nonnull:
            print('[OK] 无 UI 模板（0/4 在场）')
            return 0
        base = nonnull[0]
        print(f'[OK] 字段一致（{len(nonnull)}/4 在场） {base[0]} | {base[1]}字节')
        for n, v in vals.items():
            print(f'    {n}: {v[0] if v else "(空-以他份为准)"} {v[1] if v else 0}B')
        # 空字段视为与存活份一致（如 data.ui_templates 本来就没人写）
        return 0
    print('[DIVERGED] UI 字段分叉——交付禁止：')
    for n, v in vals.items():
        print(f'    {n}: {v[0] if v else "(空)"} {v[1] if v else 0}B')
    if not fix:
        print('    修复：python3 sync_ui_fields.py %s --fix（以 ext.rp_hub_ui_templates 为源）' % path)
        return 1
    src = d.get('extensions', {}).get('rp_hub_ui_templates') or d.get('uiTemplates') or d.get('ui_templates') or []
    json_out = path
    # 重读整卡写回（保持 data 外字段不动）
    c2 = json.loads(open(path, encoding='utf-8').read())
    c2['data']['uiTemplates'] = json.loads(json.dumps(src))
    c2['data']['ui_templates'] = json.loads(json.dumps(src))
    c2['data'].setdefault('extensions', {})['ui_templates'] = json.loads(json.dumps(src))
    c2['data']['extensions']['rp_hub_ui_templates'] = json.loads(json.dumps(src))
    open(json_out, 'w', encoding='utf-8').write(json.dumps(c2, ensure_ascii=False, indent=2))
    print('[FIXED] 四路 UI 字段已同步一致。')
    return 0

if __name__ == '__main__':
    sys.exit(main())
