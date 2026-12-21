"""Install checked US entry points in the resident Redux area."""

import struct

from player_names import apply_words, jal


def apply_hooks(code, payload, symbols):
    if (
        any(payload[0x78C0:0x7900])
        or payload[0x634C:0x6350] != b"DPAD"
        or payload[0x6365] != 2
    ):
        raise ValueError("Unsupported Redux heap or direction pad")
    words = [
        (0x80167C4C, 0x0C058E96, jal(symbols["pauseTick"])),
        (0x80167C78, 0x0C048438, jal(symbols["interfaceTick"])),
        (0x801018E4, 0x0C1D5EC0, jal(symbols["lowHealth"])),
    ]
    # Pass decodedBufPos from the US decoder stack as the fourth argument.
    struct.pack_into(
        ">II", payload, 0x78F0, jal(symbols["loadDialogue"]) - 0x4000000, 0x97A700DA
    )
    words.extend(
        [
            (0x8015E684, jal(0x80757900), jal(0x807578F0)),
            (0x80150A3C, jal(0x8015B198), jal(symbols["decodeDialogue"])),
            (0x80151A9C, jal(0x8015B198), jal(symbols["decodeDialogue"])),
        ]
    )
    for addr in [
        0x80153ED8,
        0x801541B4,
        0x801544C0,
        0x801544DC,
        0x80154530,
        0x8015454C,
        0x80154564,
    ]:
        words.append((addr, jal(0x8015966C), jal(symbols["drawDialogue"])))
    # Latin 1 advanced just three pixels, overlapping the Persian digit.
    for i, w in enumerate([10, 5, 9, 9, 10, 9, 9, 9, 9, 9]):
        words.append(
            (
                0x801D04B0 + 4 * i,
                struct.unpack(">I", struct.pack(">f", w))[0],
                0x41300000,
            )
        )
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


def dialogue_header(cart):
    from rtl import FLOW, field_plan

    start = 0x801D0470 - 0x800A5AC0
    widths = list(struct.unpack_from(">160f", cart.segment(31), start))
    widths[16:26] = [11] * 10
    widths[100] = 14
    header = (
        "static const u8 advances[160]={"
        + ",".join(str(int(w * 0.75)) for w in widths)
        + "};\n"
    )
    header += "static const u8 flow[256][3]={\n"
    for key, (token, reserve) in FLOW.items():
        units, pixels = field_plan(key)
        header += f"[{token}]={{{reserve},{units},{pixels}}},\n"
    return header + "};\n"
