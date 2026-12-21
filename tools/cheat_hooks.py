"""Install checked US entry points in the resident Redux area."""

import struct

from player_names import apply_words, jal


def apply_hooks(code, payload, symbols):
    if (
        any(payload[0x78C0:0x78F0])
        or payload[0x634C:0x6350] != b"DPAD"
        or payload[0x6365] != 2
    ):
        raise ValueError("Unsupported Redux heap or direction pad")
    words = [
        (0x80167C4C, 0x0C058E96, jal(symbols["pauseTick"])),
        (0x80167C78, 0x0C048438, jal(symbols["interfaceTick"])),
        (0x801018E4, 0x0C1D5EC0, jal(symbols["lowHealth"])),
    ]
    # Relocate the two position-independent prologue words to a small stub.
    # The C wrappers forward unmodified arguments unless a cheat applies.
    for slot, addr, name, first, second in [
        (0x78C0, 0x80115908, "healthChange", 0x27BDFFE8, 0xAFA5001C),
        (0x78D0, 0x80115A14, "ammoChange", 0xAFA40000, 0xAFA50004),
        (0x78E0, 0x801159EC, "rupeeChange", 0xAFA40000, 0x00042400),
    ]:
        struct.pack_into(
            ">4I", payload, slot, first, second, jal(addr + 8) - 0x4000000, 0
        )
        words.extend(
            [(addr, first, jal(symbols[name]) - 0x4000000), (addr + 4, second, 0)]
        )
    apply_words(code, 0x800A5AC0, words)
