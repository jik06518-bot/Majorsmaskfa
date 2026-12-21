"""Run the patched US MIPS instructions with isolated test objects and save data."""

import json
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
try:
    import unicorn as uc
    from check_cycle import SAVE, call, load_cart, machine, reg
    from probe_game_bugs import run_until
except ImportError as exc:
    if exc.name != "unicorn":
        raise
    machine = None

PRIVATE = ROOT / "private"
ROM = PRIVATE / "preview-07/MM-FA-Redux-arad.z64"
PREVIOUS = PRIVATE / "preview-06/MM-FA-Redux-arad.z64"
WIZ = 0x80A45360
ACTOR = 0x80300000


@unittest.skipUnless(machine and ROM.is_file(), "Requires private N64 07 and Unicorn")
class TestN64Stability(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cart = load_cart(ROM)

    def test_c_button_reads(self):
        cpu = machine(self.cart)
        table = 0x1C2410
        base = bytes(cpu.mem_read(table, 570))
        reads = []

        def on_read(cpu, kind, addr, size, value, data):
            reads.append(addr & 0x1FFFFFFF)

        cpu.hook_add(uc.UC_HOOK_MEM_READ, on_read, begin=table, end=table + 800)
        cpu.reg_write(reg.UC_MIPS_REG_T0, 0x80000000 + SAVE)
        cpu.reg_write(reg.UC_MIPS_REG_T2, 4)
        cpu.reg_write(reg.UC_MIPS_REG_SP, 0x80710000)
        for form in range(5):
            cpu.mem_write(SAVE + 0x20, bytes([form]))
            for button in (1, 2, 3):
                for item in range(256):
                    reads.clear()
                    cpu.reg_write(reg.UC_MIPS_REG_A3, button)
                    cpu.mem_write(SAVE + 0x4C + button, bytes([item]))
                    offset = form * 114 + item
                    allowed = item < 114 and base[offset] != 0
                    run_until(cpu, 0x80110F74, 0x80110FF8 if allowed else 0x80110FE0)
                    self.assertEqual(
                        reads,
                        [table + offset] if item < 114 else [],
                        (form, button, item),
                    )
                    self.assertEqual(
                        cpu.reg_read(reg.UC_MIPS_REG_A1), 0x80000000 + SAVE + button
                    )
                    self.assertEqual(cpu.reg_read(reg.UC_MIPS_REG_A2), item)

    def test_wizrobe_platform(self):
        cpu = machine(self.cart)
        cpu.mem_map(0xA00000, 0x100000)
        idx = self.cart.names.index("ovl_En_Wiz")
        cpu.mem_write(WIZ & 0xFFFFFF, bytes(self.cart.segment(idx)))
        cpu.reg_write(reg.UC_MIPS_REG_SP, 0x80710000)
        coords = []
        for i in range(4):
            addr = 0x400000 + i * 0x1000
            xyz = struct.pack(">fff", i * 10, 200 if i == 0 else 50, i * 30)
            coords.append(xyz)
            cpu.mem_write(addr + 0x24, xyz)
            cpu.mem_write(0x300420 + 4 * i, struct.pack(">I", 0x80000000 + addr))
        cpu.mem_write(0x300740, struct.pack(">I", 4))
        for phase in range(4):
            for choice in range(4):
                cpu.mem_write(0x3003B6, struct.pack(">h", phase))
                cpu.reg_write(reg.UC_MIPS_REG_S7, ACTOR)
                cpu.reg_write(reg.UC_MIPS_REG_S3, 4)
                cpu.reg_write(reg.UC_MIPS_REG_S4, 0)
                cpu.reg_write(reg.UC_MIPS_REG_V1, choice)
                cpu.reg_write(reg.UC_MIPS_REG_FP, choice)
                stop = 0x80A46078 if phase in (0, 1) else 0x80A45F14
                run_until(cpu, 0x80A45E5C, stop)
                wanted = 0 if phase == 1 else choice
                self.assertEqual(cpu.mem_read(0x300748, 2), struct.pack(">H", wanted))
                self.assertEqual(cpu.mem_read(0x300024, 12), coords[wanted])
                if phase == 1:
                    self.assertEqual(cpu.mem_read(0x30081C, 48), coords[0] * 4)
                    self.assertEqual(
                        cpu.mem_read(0x3007F2, 8),
                        struct.pack(">hhhh", 128, 118, 108, 98),
                    )

    @unittest.skipUnless(PREVIOUS.is_file(), "Requires prior full translation")
    def test_scope(self):
        old = load_cart(PREVIOUS)
        self.assertEqual(len(old.dma), len(self.cart.dma))
        changed = []
        for i, (a, b) in enumerate(zip(old.dma, self.cart.dma, strict=True)):
            self.assertEqual((a.vrom_start, a.vrom_end), (b.vrom_start, b.vrom_end))
            if (
                old.image[
                    a.rom_start : a.rom_end or a.rom_start + a.vrom_end - a.vrom_start
                ]
                != self.cart.image[
                    b.rom_start : b.rom_end or b.rom_start + b.vrom_end - b.vrom_start
                ]
            ):
                changed.append(i)
        # makerom has the new CRC, dmadata records the new compressed sizes
        # and physical offsets. No UI, mask object or text bank may change.
        self.assertEqual(changed, [0, 2, 31, self.cart.names.index("ovl_En_Wiz")])
        self.assertEqual(old.segment(0)[:16], self.cart.segment(0)[:16])
        self.assertEqual(old.segment(0)[24:], self.cart.segment(0)[24:])
        for idx, sections in (
            (31, [(0x80110F78 - 0x800A5AC0, 56)]),
            (315, [(pos, 4) for pos in (0xB14, 0xB18, 0xB40, 0xB6C)]),
        ):
            before = old.segment(idx)
            after = bytearray(self.cart.segment(idx))
            for pos, size in sections:
                after[pos : pos + size] = before[pos : pos + size]
            self.assertEqual(after, before)

    def test_ocean_deed(self):
        # En_Akindonuts with params=3 (Ikana). Simulate the two transitions
        # around the item handoff. Stop at Message_StartTextbox for each one.
        cpu = machine(self.cart)
        cpu.mem_map(0xB00000, 0x100000)
        cpu.mem_write(
            0xBECBE0,
            bytes(self.cart.segment(self.cart.names.index("ovl_En_Akindonuts"))),
        )

        def conversation(mid):
            cpu.mem_write(0x30033C, struct.pack(">H", mid))
            cpu.reg_write(reg.UC_MIPS_REG_SP, 0x80710000)
            cpu.reg_write(reg.UC_MIPS_REG_A0, ACTOR)
            cpu.reg_write(reg.UC_MIPS_REG_A1, 0x80500000)
            run_until(cpu, 0x80BEE274, 0x801518B0)
            return cpu.reg_read(reg.UC_MIPS_REG_A1)

        cpu.mem_write(0x30001C, b"\x00\x03")
        cpu.mem_write(SAVE + 0x20, b"\x02")
        cpu.mem_write(SAVE + 0x75, b"\x2c")
        cpu.mem_write(SAVE + 0x4D, b"\x2c\x45\x47")
        cpu.mem_write(SAVE + 0x5D, b"\x05\x1b\x1a")
        self.assertEqual(conversation(0x1621), 0x1622)
        self.assertEqual(cpu.mem_read(0x30032C, 2), b"\x00\x01")

        self.assertEqual(call(cpu, 0x80BECFBC, ACTOR), 7)  # GI_RUPEE_HUGE
        self.assertEqual(cpu.mem_read(SAVE + 0x75, 1), b"\xff")
        self.assertEqual(cpu.mem_read(SAVE + 0x4D, 3), b"\xff\x45\x47")
        self.assertEqual(cpu.mem_read(SAVE + 0x5D, 3), b"\xff\x1b\x1a")
        cpu.mem_write(0x30032C, bytes(2))
        self.assertEqual(conversation(0x1622), 0x1623)
        self.assertEqual(cpu.mem_read(0x30032C, 2), b"\x00\x20")
        self.assertEqual(cpu.mem_read(SAVE + 0x24 + 0xED4 + 62, 1), b"\x20")

    @unittest.skipUnless(
        (PRIVATE / "07/book/report.json").exists(), "Requires notebook replay"
    )
    def test_notebook_resume(self):
        report = json.loads((PRIVATE / "07/book/report.json").read_text())
        self.assertEqual(report["image"], ROM.name)
        by_frame = {
            e["frame"]: e for e in report["mask_trace"] if e["entrance"] == 0x2040
        }
        self.assertEqual(
            [by_frame[i]["equipped_mask"] for i in [1590, 1710, 1860, 2490, 3060]],
            [0, 16, 0, 0, 16],
        )
        self.assertEqual(by_frame[2040]["time"], by_frame[2640]["time"])
        self.assertGreater(by_frame[3060]["time"], by_frame[2640]["time"])
