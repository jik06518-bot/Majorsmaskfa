"""Importer checks that never require cartridge bytes or author translations."""

import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from intake import assemble, glyph_errors, raw_rows, unpack


class TestImport(unittest.TestCase):
    def test_zip_isolation(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "pack.zip"
            scratch = Path(temp) / "scratch"
            scratch.mkdir()
            with ZipFile(path, "w") as archive:
                archive.writestr("../example.json", b"[]")
                archive.writestr("/elsewhere/example.json", b"{}")
                archive.writestr("ignore.txt", b"-")
            files = unpack([path], scratch)
            self.assertEqual([p.read_bytes() for p in files], [b"[]", b"{}"])
            self.assertTrue(all(p.parent == scratch for p in files))
            self.assertFalse((Path(temp) / "example.json").exists())

    def test_control_and_glyph_errors(self):
        self.assertEqual(glyph_errors(["A[C-Up]\u200c"], {65}), [])
        self.assertEqual(glyph_errors(["A\u202e🙂"], {65}), ["U+1F642", "U+202E"])

    def test_order_and_sentinel(self):
        code = b"".join(
            struct.pack(">H2xI", k, v)
            for k, v in [(8, 0x7000000), (2, 0x7000002), (0xFFFF, 0)]
        )
        self.assertEqual(
            dict(raw_rows(code, b"abcd", 0, 2)), {"0x0008": b"ab", "0x0002": b"cd"}
        )

    def test_explicit_replacement_and_no_double_import(self):
        src = {"messages": [["0x1F55", ["A", ["NEWLINE"], "B"]]]}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "example.json"
            path.write_text(json.dumps({"messages": [["0x1F55", ["Y", "Z"]]]}))
            self.assertEqual(
                assemble(src, [path], True)["messages"]["0x1F55"], ["Y", "Z"]
            )
            with self.assertRaisesRegex(ValueError, "repeated"):
                assemble(src, [path, path], True)
