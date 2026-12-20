"""Reproduce three US N64 logic bugs in isolation. No save or ROM is written."""

import struct
import sys
from pathlib import Path

import unicorn as uc
from check_cycle import RETURN, SAVE, call, reg
from extract_messages import MM_SOURCE, PROJECT, REDUX_MD5, VERSION, load_rom

PRIVATE = PROJECT / "private"
FILES = {
    "majora-us.z64": "2a0a8acb61538235bc1094d297fb6556",
    "redux.z64": REDUX_MD5,
    "preview-05/MM-FA-Redux-vazirmatn.z64": "6b399e4f6ba003ca343d6de1b6e7a6e2",
    "preview-05/MM-FA-Redux-arad.z64": "d830de9650adb02d5460cd9806ba56fb",
}
PLAY = 0x300000
PLAYER = 0x400000


# Decompressed VROM addresses in MMRedux.txt and Redux src/hacks.asm.
FIXES = {
    "Ikana fountain": (0xB9133E, "0010000e", "010f000e"),
    "fourth heart piece": (0xBA94C8, "14780009", "10000009"),
    "B/C color hooks": (
        0xBB6754,
        "0c0460218fa402e00c046224",
        "0c1d4d578fa402e00c1d4d68",
    ),
    "Goht cutscene": (0xF6DE89, "8d000211a000", "8d0002100000"),
    "mushroom bottle": (0xCD7C44, "023bff231d6b", "023bff231e6b"),
}
CODE = 0xB3C000
WIZROBE = 0xEAEE40
BUTLER = 0xED8C20


def segments(path, checksum):
    import crunch64
    from buildtools import dmadata
    from version import version_config

    image = load_rom(path, checksum)
    config = version_config.load_version_config(VERSION)
    wanted = {CODE, WIZROBE, BUTLER, 0xF6A5A0, 0xCA7F00}
    records = {
        r.vrom_start: r
        for r in dmadata.read_dmadata(memoryview(image), config.dmadata_start)
    }

    def read_at(addr):
        record = records[addr]
        length = record.vrom_end - addr
        if record.is_compressed():
            data = bytes(
                crunch64.yaz0.decompress(image[record.rom_start : record.rom_end])
            )
        else:
            data = image[record.rom_start : record.rom_start + length]
        if len(data) != length:
            raise ValueError(f"Bad segment {addr:#x}")
        return data

    parts = {addr: read_at(addr) for addr in wanted}
    # ZeldaRET US sMaskObjectIds -> gObjectTable -> DMA record, after expansion.
    code = parts[CODE]
    ids = struct.unpack_from(">24H", code, 0x801BFDA0 - 0x800A5AC0)
    if len(set(ids)) != 24 or ids[15] != 0x24E:
        raise ValueError("Unexpected object IDs for Link's masks")
    masks = {}
    for obj in ids:
        start, end = struct.unpack_from(">II", code, 0x801C2740 - 0x800A5AC0 + obj * 8)
        if records[start].vrom_end != end or not 0 < end - start <= 0x3800:
            raise ValueError(f"Bad mask object range {obj:#x}")
        masks[obj] = read_at(start)
    return parts, masks


def compare(parts, original):
    for start in (WIZROBE, BUTLER):
        if parts[start] != original[start]:
            raise ValueError(f"Actor changed at {start:#x}")
    for addr, end in [(0x801229FC, 0x80122BA4), (0x80127438, 0x80127488)]:
        region = slice(addr - 0x800A5AC0, end - 0x800A5AC0)
        if parts[CODE][region] != original[CODE][region]:
            raise ValueError(f"Mask loader changed at {addr:#x}")
    for label, (addr, before, after) in FIXES.items():
        base = max(start for start in parts if start <= addr)
        pos = addr - base
        expected = bytes.fromhex(before if parts is original else after)
        if parts[base][pos : pos + len(expected)] != expected:
            raise ValueError(f"Unexpected {label} bytes at {addr:#x}")


def run_until(cpu, start, stop):
    def stop_here(cpu, address, size, data):
        cpu.emu_stop()

    hook = cpu.hook_add(uc.UC_HOOK_CODE, stop_here, begin=stop, end=stop)
    try:
        cpu.emu_start(start, RETURN, count=1024)
        if cpu.reg_read(reg.UC_MIPS_REG_PC) != stop:
            raise ValueError(
                f"Unexpected control flow from {start:#x} at {cpu.reg_read(reg.UC_MIPS_REG_PC):#x}"
            )
    finally:
        cpu.hook_del(hook)


def probe(code):
    cpu = uc.Uc(uc.UC_ARCH_MIPS, uc.UC_MODE_MIPS32 | uc.UC_MODE_BIG_ENDIAN)
    cpu.mem_map(0, 0x800000)
    cpu.mem_write(0xA5AC0, code)

    # Interface_UpdateButtonsPart1, human form on Epona, outside minigames.
    # Stop before loading the bow icon, or immediately after clearing B.
    buttons = []
    for bow in (1, 0xFF):
        cpu.mem_write(SAVE, bytes(0x4000))
        cpu.mem_write(PLAY + 0x1CCC, struct.pack(">I", PLAYER | 0x80000000))
        cpu.mem_write(PLAYER + 0xA6C, struct.pack(">I", 1 << 23))
        cpu.mem_write(SAVE + 0x20, b"\x04")
        cpu.mem_write(SAVE + 0x4C, b"\x4d")
        cpu.mem_write(SAVE + 0x71, bytes([bow]))
        cpu.reg_write(reg.UC_MIPS_REG_A0, PLAY | 0x80000000)
        cpu.reg_write(reg.UC_MIPS_REG_SP, 0x80710000)
        run_until(cpu, 0x80111CB4, 0x80112054 if bow == 1 else 0x8011206C)
        buttons.append(cpu.mem_read(SAVE + 0x4C, 1)[0])

    # Inventory_GetBtnBItem: equip nothing on B, with and without a prompt.
    cpu.mem_write(SAVE, bytes(0x4000))
    cpu.mem_write(SAVE + 0x20, b"\x04")
    cpu.mem_write(SAVE + 0x4C, b"\xff")
    items = []
    for active, action in [(0, 24), (1, 24), (1, 25), (1, 26)]:
        cpu.mem_write(PLAY + 0x16C04, struct.pack(">hh", active, action))
        items.append(call(cpu, 0x8012EC80))

    # Interface_DrawClock: stop at end of hour lookup. Only 24 textures exist.
    hours = []
    for tick in (0xFFFE, 0xFFFF, 0):
        cpu.reg_write(reg.UC_MIPS_REG_A1, tick)
        cpu.reg_write(reg.UC_MIPS_REG_T0, 0)
        run_until(cpu, 0x8011A664, 0x8011A6AC)
        hours.append(cpu.reg_read(reg.UC_MIPS_REG_T0))
    return buttons, items, hours


def main():
    sys.path.insert(0, str(MM_SOURCE / "tools"))
    original, base_masks = segments(PRIVATE / "majora-us.z64", FILES["majora-us.z64"])
    for name, md5 in FILES.items():
        parts, masks = (
            (original, base_masks)
            if name == "majora-us.z64"
            else segments(PRIVATE / name, md5)
        )
        if masks != base_masks:
            raise ValueError(f"Mask objects changed for {name}")
        compare(parts, original)
        result = probe(parts[CODE])
        print(Path(name).name, "B with/without bow, action IDs, clock indices", result)
        if result != ([1, 255], [255, 24, 25, 26], [23, 25, 0]):
            raise ValueError(f"Unexpected baseline for {name}")
    print(
        "Mask objects match:",
        len(base_masks),
        "Stone Mask bytes:",
        len(base_masks[0x24E]),
        "largest:",
        max(map(len, base_masks.values())),
    )
    print("Verified five Redux changes and two unchanged actor overlays against US.")


if __name__ == "__main__":
    main()
