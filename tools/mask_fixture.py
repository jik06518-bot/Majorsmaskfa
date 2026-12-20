"""Build disposable Ikana mask QA data from the private cycle test, never a user's save."""

import argparse
import struct
from pathlib import Path

from check_cycle import swap32
from check_slot import SLOT_OFFSETS, check_slot
from extract_messages import PROJECT


def write_record(out, pos, record):
    record[0x100A:0x100C] = bytes(2)
    struct.pack_into(">H", record, 0x100A, sum(record) % 65536)
    out[pos : pos + len(record)] = swap32(record)


def fixture(data):
    check_slot(data, "لینک۴۵")
    out = bytearray(data)
    flash = SLOT_OFFSETS[0]
    record = bytearray(swap32(data[flash : flash + 0x100C]))
    if any(record[0x18:0x20]) or record[0x23]:
        raise ValueError("Expected the cycle test before day one")
    record[5] = 1
    record[8:12] = bytes(4)
    record[0x20] = 4
    record[0x22] = 1
    record[0x2C:0x34] = bytes([21, 44, 49, 46, 62, 62, 62, 62])
    record[0x70] = 0
    # C-left Stone, C-down Bunny, C-right Blast. No cheat engine.
    for i, (slot, item) in enumerate([(0x1B, 0x45), (0x20, 0x39), (0x1A, 0x47)], 1):
        record[0x70 + slot] = item
        record[0x4C + i] = item
        record[0x5C + i] = slot
    for pos in SLOT_OFFSETS:
        write_record(out, pos, record)
    # First day 09:00 at Ikana's owl. Includes the saved cycle context.
    record.extend(bytes(0x3CA0 - len(record)))
    record[5] = 0
    struct.pack_into(">HH", record, 0xC, 0x6000, 8)
    struct.pack_into(">II", record, 0x18, 1, 1)
    record[0x23] = 1
    for offset in (0x8000, 0xC000):
        write_record(out, flash + offset, record)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    result = fixture((PROJECT / "private/cycle5.srm").read_bytes())
    with args.out.open("xb") as file:
        file.write(result)
