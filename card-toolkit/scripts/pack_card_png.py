#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
角色卡 JSON ⇄ PNG（纯标准库）
==============================
RP-Hub 与 SillyTavern 系的卡都塞在 PNG 的 tEXt 块里，但键名和编码不一样：

  RoleplayHubCard  →  原始 JSON，纯 ASCII（中文写成 \\uXXXX）   RP-Hub 原生
  chara            →  base64(UTF-8 JSON)                        SillyTavern / 通用

默认双块；--format chara输出通用单块，--format rphub输出原生单块。\n编码与CRC回读通过不证明发布站点接受或运行期交互正常。

打包
----
  python3 pack_card_png.py --card 卡.json --cover 封面.png -o 卡.png
  python3 pack_card_png.py --card 卡.json --cover 封面.webp -o 卡.png   # 自动转 PNG

拆包 / 校验
-----------
  python3 pack_card_png.py --extract 卡.png -o 还原.json
  python3 pack_card_png.py --verify 卡.png --expect 卡.json      # 逐字段比对

说明
----
· 封面若不是 PNG，会用 dwebp（webp）或 Pillow（其它格式）中转；两者都没有则报错并提示。
· 不写 rp_hub_credit / rp_hub_fingerprint：那是平台自有防盗指纹，算法未知，伪造无益。
· 写出后会自动回读 CRC 与 JSON 一致性，不一致直接非零退出。
"""
import os, sys, json, struct, zlib, base64, subprocess, shutil, argparse
from pathlib import Path

PNG_MAGIC = b'\x89PNG\r\n\x1a\n'


def _chunk(typ, data):
    return (struct.pack('>I', len(data)) + typ + data
            + struct.pack('>I', zlib.crc32(typ + data) & 0xffffffff))


def tEXt(key, value):
    payload = key.encode('latin1') + b'\x00' + value
    return _chunk(b'tEXt', payload)


def read_chunks(path):
    d = Path(path).read_bytes()
    if d[:8] != PNG_MAGIC:
        raise SystemExit(f'✗ 不是 PNG：{path}')
    i, out = 8, []
    while i < len(d):
        ln = struct.unpack('>I', d[i:i + 4])[0]
        typ = d[i + 4:i + 8]
        data = d[i + 8:i + 8 + ln]
        crc = struct.unpack('>I', d[i + 8 + ln:i + 12 + ln])[0]
        out.append((typ, data, crc))
        i += 12 + ln
        if typ == b'IEND':
            break
    return d, out


def png_size(path):
    with open(path, 'rb') as handle:
        d = handle.read(33)
    w, h = struct.unpack('>II', d[16:24])
    return w, h


def ensure_png(cover, tmpdir):
    """把任意封面转成正经 PNG，返回路径。"""
    if cover.lower().endswith('.png'):
        return cover
    base = os.path.splitext(os.path.basename(cover))[0]
    out = os.path.join(tmpdir, base + '_cover.png')
    if cover.lower().endswith('.webp'):
        dwebp = shutil.which('dwebp')
        if dwebp:
            subprocess.run([dwebp, '-quiet', cover, '-o', out], check=True)
            return out
        hint = 'webp 封面需要 dwebp 或 Pillow：apt install webp ／ pip install pillow'
    else:
        hint = '非 PNG 封面需要 Pillow：pip install pillow'
    try:
        from PIL import Image
        Image.open(cover).convert('RGB').save(out, 'PNG')
        return out
    except Exception:
        raise SystemExit('✗ ' + hint)


def pack(card_path, cover_path, out_path, text_format='dual'):
    card = json.loads(Path(card_path).read_text(encoding='utf-8-sig'))
    hub = json.dumps(card, ensure_ascii=True, separators=(',', ':')).encode('utf-8')
    chr_ = base64.b64encode(json.dumps(card, ensure_ascii=False,
                                       separators=(',', ':')).encode('utf-8'))
    tmpdir = os.path.dirname(os.path.abspath(out_path)) or '.'
    png = ensure_png(cover_path, tmpdir)
    _, chunks = read_chunks(png)

    buf = bytearray(PNG_MAGIC)
    inserted = False
    wanted = {'dual': ('RoleplayHubCard', 'chara'), 'chara': ('chara',),
              'rphub': ('RoleplayHubCard',)}[text_format]
    for typ, data, _crc in chunks:
        # Cover may already be a card: replace old card blocks instead of doubling payload.
        if typ == b'tEXt' and data.partition(b'\x00')[0] in (b'RoleplayHubCard', b'chara'):
            continue
        if typ == b'IEND' and not inserted:
            if 'RoleplayHubCard' in wanted:
                buf += tEXt('RoleplayHubCard', hub)
            if 'chara' in wanted:
                buf += tEXt('chara', chr_)
            inserted = True
        buf += _chunk(typ, data)
        if typ == b'IEND':
            break
    if not inserted:
        raise SystemExit('✗ 源 PNG 没有 IEND，文件损坏')
    tmp = str(out_path) + '.tmp'
    with open(tmp, 'wb') as handle:
        handle.write(buf)
    os.replace(tmp, out_path)

    # 回读自检
    d = Path(out_path).read_bytes()
    i, txt, crc_ok = 8, {}, True
    while i < len(d):
        ln = struct.unpack('>I', d[i:i + 4])[0]
        typ, data = d[i + 4:i + 8], d[i + 8:i + 8 + ln]
        if zlib.crc32(typ + data) & 0xffffffff != struct.unpack('>I', d[i + 8 + ln:i + 12 + ln])[0]:
            crc_ok = False
        if typ == b'tEXt':
            k, _, v = data.partition(b'\x00')
            txt[k.decode('latin1')] = v
        i += 12 + ln
        if typ == b'IEND':
            break
    matches = {key: json.loads(txt[key] if key == 'RoleplayHubCard'
                              else base64.b64decode(txt[key])) == card for key in wanted}
    w, h = png_size(out_path)
    print(f'✓ 写出 {out_path}')
    print(f'  尺寸 {w}×{h} ｜ {os.path.getsize(out_path) / 1024 / 1024:.2f} MB ｜ CRC 全对：{crc_ok}')
    print(f'  tEXt 键：{list(txt.keys())}')
    print(f'  回读一致：{matches}')
    if not (crc_ok and all(matches.values())):
        raise SystemExit('✗ 自检未通过')
    print(f'  作品：{card["data"].get("name")} ｜ 版本：{card["data"].get("character_version")}')


def extract(png_path, out_path, which='RoleplayHubCard'):
    _, chunks = read_chunks(png_path)
    txt = {}
    for typ, data, _ in chunks:
        if typ in (b'tEXt', b'iTXt'):
            k, _, v = data.partition(b'\x00')
            txt[k.decode('latin1', 'replace')] = v
    if which == 'auto':
        which = next((key for key in ('RoleplayHubCard', 'chara') if key in txt), '')
    if which not in txt:
        raise SystemExit(f'✗ 图里没有 {which}；现有键：{list(txt.keys())}')
    raw = txt[which]
    try:
        card = json.loads(raw)
    except Exception:
        card = json.loads(base64.b64decode(raw + b'=' * ((4 - len(raw) % 4) % 4)))
    tmp = str(out_path) + '.tmp'
    Path(tmp).write_text(json.dumps(card, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(tmp, out_path)
    print(f'✓ 拆出 {which} → {out_path}')
    print(f'  作品：{card["data"].get("name")} ｜ 版本：{card["data"].get("character_version")}')
    return card


def verify(png_path, expect_path, text_format='dual'):
    card = json.loads(Path(expect_path).read_text(encoding='utf-8-sig'))
    _, chunks = read_chunks(png_path)
    txt = {}
    for typ, data, _ in chunks:
        if typ == b'tEXt':
            k, _, v = data.partition(b'\x00')
            txt[k.decode('latin1')] = v
    crc_ok = all(zlib.crc32(typ + data) & 0xffffffff == crc for typ, data, crc in chunks)
    print(f'  CRC 全对：{crc_ok}')
    wanted = {'dual': ('RoleplayHubCard', 'chara'), 'chara': ('chara',),
              'rphub': ('RoleplayHubCard',)}[text_format]
    ok = crc_ok
    for key in wanted:
        if key not in txt:
            print(f'  ✗ 缺 {key}')
            ok = False
        else:
            back = json.loads(txt[key] if key == 'RoleplayHubCard'
                              else base64.b64decode(txt[key]))
            same = back == card
            print(f'  {key}: {"一致" if same else "★不一致"}')
            ok = ok and same
    w, h = png_size(png_path)
    print(f'  尺寸 {w}×{h}')
    sys.exit(0 if ok else 1)


def main():
    ap = argparse.ArgumentParser(description='角色卡 JSON ⇄ PNG')
    ap.add_argument('--card', help='要打包的卡 JSON')
    ap.add_argument('--cover', help='封面图（png/webp/jpg）')
    ap.add_argument('-o', '--out', help='输出路径')
    ap.add_argument('--extract', help='从 PNG 拆出 JSON')
    ap.add_argument('--key-name', default='auto', help='拆包选择文本块，默认自动识别')
    ap.add_argument('--format', choices=['dual', 'chara', 'rphub'], default='dual',
                    help='打包/验证期望块：双块、通用单chara、原生单块')
    ap.add_argument('--verify', help='校验 PNG 内嵌内容')
    ap.add_argument('--expect', help='配合 --verify：源卡 JSON')
    a = ap.parse_args()

    if a.extract:
        extract(a.extract, a.out or 'card_extracted.json', a.key_name)
    elif a.verify:
        if not a.expect:
            ap.error('--verify 需要同时给 --expect 源卡 JSON')
        verify(a.verify, a.expect, a.format)
    elif a.card and a.cover and a.out:
        pack(a.card, a.cover, a.out, a.format)
    else:
        ap.print_help()
        sys.exit(2)


if __name__ == '__main__':
    main()
