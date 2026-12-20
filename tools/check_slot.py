"""Verify the first slot and backup of the df52ac4 QA core, read-only."""

import argparse
from pathlib import Path

from player_names import LETTERS

# This core stores each 32-bit FlashRAM word little-endian. Check both
# copies of the first file created in a fresh test, before any owl saves.
SLOT_OFFSETS = (0x28800, 0x2A800)
VANILLA = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz -."


def logical_name(name):
    if not 1 <= len(name) <= 8:
        raise ValueError("Expected 1..8 symbols")
    result = bytearray()
    for c in name.ljust(8):
        if c in LETTERS:
            result.append(96 + LETTERS.index(c))
        elif "۰" <= c <= "۹":
            result.append(ord(c) - ord("۰"))
        else:
            result.append(VANILLA.index(c))
    return bytes(result)


def check_slot(data, name):
    if len(data) != 296960:
        raise ValueError("Expected a complete ParaLLEl N64 df52ac4 memory export")
    expected = logical_name(name)
    previous = None
    for position in SLOT_OFFSETS:
        # Save is 0x100C bytes. Sram_CalcChecksum sums all bytes with the
        # last halfword zeroed, modulo 65536.
        raw = data[position : position + 0x100C]
        record = b"".join(raw[i : i + 4][::-1] for i in range(0, len(raw), 4))
        if sum(record[:-2]) % 65536 != int.from_bytes(record[-2:], "big"):
            raise ValueError(f"Bad save checksum at {position:#x}")
        if previous is not None and record != previous:
            raise ValueError("Fresh slot and backup differ")
        previous = record
        if record[0x2C:0x34] != expected:
            raise ValueError(f"Unexpected name in save copy at {position:#x}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("save", type=Path)
    parser.add_argument("expected")
    args = parser.parse_args()
    check_slot(args.save.read_bytes(), args.expected)
    print("Both save checksums, copies and name verified")
