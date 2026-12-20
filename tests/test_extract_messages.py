from array import array
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import crunch64

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import extract_messages as exporter

sys.path.insert(0, str(exporter.MM_SOURCE / "tools"))
from buildtools import dmadata


def build_fixture(padding=b"\0"):
    """Make three short synthetic DMA segments and their message tables."""
    header = struct.pack(">HBHHHH", 0x1234, 0xFF, 0xFFFF, 0, 0, 0)
    dialogue = header + b'Open the "sample" gate.\x11\x16\x1C\0\x05\xBF' + padding
    credits = b"Sample credits\x04Test team\x02"
    code = b"".join(struct.pack(">HBxI", *entry) for entry in (
        (0x1234, 0x21, 0x08000000),
        (0xFFFD, 0x00, 0x08000000 + len(dialogue)),
        (0xFFFF, 0x00, 0x00000000),
        (0x2345, 0x10, 0x08000000),
        (0xFFFF, 0x00, 0x00000000),
    ))
    packed = crunch64.yaz0.compress(dialogue)
    data_offset = 4 * dmadata.DmaEntry.SIZE_BYTES
    rom = bytearray(data_offset)
    vrom_start = 0
    for index, (original, stored, compressed) in enumerate((
        (code, code, False), (dialogue, packed, True), (credits, credits, False),
    )):
        end = len(rom) + len(stored) if compressed else 0
        struct.pack_into(
            ">IIII", rom, index * dmadata.DmaEntry.SIZE_BYTES,
            vrom_start, vrom_start + len(original), len(rom), end,
        )
        rom.extend(stored)
        vrom_start += len(original)
    config = SimpleNamespace(
        dmadata_start=0,
        dmadata_segments={
            "code": SimpleNamespace(vram=0x80000000),
            "message_data_static": None,
            "staff_message_data_static": None,
        },
        variables={"sMessageTableNES": 0x80000000, "sMessageTableCredits": 0x80000018},
    )
    return bytes(rom), config


def fixture_catalogs(directory):
    rom, config = build_fixture()
    exporter.extract_segments(rom, config, config.dmadata_segments, directory)
    return exporter.decode_tables(directory, config)


class ExtractionTest(unittest.TestCase):
    def test_extract_and_export_both_tables(self):
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            catalogs = fixture_catalogs(root)
            self.assertEqual(len(catalogs["messages"]), 1)
            message = catalogs["messages"][0]
            self.assertEqual(message["id"], "0x1234")
            self.assertEqual((message["box_type"], message["box_position"]), (2, 1))
            self.assertEqual(message["texts_fa"], [""])
            self.assertEqual(
                [token.get("value", token.get("text")) for token in message["source_tokens"]],
                ['HEADER(0x1234, 0xFF, 0xFFFF, 0x0000, 0x0000, 0x0000)',
                 'Open the "sample" gate.', 'NEWLINE', 'NAME', 'FADE(5)'],
            )
            exporter.write_catalogs(catalogs, root / "out", "synthetic")
            exporter.write_translation_source(catalogs, root / "out", "synthetic")
            compact = json.loads((root / "out" / "translation-source.json").read_text())
            self.assertEqual(compact["messages"], [[
                "0x1234", ['Open the "sample" gate.', ["NEWLINE"], ["NAME"], ["FADE(5)"]],
            ]])
            exported = json.loads((root / "out" / "credits.json").read_text(encoding="utf-8"))
            self.assertEqual(exported["entries"][0]["texts_fa"], ["", ""])
            self.assertIn("[BOX_BREAK]", (root / "out" / "credits.txt").read_text(encoding="utf-8"))
            with self.assertRaises(FileExistsError):
                exporter.write_catalogs(catalogs, root / "out", "synthetic")

    def test_redux_padding_is_handled_only_in_redux_mode(self):
        rom, config = build_fixture(b"\xff\0\xff")
        with tempfile.TemporaryDirectory() as path:
            segments = Path(path)
            exporter.extract_segments(rom, config, config.dmadata_segments, segments)
            with self.assertRaises(AssertionError):
                exporter.decode_tables(segments, config)
            tables = exporter.decode_tables(segments, config, redux=True)
            self.assertEqual(tables["messages"][0]["source_tokens"][-1]["value"], "FADE(5)")

    def test_normalize_all_three_byte_orders_and_reject_wrong_checksum(self):
        normal = bytes.fromhex("80 37 12 40 14 67 83 21")
        digest = hashlib.md5(normal, usedforsecurity=False).hexdigest()
        with tempfile.TemporaryDirectory() as path, patch.object(exporter, "ROM_SIZE", len(normal)):
            rom = Path(path) / "sample"
            for kind in (None, "H", "I"):
                with self.subTest(kind=kind):
                    if kind is None:
                        rom.write_bytes(normal)
                    else:
                        words = array(kind, normal)
                        words.byteswap()
                        rom.write_bytes(words.tobytes())
                    self.assertEqual(exporter.load_rom(rom, digest), normal)
            with self.assertRaisesRegex(ValueError, "MD5"):
                exporter.load_rom(rom, "0" * 32)
            rom.write_bytes(b"short")
            with self.assertRaisesRegex(ValueError, "32 MiB"):
                exporter.load_rom(rom, digest)
