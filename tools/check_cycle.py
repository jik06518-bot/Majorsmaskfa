"""Run the actual N64 cycle and checksum routines against a disposable test slot."""

import argparse
import struct
import sys
from pathlib import Path

import unicorn as uc
from build_fa import CODE, Cartridge
from check_slot import SLOT_OFFSETS, check_slot
from extract_messages import MM_SOURCE, PROJECT, REDUX_MD5, VERSION, load_rom
from unicorn import mips_const as reg

SAVE = 0x1EF670
RETURN = 0x8074FFF0


def load_cart(path):
    sys.path.insert(0, str(MM_SOURCE / "tools"))
    from buildtools import dmadata
    from version import version_config

    cfg = version_config.load_version_config(VERSION)
    cart = Cartridge(load_rom(PROJECT / "private/redux.z64", REDUX_MD5), cfg)
    cart.image = path.read_bytes()
    cart.dma = dmadata.read_dmadata(memoryview(cart.image), cfg.dmadata_start)
    return cart


def machine(cart):
    cpu = uc.Uc(uc.UC_ARCH_MIPS, uc.UC_MODE_MIPS32 | uc.UC_MODE_BIG_ENDIAN)
    cpu.mem_map(0, 0x800000)
    cpu.mem_write(CODE & 0x7FFFFF, bytes(cart.segment(31)))
    cpu.mem_write(0x750000, bytes(cart.segment(1544)[:0x8000]))
    return cpu


def call(cpu, addr, a0=0x80300000, a1=0):
    cpu.reg_write(reg.UC_MIPS_REG_A0, a0)
    cpu.reg_write(reg.UC_MIPS_REG_A1, a1)
    cpu.reg_write(reg.UC_MIPS_REG_SP, 0x80710000)
    cpu.reg_write(reg.UC_MIPS_REG_RA, RETURN)
    cpu.emu_start(addr, RETURN, count=3000000)
    if cpu.reg_read(reg.UC_MIPS_REG_PC) != RETURN:
        raise ValueError(f"Routine at {addr:#x} did not return")
    return cpu.reg_read(reg.UC_MIPS_REG_V0)


def swap32(data):
    return b"".join(data[i : i + 4][::-1] for i in range(0, len(data), 4))


def cycle(cart, blob, name):
    check_slot(blob, name)
    pos = SLOT_OFFSETS[0]
    record = swap32(blob[pos : pos + 0x100C])
    cpu = machine(cart)
    cpu.mem_write(SAVE, record)
    if any(record[0x18:0x20]):
        raise ValueError("Only a new day-zero test file is supported")
    for day in (1, 2, 3):
        call(cpu, 0x80144574)
        if struct.unpack(">II", cpu.mem_read(SAVE + 0x18, 8)) != (day, day):
            raise ValueError("Day did not advance")
    # Use only synthetic money and a blank PlayState. Keep user data read-only.
    cpu.mem_write(SAVE + 0x3A, b"\x00\x25")
    cpu.mem_write(SAVE + 12, b"\xf0\x00")
    call(cpu, 0x80143B0C)
    end = cpu.mem_read(SAVE, len(record))
    if (
        any(end[0x14:0x20])
        or any(end[0x3A:0x3C])
        or end[12:14] != b"\x3f\xff"
        or end[0x2A:0x2C] != b"\x00\x01"
        or end[0x2C:0x34] != record[0x2C:0x34]
    ):
        raise ValueError("Unexpected cycle reset fields")
    cpu.mem_write(SAVE + 0x100A, bytes(2))
    checksum = call(cpu, 0x801445E4, SAVE | 0x80000000, len(record))
    cpu.mem_write(SAVE + 0x100A, struct.pack(">H", checksum))
    result = bytearray(blob)
    for pos in SLOT_OFFSETS:
        result[pos : pos + len(record)] = swap32(cpu.mem_read(SAVE, len(record)))
    check_slot(result, name)
    call(cpu, 0x80144574)
    if struct.unpack(">II", cpu.mem_read(SAVE + 0x18, 8)) != (1, 1):
        raise ValueError("Could not begin the next cycle")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("fresh", type=Path)
    parser.add_argument("name")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = cycle(load_cart(args.rom), args.fresh.read_bytes(), args.name)
    if args.out:
        with args.out.open("xb") as f:
            f.write(result)
    print("Days 1/2/3, end of cycle, rupees, name, checksum, next day verified")
