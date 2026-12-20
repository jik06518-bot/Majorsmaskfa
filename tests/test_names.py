"""Exercise the actual MIPS name routines with a synthetic save buffer."""

import itertools
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from player_names import LETTERS, SHORTCUTS, glyph, joins, numeral
from rtl import FONTS, REF

try:
    import unicorn as uc
    from unicorn import mips_const as reg
except ImportError:
    uc = None


class TestGlyphs(unittest.TestCase):
    def test_save_copies(self):
        from check_slot import SLOT_OFFSETS, check_slot

        data = bytearray(296960)
        for pos in SLOT_OFFSETS:
            name = bytes.fromhex("76746f713e3e0504")
            data[pos + 0x2C : pos + 0x34] = name
            data[pos + 0x1008 : pos + 0x100A] = sum(name).to_bytes(2, "little")
        check_slot(data, "لینک۴۵")
        with self.assertRaises(ValueError):
            check_slot(data, "لینک۵۴")
        data[SLOT_OFFSETS[1]] = 1
        with self.assertRaisesRegex(ValueError, "checksum"):
            check_slot(data, "لینک۴۵")
        data[SLOT_OFFSETS[1] + 0x1008 : SLOT_OFFSETS[1] + 0x100A] = (
            sum(name) + 1
        ).to_bytes(2, "little")
        with self.assertRaisesRegex(ValueError, "differ"):
            check_slot(data, "لینک۴۵")

    def test_letters(self):
        self.assertEqual(len(set(LETTERS)), 39)
        self.assertEqual(len(LETTERS + SHORTCUTS), 52)
        self.assertFalse(set("اآبپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی") - set(LETTERS))
        for family, path in FONTS.items():
            if not path.exists():
                self.skipTest("Fetch fonts")
            for c, form in itertools.product(LETTERS, range(4)):
                data = glyph(family, c, form)
                self.assertEqual(len(data), 128)
                self.assertTrue(any(data))

    def test_digit_sets(self):
        for family, path in FONTS.items():
            if not path.exists():
                self.skipTest("Fetch fonts")
            for w, h in [(10, 16), (8, 16), (8, 8)]:
                digits = {
                    bytes(v >> 4 for v in numeral(family, i, w, h).tobytes())
                    for i in range(10)
                }
                self.assertNotIn(bytes(w * h), digits)
                self.assertEqual(len(digits), 10)


@unittest.skipUnless(
    uc and (REF / "armips-build/armips").is_file(), "Requires Unicorn and armips"
)
class TestMips(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "names.asm").write_bytes(
                (ROOT / "patch/names.asm").read_bytes()
            )
            subprocess.run(
                [REF / "armips-build/armips", ROOT / "patch/rtl.asm"],
                check=True,
                cwd=temp,
            )
            program = (Path(temp) / "hooks.bin").read_bytes()
        cls.cpu = uc.Uc(uc.UC_ARCH_MIPS, uc.UC_MODE_MIPS32 | uc.UC_MODE_BIG_ENDIAN)
        cls.cpu.mem_map(0, 0x800000)
        cls.cpu.mem_write(0x757900, program)
        cls.cpu.mem_write(0x757FC0, bytes(map(joins, LETTERS)))

    def render(self, name):
        cpu = self.cpu
        cpu.mem_write(0x1EF69C, bytes(name))
        result = []
        for i in range(len(name)):
            stop = 0x80751000
            cpu.reg_write(reg.UC_MIPS_REG_RA, stop)
            cpu.reg_write(reg.UC_MIPS_REG_S0, len(name))
            cpu.reg_write(reg.UC_MIPS_REG_S1, i)
            cpu.emu_start(0x80757B50, stop, count=300)
            self.assertEqual(cpu.reg_read(reg.UC_MIPS_REG_PC), stop)
            result.append(cpu.reg_read(reg.UC_MIPS_REG_S2))
        return result

    def test_numbers_and_legacy(self):
        for raw in ([10, 14, 30, 4, 0], [1, 2, 3, 4, 5, 6, 7, 8], [62, 0, 9, 63, 64]):
            self.assertEqual(self.render(raw), raw)
        self.assertEqual(
            self.render([96, 1, 2, 3, 4, 5, 6, 7]), [1, 2, 3, 4, 5, 6, 7, 352]
        )
        self.assertEqual(
            self.render([1, 2, 96, 0, 8, 62, 3, 4]), [3, 4, 62, 0, 8, 352, 1, 2]
        )

    def test_all_pairs(self):
        for i, j in itertools.product(range(39), repeat=2):
            joined = bool((joins(LETTERS[i]) & 2) and (joins(LETTERS[j]) & 1))
            self.assertEqual(
                self.render([96 + i, 96 + j]),
                [352 + j + 39 * joined, 352 + i + 78 * joined],
            )

    def test_eight_joined(self):
        self.assertEqual(self.render([96] * 8), [391] + [469] * 6 + [430])
