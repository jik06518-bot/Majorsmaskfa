"""Regression checks on the full release and the private user translation."""

import json
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from translation_batches import check

try:
    from check_cycle import load_cart, machine, reg
    from mask_fixture import MASK_ITEMS, SLOT_OFFSETS, fixture, swap32
    from probe_game_bugs import probe, run_until
except ImportError as err:
    if err.name != "unicorn":
        raise
    machine = None

PRIVATE = ROOT / "private"
MERGED = PRIVATE / "06/run1/merged.json"
FOLDER = PRIVATE / "preview-06"


class TestRelease(unittest.TestCase):
    @unittest.skipUnless(MERGED.exists(), "Requires private translations")
    def test_translated_rows(self):
        src = PRIVATE / "n64-us-redux-drive/translation-source.json"
        check(json.loads(src.read_text()), [MERGED], True)
        data = json.loads(MERGED.read_text())
        self.assertEqual([len(data[k]) for k in ("messages", "credits")], [4507, 44])
        menu = json.loads((ROOT / "translations/names.json").read_text())[
            "item_name_static"
        ]
        for item in range(0x32, 0x4A):
            self.assertEqual(
                menu[str(item)], dict(data["messages"])[f"0x{0x1700 + item:04X}"][0]
            )

    @unittest.skipUnless(
        machine and (PRIVATE / "cycle5.srm").exists(), "Requires cycle test"
    )
    def test_mask_slots(self):
        self.assertEqual(sorted(MASK_ITEMS), list(range(0x32, 0x4A)))
        data = (PRIVATE / "cycle5.srm").read_bytes()
        offset = SLOT_OFFSETS[0] + 0x8000
        for first in range(0x32, 0x4A, 3):
            items = bytes(range(first, first + 3))
            updated = fixture(data, items)
            record = swap32(updated[offset : offset + 0x3CA0])
            self.assertEqual(record[0x4D:0x50], items)
            for slot, item in zip(record[0x5D:0x60], items, strict=True):
                self.assertEqual(record[slot + 0x70], item)
        with self.assertRaises(ValueError):
            fixture(data, (0x32, 0x33, 0x4A))

    @unittest.skipUnless(
        machine and (FOLDER / "SHA256SUMS").exists(), "Requires preview-06"
    )
    def test_twenty_four_clock_hours(self):
        for font in ["vazirmatn", "arad"]:
            cart = load_cart(FOLDER / f"MM-FA-Redux-{font}.z64")
            self.assertEqual(probe(bytes(cart.segment(31)))[-1], [23, 23, 0])
            cpu = machine(cart)
            hours = struct.unpack(">24H", cpu.mem_read(0x1BFB38, 48))
            self.assertEqual(hours[0], 0)
            self.assertEqual(sorted(set(hours)), list(hours))
            for index, start in enumerate(hours):
                end = hours[index + 1] - 1 if index < 23 else 0xFFFF
                for tick in (start, (start + end) // 2, end):
                    cpu.reg_write(reg.UC_MIPS_REG_SP, 0x80710000)
                    cpu.reg_write(reg.UC_MIPS_REG_A1, tick)
                    cpu.reg_write(reg.UC_MIPS_REG_T0, 0)
                    run_until(cpu, 0x8011A664, 0x8011A6AC)
                    self.assertEqual(cpu.reg_read(reg.UC_MIPS_REG_PC), 0x8011A6AC)
                    self.assertEqual(
                        cpu.reg_read(reg.UC_MIPS_REG_T0), index, (font, tick)
                    )
