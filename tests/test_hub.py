"""Exercise the same o32 image booted by Redux, including the null gfxCtx update."""

import importlib.util
import struct
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
ROM = ROOT / "private/preview-09/MM-FA-Redux-arad.z64"


@unittest.skipUnless(
    ROM.exists()
    and all(importlib.util.find_spec(pkg) for pkg in ("unicorn", "ziglang")),
    "requires private 09, Unicorn and Zig",
)
class TestHub(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from check_cycle import load_cart
        from hub import compile_hub

        cls.cart = load_cart(ROM)
        with TemporaryDirectory(dir=ROOT / "private") as scratch:
            baseline = load_cart(ROOT / "private/redux.z64")
            blob, cls.sym = compile_hub(baseline, "arad", Path(scratch))
        cls.blob = bytes(cls.cart.segment(1544)[0x18000 : 0x18000 + len(blob)])
        if cls.blob != blob:
            raise ValueError("test symbols differ from actual ROM")

    def setUp(self):
        from check_cycle import call, machine

        self.cpu = machine(self.cart)
        self.cpu.mem_write(0x74A000, self.blob)
        self.state = self.sym["prefs"] & 0xFFFFFF
        self.invoke = lambda name, *args: call(self.cpu, self.sym[name], *args)

    def test_clock_bounds(self):
        for day in (1, 2, 3):
            for h in range(6, 30):
                for minute in (0, 30, 59):
                    now = (((h % 24) * 60 + minute) * 65536 + 1439) // 1440
                    last = 29 if day == 3 else 30
                    first = self.invoke("chooseHour", day, now)
                    self.assertEqual(first, h + 1 if h < last else 0)
                    if first:
                        self.invoke("changeHour", 0xFFFFFFFF)
                        self.assertEqual(self.cpu.mem_read(self.state + 8, 1)[0], last)
                        self.invoke("changeHour", 1)
                        self.assertEqual(self.cpu.mem_read(self.state + 8, 1)[0], first)
        for invalid in (0, 4):
            self.assertEqual(self.invoke("chooseHour", invalid, 0x7000), 0)
        self.cpu.mem_write(self.state + 1, b"\x00")
        self.assertEqual(self.invoke("chooseHour", 1, 0x5100), 18)
        self.assertEqual(self.invoke("chooseHour", 2, 0xF000), 30)
        self.assertEqual(self.invoke("chooseHour", 3, 0xF000), 0)

    def test_cancel_before_draw(self):
        # Play_Main clears the display context before Message_Update.
        from check_cycle import SAVE

        self.cpu.mem_write(SAVE + 12, b"\x61\x2b")
        self.cpu.mem_write(0x300020, b"\x40\x00")
        self.cpu.mem_write(0x316929, b"\x00")
        self.invoke("chooseHour", 1, 0x612B)
        self.assertEqual(self.invoke("songInput"), 1)
        self.assertEqual(self.cpu.mem_read(0x316929, 1), b"\x01")
        self.assertEqual(self.cpu.mem_read(SAVE + 12, 2), b"\x61\x2b")

    def test_apply(self):
        from check_cycle import SAVE

        self.cpu.mem_write(0x19F208, bytes.fromhex("03e0000800000000"))
        for hour in range(7, 31):
            self.cpu.mem_write(self.state + 8, bytes([hour]))
            self.invoke("applyHour")
            target = int.from_bytes(self.cpu.mem_read(SAVE + 12, 2), "big")
            self.assertEqual(target * 1440 // 65536, (hour % 24) * 60)

    def test_lighting(self):
        from check_cycle import reg
        from probe_game_bugs import run_until

        cpu = self.cpu
        for name, addr, rgb, enabled, result in (
            ("lightning", 0x800FAF74, 200, 1, 50),
            ("lightning", 0x800FAF74, 200, 0, 200),
            ("fill", 0x800FC444, 255, 1, 75),
            ("fill", 0x800FC444, 255, 0, 200),
            ("fill", 0x800FC444, 0, 1, 200),
        ):
            cpu.mem_write(self.state, bytes([enabled]))
            cpu.reg_write(reg.UC_MIPS_REG_SP, 0x80710000)
            for k in (reg.UC_MIPS_REG_A1, reg.UC_MIPS_REG_A2, reg.UC_MIPS_REG_A3):
                cpu.reg_write(k, rgb)
            cpu.mem_write(0x710010, struct.pack(">II", 200, 3))
            run_until(cpu, self.sym[name], addr)
            sp = cpu.reg_read(reg.UC_MIPS_REG_SP) & 0xFFFFFF
            self.assertEqual(int.from_bytes(cpu.mem_read(sp + 16, 4), "big"), result)

    def test_file_select(self):
        cpu = self.cpu
        cpu.mem_write(0x19F0C8, bytes.fromhex("03e0000800000000"))
        cpu.mem_write(0x324484, bytes.fromhex("00010002"))

        def hit(key):
            cpu.mem_write(0x300020, struct.pack(">H", key))
            self.invoke("updateMenu")
            return tuple(cpu.mem_read(self.state, 4))

        self.assertEqual(hit(0x800), (1, 1, 1, 0))
        self.assertEqual(hit(0x8000), (1, 1, 2, 0))
        self.assertEqual(hit(0x8000), (0, 1, 2, 0))
        self.assertEqual(hit(0x400), (0, 1, 2, 1))
        self.assertEqual(hit(0x100), (0, 0, 2, 1))
        self.assertEqual(hit(0x4000), (0, 0, 1, 1))
        self.assertEqual(hit(0x400), (0, 0, 0, 1))
        self.assertEqual(cpu.mem_read(0x324480, 2), bytes(2))
