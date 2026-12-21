"""Exercise the installed US pause panel, native entry points and forwarding stubs."""

import importlib.util
import struct
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
ROM = ROOT / "private/release-10/MM-FA-Redux-arad.z64"


@unittest.skipUnless(
    ROM.exists()
    and all(importlib.util.find_spec(pkg) for pkg in ("unicorn", "ziglang")),
    "requires private 10, Unicorn and Zig",
)
class TestCheats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from check_cycle import load_cart
        from hub import compile_hub

        cls.cart = load_cart(ROM)
        with TemporaryDirectory(dir=ROOT / "private") as scratch:
            baseline = load_cart(ROOT / "private/redux.z64")
            blob, cls.sym = compile_hub(baseline, "arad", Path(scratch), cheats=True)
        cls.blob = bytes(cls.cart.segment(1544)[0x18000 : 0x18000 + len(blob)])
        if cls.blob != blob:
            raise ValueError("test symbols differ from actual ROM")

    def setUp(self):
        from check_cycle import call, machine

        self.cpu = machine(self.cart)
        self.cpu.mem_write(0x744000, self.blob)
        self.state = self.sym["prefs"] & 0xFFFFFF
        self.invoke = lambda name, *args: call(self.cpu, self.sym[name], *args)

        self.box = self.sym["box"] & 0xFFFFFF
        self.cpu.mem_write(0x19F0C8, bytes.fromhex("03e0000800000000"))
        self.write = self.cpu.mem_write
        self.read = self.cpu.mem_read

    def flags(self, bits):
        self.write(self.box + 6, bytes([bits]))

    def test_health_and_money(self):
        from check_cycle import SAVE, call

        hp = SAVE + 0x36
        money = SAVE + 0x1018
        self.write(hp - 2, struct.pack(">HH", 80, 64))
        self.assertEqual(call(self.cpu, 0x80115908, 0x80300000, -16), 1)
        self.assertEqual(self.read(hp, 2), b"\x00\x30")
        self.flags(5)
        self.assertEqual(call(self.cpu, 0x80115908, 0x80300000, -64), 1)
        self.assertEqual(self.read(hp, 2), b"\x00\x30")
        call(self.cpu, 0x80115908, 0x80300000, 16)
        self.assertEqual(self.read(hp, 2), b"\x00\x40")
        self.write(hp, bytes(2))
        self.assertEqual(call(self.cpu, 0x80115908, 0x80300000, -1), 0)
        call(self.cpu, 0x801159EC, 25)
        call(self.cpu, 0x801159EC, -20)
        self.assertEqual(self.read(money, 2), struct.pack(">h", 25))
        self.flags(0)
        call(self.cpu, 0x801159EC, -20)
        self.assertEqual(self.read(money, 2), struct.pack(">h", 5))

    def test_ammo(self):
        from check_cycle import SAVE, call

        self.write(SAVE + 0xB8, struct.pack(">I", 0x120009))
        for item, bit in [(1, 8), (6, 16), (7, 16), (8, 32), (9, 32), (10, 0), (12, 0)]:
            for flags in (0, 8, 16, 32, 63):
                for delta in (-1, -2, 1):
                    with self.subTest(item=item, flags=flags, delta=delta):
                        self.flags(flags)
                        address = SAVE + 0xA0 + item
                        stock = 1 if item == 12 else 4
                        self.write(address, bytes([stock]))
                        call(self.cpu, 0x80115A14, item, delta)
                        expected = (
                            stock if flags & bit and delta == -1 else stock + delta
                        )
                        if item == 12:
                            expected = max(0, min(expected, 1))
                        self.assertEqual(self.read(address, 1)[0], expected)

    def test_magic(self):
        from check_cycle import SAVE

        self.flags(2)
        self.write(SAVE + 0x36, b"\x00\x20")
        for cap in (48, 96):
            self.write(SAVE + 0x38, bytes([cap // 48, 4]))
            self.write(SAVE + 0x3F2E, struct.pack(">H", cap))
            self.write(SAVE + 0x40, b"\0")
            self.invoke("refill")
            self.assertEqual(self.read(SAVE + 0x39, 1)[0], 4)
            self.write(SAVE + 0x40, b"\1")
            for mode, pause in [(1, 0), (0, 6), (0, 0)]:
                self.write(SAVE + 0x3F28, struct.pack(">H", mode))
                self.write(0x316F1C, struct.pack(">H", pause))
                self.invoke("refill")
                self.assertEqual(
                    self.read(SAVE + 0x39, 1)[0], 4 if mode or pause else cap
                )

    def test_pause(self):
        # Record the edge observed by the original pause handler.
        self.write(0x163A58, bytes.fromhex("9488002003e00008a4880040"))
        self.write(0x316F1C, b"\0\6")

        def tick(press=0, held=0):
            self.write(0x300014, struct.pack(">H", press | held))
            self.write(0x300020, struct.pack(">H", press))
            self.invoke("pauseTick")

        tick(32)
        tick()
        self.assertEqual(self.read(0x300040, 2), b"\0\x20")
        tick()
        self.assertEqual(self.read(0x300040, 2), bytes(2))
        tick(32)
        for _ in range(8):
            tick(held=32)
        self.assertEqual(self.read(self.box, 1)[0], 0)
        tick(held=32)
        self.assertEqual(self.read(self.box, 1)[0], 1)
        tick()
        tick(0x8000)
        tick(0x400)
        tick(0x8000)
        self.assertEqual(self.read(self.box + 6, 1)[0], 3)
        tick(0x2000)
        tick(0x8000)
        tick(16)
        self.assertEqual(self.read(self.box + 6, 2), b"\0\1")
        tick(0x4000)
        self.assertEqual(self.read(self.box, 1)[0], 0)
        self.assertEqual(self.read(0x300040, 2), bytes(2))

    def test_field_alignment(self):
        # Supply native decoded values and exercise the real 0x8015E684
        # trampoline. Only the texture DMA is replaced with a no-op.
        from check_cycle import call, reg

        self.write(0x757900, bytes.fromhex("03e0000800000000"))
        play = 0x300000
        self.write(play + 0x169A0, struct.pack(">f", 0.75))
        for bank in (0, 1):
            self.write(play + 0x167F8, bytes([bank]))
            base = 0x757E00 + 120 * bank
            for token, value, tiles, slack in [
                (0x16, b"\x84" * 4, 0, 94 - 40 - 3),
                (0x16, b"\x84" * 8, 0, 94 - 80 - 3),
                (0xCE, b"77", 2, 64 - 25 - 16 - 3),
                (0xCE, b"1111", 2, 64 - 25 - 32 - 3),
                (0xCD, b"0", 2, 56 - 25 - 8 - 3),
                (0xE7, b"24", 3, 56 - 33 - 16 - 3),
            ]:
                self.write(0x15B198, bytes.fromhex("03e0000800000000"))
                self.invoke("decodeDialogue")
                text = b"\x80" * (tiles + 2) + value + b"\x00\x80\x11\x80"
                self.write(play + 0x1682C, text)
                self.write(play + 0x168F8, struct.pack(">H", len(text)))
                self.write(base, bytes([100]) * 120)
                slot = 0
                anchor = tiles + 1
                for index, char in enumerate(text):
                    if char == 0x80:
                        self.write(
                            play + 0x162F4, bytes([token if index == anchor else 0])
                        )
                        self.write(0x7100DA, struct.pack(">H", index))
                        self.cpu.reg_write(reg.UC_MIPS_REG_A2, slot * 128)
                        call(self.cpu, 0x807578F0, 0x80300000, char)
                    if char >= 32:
                        slot += 1
                self.invoke("reflow")
                self.assertEqual(self.read(base, 1)[0], 100)
                self.assertEqual(
                    self.read(base + 1, tiles + 1), bytes([100 + slack]) * (tiles + 1)
                )
                self.assertEqual(
                    self.read(base + slot - 2, 2), bytes([100 + slack, 100])
                )

    def test_pitch_and_restore(self):
        from unicorn import UC_HOOK_CODE

        # Intercept the draw call after the wrapper has set the row pitch.
        self.write(0x15966C, bytes.fromhex("03e0000800000000"))
        seen = []

        def record(cpu, address, size, data):
            seen.append(struct.unpack(">hh", self.read(0x316902, 4)))

        self.cpu.hook_add(UC_HOOK_CODE, record, begin=0x8015966C, end=0x8015966C)
        for box, choices, lines, height in [
            (0, 0, 1, 12),
            (6, 0, 3, 12),
            (2, 0, 2, 12),
            (8, 0, 3, 12),
            (6, 2, 3, 12),
            (6, 3, 3, 12),
            (7, 0, 3, 12),
            (0, 0, 3, 22),
        ]:
            self.write(0x316812, bytes([box]))
            self.write(0x31692A, bytes([choices]))
            self.write(0x3169E0, struct.pack(">h", lines))
            original = struct.pack(">hh", 150, height)
            self.write(0x316902, original)
            self.invoke("drawDialogue")
            expected = (
                (150 - lines, 14)
                if not choices and height == 12 and box != 7
                else (150, height)
            )
            self.assertEqual(seen.pop(), expected)
            self.assertEqual(self.read(0x316902, 4), original)
