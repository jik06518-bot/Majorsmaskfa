"""Run actual 08 menu branches and Persian field code from the private build."""

import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
try:
    from check_cycle import call, load_cart, machine, reg
    from probe_game_bugs import run_until
except ImportError as exc:
    if exc.name != "unicorn":
        raise
    machine = None

ROM = ROOT / "private/preview-08/MM-FA-Redux-arad.z64"


@unittest.skipUnless(machine and ROM.is_file(), "Requires private N64 08 and Unicorn")
class TestSmooth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cart = load_cart(ROM)

    def test_shoulder_navigation(self):
        cpu = machine(self.cart)
        cpu.mem_map(0x810000, 0x30000)
        cpu.mem_write(0x8160A0, bytes(self.cart.segment(37)))
        left, right, stick = 0x80821E2C, 0x80821DDC, 0x80821E60
        for held, press, stop in (
            (0, 0, stick),
            (32, 32, left),
            (32, 0, stick),
            (8192, 8192, left),
            (16, 16, right),
            (512, 0, left),
            (256, 0, right),
            (48, 48, right),
            (0x8000, 0x8000, stick),
            (0x2020, 0x2020, left),
        ):
            cpu.reg_write(reg.UC_MIPS_REG_A1, 0x80300000)
            cpu.reg_write(reg.UC_MIPS_REG_V0, held)
            cpu.mem_write(0x30000C, struct.pack(">H", press))
            run_until(cpu, 0x80821DB4, stop)

    def test_units(self):
        cpu = machine(self.cart)
        for fn in (0x80158C04, 0x80158D98, 0x80158A24):
            cpu.mem_write(0x300008, b"\x00\x0b")
            call(cpu, fn, a1=0x80300008)
            self.assertEqual(cpu.mem_read(0x300008, 2), b"\x00\x0a")
        cpu.reg_write(reg.UC_MIPS_REG_SP, 0x80710000)
        cpu.mem_write(0x7100DA, b"\x00\x0b")
        run_until(cpu, 0x8015D694, 0x8015E6E8)
        self.assertEqual(cpu.reg_read(reg.UC_MIPS_REG_T2), 10)

    def test_owl(self):
        from dynamic_fa import warp_art

        cpu = machine(self.cart)
        atlas = self.cart.dma[-1]
        art = warp_art("arad")
        self.assertEqual(bytes(self.cart.segment(-1)[-len(art) :]), art)
        for bank in (0, 1):
            for dest in (*range(12), 0xFFFFFFFF):
                slot = bank * 120 + 111
                cpu.reg_write(reg.UC_MIPS_REG_SP, 0x80710000)
                cpu.reg_write(reg.UC_MIPS_REG_A0, 0x80300000)
                cpu.reg_write(reg.UC_MIPS_REG_S2, 17)
                cpu.reg_write(reg.UC_MIPS_REG_S3, 111 * 128)
                cpu.reg_write(reg.UC_MIPS_REG_V0, dest)
                cpu.mem_write(0x710064, struct.pack(">III", 0x80710100, 0, 0x80710104))
                cpu.mem_write(0x3167F8, bytes([bank]))
                cpu.mem_write(0x757E00 + slot - 1, bytes([86]) + bytes(10))
                cpu.mem_write(0x31682C + 17, bytes(10))
                run_until(cpu, 0x80159300, 0x80080C90)
                self.assertEqual(
                    cpu.reg_read(reg.UC_MIPS_REG_A0), 0x80304A70 + 128 * slot
                )
                self.assertEqual(
                    cpu.reg_read(reg.UC_MIPS_REG_A1),
                    atlas.vrom_end - len(art) + min(10, dest) * 1152,
                )
                self.assertEqual(cpu.reg_read(reg.UC_MIPS_REG_A2), 1152)
                self.assertEqual(
                    cpu.mem_read(0x757E00 + slot, 10),
                    bytes(range(100, 208, 12)) + bytes(1),
                )
                self.assertEqual(
                    cpu.mem_read(0x31682C + 17, 10), b"\x80" * 9 + bytes(1)
                )
                self.assertEqual(
                    cpu.mem_read(0x710100, 6), struct.pack(">IH", 120 * 128, 25)
                )
