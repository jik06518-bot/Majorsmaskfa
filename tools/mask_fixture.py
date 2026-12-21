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


# Inventory order in z64item.h (slot 0x18 through 0x2F), not item order.
MASK_ITEMS = (
    0x3E,
    0x38,
    0x47,
    0x45,
    0x40,
    0x32,
    0x3A,
    0x46,
    0x39,
    0x42,
    0x48,
    0x33,
    0x3C,
    0x3D,
    0x37,
    0x3F,
    0x36,
    0x34,
    0x43,
    0x41,
    0x3B,
    0x44,
    0x49,
    0x35,
)
STONE = (0x45, 0x39, 0x47)


def fixture(data, items=STONE, *, notebook=False):
    if len(items) != 3 or len(set(items)) != 3 or not set(items) <= set(MASK_ITEMS):
        raise ValueError("Expected three distinct mask items in 0x32..0x49")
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
    if notebook:
        # Save.saveInfo.inventory.questItems, QUEST_BOMBERS_NOTEBOOK (18).
        flags = struct.unpack_from(">I", record, 0xBC)[0]
        struct.pack_into(">I", record, 0xBC, flags | (1 << 18))
    # C-left, C-down, C-right. Keep the inventory slot and button in sync.
    for i, item in enumerate(items, 1):
        slot = MASK_ITEMS.index(item) + 0x18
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
    p.add_argument("--items", type=lambda value: int(value, 0), nargs=3, default=STONE)
    p.add_argument(
        "--flash", action="store_true", help="Export only Mupen64Plus FlashRAM"
    )
    p.add_argument("--notebook", action="store_true")
    args = p.parse_args()
    result = fixture(
        (PROJECT / "private/cycle5.srm").read_bytes(),
        args.items,
        notebook=args.notebook,
    )
    if args.flash:
        result = result[SLOT_OFFSETS[0] :]
    with args.out.open("xb") as file:
        file.write(result)
