"""Small fixtures for the renderer plus an optional check of both private builds."""

import json
import struct
import sys
import unittest
from pathlib import Path

import crunch64
import ipl3checksum
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_fa import ATLAS, BANK, CODE, Cartridge
from extract_messages import MM_SOURCE, REDUX_MD5, load_rom
from native_ui import encode, name_archive
from rtl import FONTS, Compiler, records, strips
from verify_base import redux_settings

sys.path.insert(0, str(MM_SOURCE / "tools"))
import itertools

from text import msgdis
from version import version_config


class TestRender(unittest.TestCase):
    def setUp(self):
        self.decoder = msgdis.MessageDecoderNES()

    def test_right_first(self):
        im = Image.new("L", (17, 16))
        im.putpixel((16, 0), 255)
        im.putpixel((0, 0), 128)
        first, last = strips(im)
        self.assertEqual((len(first), first[7], last[7]), (128, 15, 8))
        for fmt, length in (("i4", 128), ("ia8", 256), ("ia4", 128)):
            self.assertEqual(len(encode(Image.new("L", (16, 16)), fmt)), length)

    def test_embedded_control_bytes(self):
        raw = bytes(11) + b"\x1e\xbf\x00a\x11b\xbf\x00"
        self.assertEqual(
            [n for n, _ in records(raw, self.decoder.control_codes)],
            ["SFX", "TEXT", "NEWLINE", "TEXT", "END"],
        )

    def test_positions(self):
        for font, path in FONTS.items():
            if not path.is_file():
                self.skipTest("Fetch both font references first")
            c = Compiler(font, self.decoder)
            data = c.compile(bytes(11) + b"a\x11b\xbf", ["جنگل", "جنگل"])
            first = data[11:15]
            self.assertEqual(first[:2], bytes([128, 258 - 12 - 32]))
            self.assertEqual(data.count(first), 2)
            self.assertGreater(len(c.tiles), 1)
            with self.assertRaises(ValueError):
                c.compile(bytes(11) + b"a\xbf", ["جنگل " * 50])
            with self.assertRaisesRegex(ValueError, "Unsupported"):
                c.compile(bytes(11) + b"\xf1\xbf", [])

    def test_all_atlas_banks(self):
        compiler = Compiler("vazirmatn", self.decoder)
        compiler.output = bytearray()
        compiler.slots = compiler.decoded = 0
        for n in (0, 65535, 65536, 131072, 262143):
            compiler.tiles = {b"test": n}
            compiler.add(50, b"test")
            marker, x, low = struct.unpack(">BBH", compiler.output[-4:])
            self.assertEqual(((marker - 128) << 16 | low, x), (n, 18))
        compiler.tiles = {b"test": 262144}
        with self.assertRaises(ValueError):
            compiler.add(50, b"test")

    def test_growth(self):
        cart = object.__new__(Cartridge)
        cart.spaces = []
        cart.image = bytearray(32 << 20)
        self.assertEqual(cart.allocate(1024), 32 << 20)
        self.assertEqual(len(cart.image), 64 << 20)
        self.assertEqual(cart.allocate(1024), (32 << 20) + 1024)
        with self.assertRaises(ValueError):
            cart.allocate(32 << 20)

    def test_fields_and_credits(self):
        c = Compiler("vazirmatn", self.decoder)
        for token in [0x16, 0xD4, 0x0D, 0xCD, 0xC8, 0xCC]:
            data = c.compile(bytes(11) + bytes([token, 191]), [])
            self.assertEqual(data[15:17], bytes([token, 191]))
        if FONTS["vazirmatn"].is_file():
            data = c.credits(
                b"\x08\x06\x40abc\x09\x11\x00\x02\x02",
                ["ABC"],
                msgdis.MessageDecoderCredits(),
            )
            self.assertTrue(data.startswith(b"\x08\x06\x40\x80"))
            self.assertIn(b"\x09\x11\x00\x02\x02", data)

    def test_archive_repack(self):
        a = bytes(crunch64.yaz0.compress(bytes(1024)))
        orig = (struct.pack(">II", 8, len(a)) + a).ljust(2048, b"\0")
        out = name_archive(orig, {}, "vazirmatn")
        self.assertEqual(len(out), len(orig))
        self.assertEqual(bytes(crunch64.yaz0.decompress(bytes(out[8:]))), bytes(1024))


def messages(cart):
    data = cart.segment(31)
    bank = cart.segment(-2 if cart.dma[-2].vrom_start == BANK else 29)
    offset = 0x801C6B98 - CODE
    for _ in range(4588):
        mid, ptr, nxt = struct.unpack_from(">H2xI4xI", data, offset)
        yield f"0x{mid:04X}", bank[ptr & 0xFFFFFF : nxt & 0xFFFFFF]
        offset += 8


class TestPreview(unittest.TestCase):
    @unittest.skipUnless(
        (ROOT / "private/preview-01/SHA256SUMS").is_file(), "No local preview-01"
    )
    def test_release(self):
        self.verify_pilot("preview-01", 0x03900000)

    @unittest.skipUnless(
        (ROOT / "private/preview-02/SHA256SUMS").is_file(), "No local preview-02"
    )
    def test_preview_02(self):
        self.verify_pilot("preview-02", ATLAS)

    @unittest.skipUnless(
        (ROOT / "private/preview-03/SHA256SUMS").is_file(), "No local preview-03"
    )
    def test_preview_03(self):
        self.verify_pilot("preview-03", ATLAS)

    @unittest.skipUnless(
        (ROOT / "private/preview-04/SHA256SUMS").is_file(), "No local preview-04"
    )
    def test_preview_04(self):
        self.verify_pilot("preview-04", ATLAS)

    @unittest.skipUnless(
        (ROOT / "private/preview-05/SHA256SUMS").is_file(), "No local preview-05"
    )
    def test_preview_05(self):
        self.verify_pilot("preview-05", ATLAS)

    def verify_pilot(self, directory, atlas):
        from buildtools import dmadata

        config = version_config.load_version_config("n64-us")
        base = load_rom(ROOT / "private/redux.z64", REDUX_MD5)
        orig = Cartridge(base, config)
        baseline = dict(messages(orig))
        expected = {
            k
            for batch in ["intro", "forest", "masks", "time"]
            for k, v in json.loads((ROOT / f"translations/{batch}.json").read_text())[
                "messages"
            ]
        }
        self.assertEqual(len(expected), 47)
        for family in FONTS:
            data = (ROOT / f"private/{directory}/MM-FA-Redux-{family}.z64").read_bytes()
            self.assertEqual(len(data), len(base))
            self.assertEqual(assembled_crc(data), struct.unpack_from(">II", data, 16))
            self.assertEqual(redux_settings(base), redux_settings(data))
            cart = Cartridge(base, config)
            cart.image = data
            cart.dma = dmadata.read_dmadata(memoryview(data), config.dmadata_start)
            self.assertEqual([e.vrom_start for e in cart.dma[-2:]], [BANK, atlas])
            ranges = sorted(
                (e.rom_start, e.rom_end or e.rom_start + e.vrom_end - e.vrom_start)
                for e in cart.dma
                if e.rom_start != 0xFFFFFFFF
            )
            self.assertTrue(
                all(b <= c for (a, b), (c, d) in itertools.pairwise(ranges))
            )
            self.assertLessEqual(ranges[-1][-1], len(data))
            if directory == "preview-05":
                from inspect_ui import extra_samples

                extra = dict(extra_samples(cart))
                self.assertEqual(len(extra), 27)
                for key, old in extra_samples(orig):
                    self.assertTrue(extra[key].getbbox())
                    self.assertNotEqual(extra[key].tobytes(), old.tobytes())
                self.assertEqual(
                    cart.segment(1544)[0x6540:0x6544], bytes.fromhex("98300000")
                )
                self.assertEqual(
                    cart.segment(37)[0x6444:0x6448], bytes.fromhex("a424b3c8")
                )
                self.assertEqual(
                    cart.segment(37)[0xADE0:0xADE4], bytes.fromhex("a438b608")
                )
                self.assertEqual(
                    cart.segment(38)[0x27B64:0x27B68], bytes.fromhex("97020000")
                )
            if directory == "preview-04":
                from inspect_ui import calendar_samples

                images = list(calendar_samples(cart))
                self.assertEqual(len(images), 8)
                for (key, image), (oldkey, old) in zip(
                    images, calendar_samples(orig), strict=True
                ):
                    self.assertEqual(key, oldkey)
                    self.assertTrue(image.getbbox())
                    self.assertNotEqual(image.tobytes(), old.tobytes())
                self.assertEqual(cart.segment(23)[0x32B0:], orig.segment(23)[0x32B0:])
                self.assertEqual(cart.segment(23)[:0x1F70], orig.segment(23)[:0x1F70])
            if directory in ("preview-03", "preview-04", "preview-05"):
                from inspect_ui import samples
                from player_names import LETTERS, SHORTCUTS, joins

                self.assertEqual(len(list(samples(cart))), 222)
                payload = cart.segment(1544)
                self.assertFalse(any(payload[0x7E00:0x7F00]))
                self.assertEqual(payload[0x7FC0:0x7FE7], bytes(map(joins, LETTERS)))
                self.assertEqual(
                    payload[0x7F80:0x7FB4],
                    bytes(96 + LETTERS.index(c) for c in LETTERS + SHORTCUTS),
                )
                self.assertEqual(payload[0x7F40:0x7F74], bytes(range(10, 62)))
                for offset in range(0x10000, 0x14E00, 128):
                    self.assertTrue(any(payload[offset : offset + 128]))
            rebuilt = dict(messages(cart))
            self.assertEqual(baseline.keys(), rebuilt.keys())
            self.assertEqual(
                {k for k in baseline if baseline[k] != rebuilt[k]}, expected
            )
            for k in expected:
                self.assertEqual(rebuilt[k][:11], baseline[k][:11])
            self.assertEqual(cart.segment(30), orig.segment(30))
            for idx in (17, 18):
                stream = cart.segment(idx)
                start = struct.unpack_from(">I", stream)[0]
                offsets = [0, *struct.unpack_from(f">{start // 4 - 1}I", stream, 4)]
                for a, b in itertools.pairwise(offsets):
                    self.assertLess(a, b)
                    self.assertEqual(
                        len(crunch64.yaz0.decompress(stream[start + a : start + b])),
                        1024,
                    )


def assembled_crc(data):
    return tuple(ipl3checksum.CICKind.CIC_X105.calculateChecksum(data))
