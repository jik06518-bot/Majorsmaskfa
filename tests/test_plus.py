"""Gameplay invariants on the generated images. Requires the optional QA tools."""

import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

try:
    from check_cycle import call, cycle, load_cart, machine, reg
except ImportError as err:
    if err.name != "unicorn":
        raise
    machine = None


FOLDER = ROOT / "private/preview-05"


@unittest.skipUnless(
    machine and (FOLDER / "SHA256SUMS").is_file(), "Requires preview-05 and Unicorn"
)
class TestGameplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cart = load_cart(FOLDER / "MM-FA-Redux-vazirmatn.z64")
        cls.cpu = machine(cls.cart)

    def test_camera(self):
        for health in (0x10, 0x20, 0x40):
            self.assertEqual(call(self.cpu, 0x807544AC, 0, health), 0)

    def test_wallet(self):
        cpu = self.cpu
        for capacity in (99, 200, 500):
            for current in range(capacity):
                for pending in (1, 4, 5, 21, 99):
                    cpu.reg_write(reg.UC_MIPS_REG_A0, capacity)
                    cpu.reg_write(reg.UC_MIPS_REG_V0, pending)
                    cpu.reg_write(reg.UC_MIPS_REG_V1, current)
                    cpu.emu_start(0x80121588, 0x80121598, count=32)
                    self.assertEqual(cpu.reg_read(reg.UC_MIPS_REG_PC), 0x80121598)
                    new = cpu.reg_read(reg.UC_MIPS_REG_T5)
                    left = cpu.reg_read(reg.UC_MIPS_REG_T7)
                    self.assertEqual(current + pending, new + left)
                    self.assertTrue(current < new <= capacity)
                    self.assertEqual(
                        new - current, 5 if min(capacity - current, pending) >= 5 else 1
                    )

    def test_name_copy(self):
        cpu = self.cpu
        for idx in (96, 134, 135, 212, 251):
            src = 0x300000 + 0xC2F0 + idx * 128
            glyph = bytes((idx + i) % 256 for i in range(128))
            cpu.mem_write(src, glyph)
            for bank, slot in ((0, 0), (1, 119)):
                dest = 0x300000 + 0x4A70 + bank * 0x3C00 + slot * 128
                cpu.mem_write(dest - 1, b"!" * 130)
                cpu.mem_write(0x3167F8, bytes([bank]))
                cpu.reg_write(reg.UC_MIPS_REG_S2, 256 + idx)
                cpu.reg_write(reg.UC_MIPS_REG_A2, slot * 128)
                call(cpu, 0x80757B90, 0x80300000, idx)
                self.assertEqual(cpu.mem_read(dest - 1, 130), b"!" + glyph + b"!")

    def test_read_gate(self):
        cpu = self.cpu
        for held, locked, expected in [
            (0, 0, 0x80158694),
            (0x8000, 0, 0x80156FD4),
            (0x8000, 1, 0x80158690),
            (0x4000, 0, 0x80158694),
        ]:
            cpu.reg_write(reg.UC_MIPS_REG_S0, 0x80300000)
            cpu.reg_write(reg.UC_MIPS_REG_SP, 0x80710000)
            cpu.reg_write(reg.UC_MIPS_REG_RA, 0x80400000)
            cpu.mem_write(0x300014, struct.pack(">H", held))
            cpu.mem_write(0x401FF2, struct.pack(">H", locked))
            cpu.emu_start(0x80156FB0, expected, count=10)
            self.assertEqual(cpu.reg_read(reg.UC_MIPS_REG_PC), expected)

    def test_cycle(self):
        source = ROOT / "private/release4-v.srm"
        if not source.exists():
            self.skipTest("Requires a new test file")
        self.assertNotEqual(
            cycle(self.cart, source.read_bytes(), "لینک۴۵"), source.read_bytes()
        )
