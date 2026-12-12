#!/usr/bin/env python3
"""只用中性一像素PNG验证文本封包、替换旧块与CRC。"""
import contextlib
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import pack_card_png as packer

TEST_BASE = Path(os.environ.get('CARD_TOOLKIT_TEST_DIR', '${WORKSPACE}/制作文件夹/制卡工作流聚合_v4.2/测试'))

class PackFormatTests(unittest.TestCase):
    def setUp(self):
        TEST_BASE.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(prefix='pack-', dir=TEST_BASE)
        self.root = Path(self.tmp.name)
        self.card = self.root / 'card.json'
        self.card.write_text(json.dumps({'data': {'name': '中性测试', 'character_version': '1.0'}}, ensure_ascii=False), encoding='utf-8')
        self.cover = self.root / 'cover.png'
        self.cover.write_bytes(packer.PNG_MAGIC + packer._chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0)) + packer._chunk(b'IDAT', zlib.compress(b'\x00\xff\xff\xff')) + packer._chunk(b'IEND', b''))

    def tearDown(self):
        self.tmp.cleanup()

    def keys(self, path):
        return [data.partition(b'\x00')[0].decode() for typ, data, _ in packer.read_chunks(path)[1] if typ == b'tEXt']

    def test_all_formats_and_auto_extract(self):
        for mode, keys in [('dual', ['RoleplayHubCard', 'chara']), ('chara', ['chara']), ('rphub', ['RoleplayHubCard'])]:
            with self.subTest(mode=mode), contextlib.redirect_stdout(io.StringIO()):
                out = self.root / (mode + '.png')
                packer.pack(str(self.card), str(self.cover), str(out), mode)
                self.assertEqual(self.keys(out), keys)
                back = self.root / (mode + '.json')
                packer.extract(str(out), str(back), 'auto')
                self.assertEqual(json.loads(back.read_text()), json.loads(self.card.read_text()))
                with self.assertRaises(SystemExit) as ex:
                    packer.verify(str(out), str(self.card), mode)
                self.assertEqual(ex.exception.code, 0)

    def test_repack_removes_old_card_blocks(self):
        with contextlib.redirect_stdout(io.StringIO()):
            old = self.root / 'old.png'
            new = self.root / 'new.png'
            packer.pack(str(self.card), str(self.cover), str(old), 'dual')
            packer.pack(str(self.card), str(old), str(new), 'chara')
            self.assertEqual(self.keys(new), ['chara'])

    def test_crc_damage_is_failure(self):
        with contextlib.redirect_stdout(io.StringIO()):
            out = self.root / 'damaged.png'
            packer.pack(str(self.card), str(self.cover), str(out), 'chara')
            b = bytearray(out.read_bytes())
            b[29] ^= 1
            out.write_bytes(b)
            with self.assertRaises(SystemExit) as ex:
                packer.verify(str(out), str(self.card), 'chara')
            self.assertEqual(ex.exception.code, 1)

if __name__ == '__main__':
    unittest.main()
