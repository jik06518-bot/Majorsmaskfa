"""Private US N64 button scenarios. Requires QA dependencies and local images."""

import itertools
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
PRIVATE = ROOT / "private"
from check_slot import SLOT_OFFSETS, check_slot

try:
    from mask_fixture import fixture, swap32
except ImportError as err:
    if err.name != "unicorn":
        raise
    fixture = None


class TestMasks(unittest.TestCase):
    @unittest.skipUnless(
        fixture and (PRIVATE / "cycle5.srm").exists(),
        "Requires QA tools and test cycle",
    )
    def test_isolated_owl_slot(self):
        data = (PRIVATE / "cycle5.srm").read_bytes()
        new = fixture(data)
        check_slot(new, "Link")
        flash = SLOT_OFFSETS[0]
        self.assertEqual(new[:flash], data[:flash])
        a, b = [swap32(new[flash + i : flash + i + 0x3CA0]) for i in [0x8000, 0xC000]]
        self.assertEqual(a, b)
        self.assertEqual(a[0x4C:0x50], bytes.fromhex("4d453947"))
        self.assertEqual(a[0x5D:0x60], bytes.fromhex("1b201a"))
        self.assertEqual(a[0x23], 1)
        self.assertEqual(int.from_bytes(a[14:16], "big"), 8)
        self.assertEqual(
            sum(a[:0x100A] + a[0x100C:]) % 65536,
            int.from_bytes(a[0x100A:0x100C], "big"),
        )

    @unittest.skipUnless(
        (PRIVATE / "mask-final-us/report.json").exists(),
        "Requires a completed mask capture",
    )
    def test_c_buttons_in_ikana(self):
        for folder in ("mask-final-us", "mask-preview05"):
            report = PRIVATE / folder / "report.json"
            if folder == "mask-preview05" and not report.exists():
                continue
            with self.subTest(folder=folder):
                trace = json.loads(report.read_text())["mask_trace"]
                events = [row for row in trace if row["entrance"] == 0x2040]
                transitions = [
                    mask
                    for mask, _ in itertools.groupby(r["equipped_mask"] for r in events)
                ]
                self.assertEqual(transitions, [0, 16, 4, 18, 16, 0, 16])
                self.assertGreater(
                    events[-1]["time"],
                    next(e["time"] for e in events if e["equipped_mask"] == 16),
                )
