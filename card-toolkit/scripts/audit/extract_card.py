#!/usr/bin/env python3
"""Extract embedded card JSON from an RP-Hub / Tavern PNG."""
import struct, json, base64, zlib, sys, os

def read_png_text(path):
    data = open(path, 'rb').read()
    assert data[:8] == b'\x89PNG\r\n\x1a\n', 'not a PNG'
    pos = 8
    texts = {}
    while pos < len(data):
        ln = struct.unpack('>I', data[pos:pos+4])[0]
        typ = data[pos+4:pos+8]
        chunk = data[pos+8:pos+8+ln]
        if typ == b'tEXt':
            k, _, v = chunk.partition(b'\0')
            texts[k.decode('latin1')] = v.decode('latin1')
        elif typ == b'zTXt':
            k, _, v = chunk.partition(b'\0')
            method, compressed = v[0], v[1:]
            texts[k.decode('latin1')] = zlib.decompress(compressed).decode('utf-8', 'replace')
        elif typ == b'iTXt':
            k, _, rest = chunk.partition(b'\0')
            # compression flag, compression method, language tag, translated keyword, text
            flag = rest[0]; rest = rest[2:]
            _, _, rest = rest.partition(b'\0')
            _, _, text = rest.partition(b'\0')
            if flag:
                text = zlib.decompress(text)
            texts[k.decode('latin1')] = text.decode('utf-8', 'replace')
        pos += 12 + ln
    return texts

def load_card(path):
    texts = read_png_text(path)
    for k in ('RoleplayHubCard', 'chara', 'ccv3'):
        if k in texts:
            raw = texts[k]
            if raw.lstrip().startswith('{'):
                return json.loads(raw)
            return json.loads(base64.b64decode(raw).decode('utf-8'))
    raise SystemExit('no card JSON chunk found: ' + ', '.join(texts))

if __name__ == '__main__':
    card = load_card(sys.argv[1])
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(sys.argv[1])[0] + '.json'
    json.dump(card, open(out, 'w'), ensure_ascii=False, indent=1)
    d = card.get('data', card)
    print('name:', d.get('name'))
    print('saved:', out)
