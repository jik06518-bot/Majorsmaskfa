"""Build disposable 09 QA inputs in private/. Neither file is a patch source."""

import argparse
import struct
from pathlib import Path

from check_cycle import CODE, load_cart, swap32
from extract_messages import PROJECT, VERSION
from mask_fixture import SLOT_OFFSETS, write_record

PRIVATE = PROJECT / "private"


def song_save():
    out = bytearray((PRIVATE / "07/book.srm").read_bytes())
    # Modify both regular and both owl copies of the Ikana test slot only.
    for delta in (0, 0x2000, 0x8000, 0xC000):
        pos = SLOT_OFFSETS[0] + delta
        size = 0x3CA0 if delta >= 0x8000 else 0x100C
        rec = bytearray(swap32(out[pos : pos + size]))
        if rec[0x4D] != 0x45:
            raise ValueError("Expected the Stone Mask fixture")
        rec[0x70] = rec[0x4D] = rec[0x5D] = 0  # ocarina, C-left and its slot
        rec[0xBE] |= 16  # Song of Time
        write_record(out, pos, rec)
    return out


def field_demo(rom):
    cart = load_cart(rom)
    from text import msgdis
    from version import version_config

    cfg = version_config.load_version_config(VERSION)
    code = cart.segment(31)
    bank = cart.segment(-2)
    data = bytearray(cart.image)
    entries = {}
    for j in range(4587):
        k, b, q = struct.unpack_from(
            ">H2xI4xI", code, cfg.variables["sMessageTableNES"] - CODE + j * 8
        )
        entries[k] = (b & 0xFFFFFF, q & 0xFFFFFF)
    codes = msgdis.MessageDecoderNES().control_codes

    def lines(mid):
        lo, hi = entries[mid]
        i = lo + 11
        parts = [bytearray()]
        while i < hi:
            val = bank[i]
            if 128 <= val <= 131:
                size = 4
            else:
                name, fmt = codes[val][:2]
                if name in ("FADE", "EVENT", "END"):
                    break
                if name == "NEWLINE":
                    parts.append(bytearray())
                    i += 1
                    continue
                size = 1 + sum(2 if c == "h" else 1 for c in fmt)
            parts[-1].extend(bank[i : i + size])
            i += size
        return parts

    text = b"\x11".join((lines(0x1B93)[0], lines(0x45A)[1], lines(0x1FCB)[0]))
    for mid in (0x1F53, 0x1F54):
        lo, hi = entries[mid]
        original = bank[lo:hi]
        demo = original[:11] + text + original[original.rfind(b"\xbf") - 3 :]
        if len(demo) > hi - lo:
            raise ValueError("Demo does not fit narration")
        off = cart.dma[-2].rom_start + lo
        data[off : off + hi - lo] = demo.ljust(hi - lo, b"\0")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "--rom", type=Path, default=PRIVATE / "preview-09/MM-FA-Redux-arad.z64"
    )
    args = parser.parse_args()
    if not args.out.resolve().is_relative_to(PRIVATE.resolve()):
        parser.error("Use a fresh directory in private/")
    args.out.mkdir()
    (args.out / "song.srm").write_bytes(song_save())
    (args.out / "fields.z64").write_bytes(field_demo(args.rom))
