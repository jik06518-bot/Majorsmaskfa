"""Build a Persian preview using the verified, private US Redux image."""

import argparse
import hashlib
import struct
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import crunch64
import ipl3checksum
from dynamic_fa import install_fields, warp_art
from extract_messages import (
    MM_SOURCE,
    PROJECT,
    REDUX_MD5,
    VERSION,
    decode_tables,
    extract_segments,
    load_rom,
    write_translation_source,
)
from native_ui import patch_names, patch_ui
from player_names import install_digits, install_names
from plus import OPTIONS, install_plus
from rtl import FONTS, REF, Compiler
from translation_batches import check, read_json

CODE = 0x800A5AC0
BANK = 0x03841000
STAFF = 0x0383B000
ATLAS = 0x04000000


def align(n):
    return (n + 15) & ~15


def rewrite_messages(code, original, table, translations, compiler):
    rows = []
    for offset in range(table, len(code), 8):
        mid, ptr = struct.unpack_from(">H2xI", code, offset)
        if mid == 0xFFFF:
            break
        if ptr >> 24 != 8:
            raise ValueError("Unexpected message segment")
        rows.append((offset, f"0x{mid:04X}", ptr & 0xFFFFFF))
    if len(rows) != 4589 or rows[-1][1] != "0xFFFD":
        raise ValueError("Unexpected table length")
    end = [r[2] for r in rows[1:]] + [len(original)]
    bank = bytearray()
    for (offset, key, start), stop in zip(rows, end, strict=True):
        data = original[start:stop]
        if key in translations:
            try:
                data = compiler.compile(
                    data, translations[key], narration=0x1F52 <= int(key, 16) <= 0x1F56
                )
            except (ValueError, StopIteration) as error:
                raise ValueError(f"{key}: {error}") from error
        struct.pack_into(">I", code, offset + 4, 0x08000000 + len(bank))
        bank.extend(data)
    return bytes(bank).ljust(align(max(len(bank), len(original))), b"\0")


def rewrite_credits(code, original, table, translations, compiler, decoder):
    rows = []
    for pos in range(table, table + 46 * 8, 8):
        mid, ptr = struct.unpack_from(">H2xI", code, pos)
        if mid == 0xFFFF:
            break
        if ptr >> 24 != 7:
            raise ValueError("Unexpected credit segment")
        rows.append((pos, f"0x{mid:04X}", ptr & 0xFFFFFF))
    if len(rows) != 45 or mid != 0xFFFF:
        raise ValueError("Unexpected credit table")
    out = bytearray()
    for (pos, key, start), stop in zip(
        rows, [r[2] for r in rows[1:]] + [len(original)], strict=True
    ):
        data = original[start:stop]
        if key in translations:
            try:
                data = compiler.credits(data, translations[key], decoder)
            except ValueError as error:
                raise ValueError(f"{key}: {error}") from error
        struct.pack_into(">I", code, pos + 4, 0x07000000 + len(out))
        out.extend(data)
    # The final entry has no text, but its transfer length still uses the next pointer.
    struct.pack_into(">I", code, pos + 12, 0x07000000 + len(out))
    return bytes(out).ljust(align(len(out)), b"\0")


def hooks(code, payload, scratch, armips, contrast, spaced_alarm, credits):
    (scratch / "names.asm").write_bytes((PROJECT / "patch/names.asm").read_bytes())
    subprocess.run([armips, PROJECT / "patch/rtl.asm"], cwd=scratch, check=True)
    data = (scratch / "hooks.bin").read_bytes()
    if (
        not 0x600 < len(data) <= 0x640
        or any(data[0x500:0x600])
        or any(payload[0x7900:0x8000])
    ):
        raise ValueError("Unexpected Redux hook space")
    payload[0x7900 : 0x7900 + len(data)] = data
    edits = [
        # Relocate the message bank. Preserve the low half (0x1000) at both
        # language branches of Message_OpenText and Message_ContinueTextbox.
        (0x801511DC, 0x3C0D00AD, 0x3C0D0384),
        (0x80151248, 0x3C1800AD, 0x3C180384),
        (0x80151674, 0x3C0D00AD, 0x3C0D0384),
        (0x801516C4, 0x3C1800AD, 0x3C180384),
        (0x801748C4, 0x34C67870, 0x34C68000),
        (0x8015E684, 0x0C03D3D5, 0x0C1D5E40),  # jal 80757900
        (0x8015AE4C, 0x0C052657, 0x0C1D5E80),  # jal 80757A00
        (0x8015AE7C, 0x0C052657, 0x0C1D5E80),
    ]
    if credits:
        edits.extend(
            [
                (0x80151154, 0x3C1900B4, 0x3C190384),  # STAFF + signed low half
                (0x80160A28, 0x0C03D3D5, 0x0C1D5E40),
                (0x8015F7B0, 0x0C052657, 0x0C1D5F00),
            ]
        )
    if contrast:
        edits.extend(
            [
                (0x80150C9C, 0x241900AA, 0x241900DA),  # ordinary boxes, 170 -> 218
                (0x80150C88, 0x240F00B4, 0x240F00DC),  # ocarina, 180 -> 220
            ]
        )
    if spaced_alarm:
        edits.append((0x801018E4, 0x0C067C32, 0x0C1D5EC0))
    for vram, before, after in edits:
        if struct.unpack_from(">I", code, vram - CODE)[0] != before:
            raise ValueError(f"Unexpected instruction at {vram:08X}")
        struct.pack_into(">I", code, vram - CODE, after)


class Cartridge:
    def __init__(self, base, cfg):
        from buildtools import dmadata

        self.image = bytearray(base)
        self.dma = dmadata.read_dmadata(memoryview(base), cfg.dmadata_start)
        self.names = list(cfg.dmadata_segments)
        self.start = cfg.dmadata_start
        last = self.dma[-1]
        free = last.rom_start + last.vrom_end - last.vrom_start
        if len(self.dma) != 1545 or free != 0x1ED1D30 or any(base[free:]):
            raise ValueError("Unexpected free space")
        self.spaces = [(len(base) - free, free)]

    def segment(self, index):
        e = self.dma[index]
        if e.is_compressed():
            return bytearray(
                crunch64.yaz0.decompress(bytes(self.image[e.rom_start : e.rom_end]))
            )
        return self.image[e.rom_start : e.rom_start + e.vrom_end - e.vrom_start]

    def allocate(self, size):
        for space, pos in sorted(self.spaces):
            if space >= size:
                self.spaces.remove((space, pos))
                self.spaces.append((space - size, pos + size))
                return pos
        if len(self.image) == 32 << 20 and size <= 32 << 20:
            self.spaces.append((32 << 20, len(self.image)))
            self.image.extend(bytes(32 << 20))
            return self.allocate(size)
        raise ValueError(f"No contiguous space for {size} bytes")

    def replace(self, index, contents):
        e = self.dma[index]
        end = e.vrom_start + len(contents)
        if end != e.vrom_end:
            raise ValueError(
                f"Segment {index} exceeds VROM allocation by {end - e.vrom_end}"
            )
        if e.is_compressed():
            data = bytes(crunch64.yaz0.compress(bytes(contents)))
            size = e.rom_end - e.rom_start
        else:
            data = bytes(contents)
            size = e.vrom_end - e.vrom_start
        data = data.ljust(align(len(data)), b"\0")
        pos = e.rom_start
        if len(data) > size:
            pos = self.allocate(len(data))
            self.spaces.append((size, e.rom_start))
        self.image[pos : pos + len(data)] = data
        struct.pack_into(
            ">IIII",
            self.image,
            self.start + 16 * index,
            e.vrom_start,
            end,
            pos,
            pos + len(data) if e.is_compressed() else 0,
        )

    def finish(self, bank, atlas, staff=None):
        slot = self.start + 16 * len(self.dma)
        if any(self.image[slot : slot + 48]) or not atlas or BANK + len(bank) > ATLAS:
            raise ValueError("No free DMA slot or empty atlas")
        if staff:
            if STAFF + len(staff) > BANK or any(self.image[slot + 48 : slot + 64]):
                raise ValueError("Credit bank exceeds its reserved range")
            pos = self.allocate(len(staff))
            self.image[pos : pos + len(staff)] = staff
            struct.pack_into(
                ">IIII", self.image, slot, STAFF, STAFF + len(staff), pos, 0
            )
            slot += 16
        pos = self.allocate(len(bank))
        self.image[pos : pos + len(bank)] = bank
        struct.pack_into(">IIII", self.image, slot, BANK, BANK + len(bank), pos, 0)
        slot += 16
        pos = self.allocate(len(atlas))
        self.image[pos : pos + len(atlas)] = atlas
        struct.pack_into(">IIII", self.image, slot, ATLAS, ATLAS + len(atlas), pos, 0)
        crc = ipl3checksum.CICKind.CIC_X105.calculateChecksum(bytes(self.image))
        struct.pack_into(">II", self.image, 16, *crc)
        return self.image


def build(args, scratch):
    sys.path.insert(0, str(MM_SOURCE / "tools"))
    from text import msgdis
    from version import version_config

    config = version_config.load_version_config(VERSION)
    base = load_rom(args.redux, REDUX_MD5)
    cart = Cartridge(base, config)
    extract_segments(
        base,
        config,
        ("code", "message_data_static", "staff_message_data_static"),
        scratch,
        redux=True,
    )
    catalogs = decode_tables(scratch, config, redux=True)
    write_translation_source(catalogs, scratch, "n64-us-redux-drive")
    check(read_json(scratch / "translation-source.json"), args.inputs, False)
    translations, credits = {}, {}
    for path in args.inputs:
        batch = read_json(path)
        credits.update(batch.get("credits", []))
        translations.update(batch.get("messages", []))
    code = bytearray((scratch / "code").read_bytes())
    payload = cart.segment(-1)
    hooks(
        code,
        payload,
        scratch,
        args.armips.resolve(),
        args.contrast,
        args.spaced_alarm,
        bool(credits),
    )
    compiler = Compiler(args.font, msgdis.MessageDecoderNES())
    compiler.localize_fields = args.dynamic_fa
    if args.hub:
        from hub import fit_lines

        fit_lines(translations)
        compiler.wide_lines = True
        if args.cheats:
            fit_lines(translations, "10")
            compiler.readable = True
    bank = rewrite_messages(
        code,
        (scratch / "message_data_static").read_bytes(),
        config.variables["sMessageTableNES"] - CODE,
        translations,
        compiler,
    )
    staff = None
    if credits:
        staff = rewrite_credits(
            code,
            (scratch / "staff_message_data_static").read_bytes(),
            config.variables["sMessageTableCredits"] - CODE,
            credits,
            compiler,
            msgdis.MessageDecoderCredits(),
        )
    if args.plus:
        install_plus(cart, code, payload, scratch, args.armips.resolve(), args.plus)
    symbols = None
    if args.hub:
        from hub import install_hub

        symbols = install_hub(cart, code, payload, scratch, args.font, args.cheats)
    install_names(cart, code, payload, args.font, symbols)
    extra = read_json(args.menus) if args.menus else None
    install_digits(cart, args.font, extra)
    atlas = b"".join(compiler.tiles)
    if args.dynamic_fa:
        install_fields(code, CODE, ATLAS + len(atlas), scratch, args.armips.resolve())
        atlas += warp_art(args.font)
    cart.replace(31, code)
    cart.replace(len(cart.dma) - 1, payload)
    print(
        f"{len(translations)} messages, {len(compiler.tiles)} tiles, {len(bank)} bytes"
    )
    if args.ui:
        patch_ui(cart, read_json(args.ui), args.font, extra, compact_return=args.cheats)
    if args.names:
        patch_names(cart, read_json(args.names), args.font)
    image = cart.finish(bank, atlas, staff)
    limit = 48 << 20
    if args.compact and len(image) > limit:
        if any(image[limit:]):
            raise ValueError("Cannot trim nonempty ROM tail")
        return image[:limit]
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("redux", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--plus", nargs="+", choices=OPTIONS, default=[])
    parser.add_argument("--cheats", action="store_true")
    parser.add_argument("--hub", action="store_true")
    parser.add_argument("--compact", action="store_true")
    parser.add_argument("--dynamic-fa", action="store_true")
    parser.add_argument("--contrast", action="store_true")
    parser.add_argument("--spaced-alarm", action="store_true")
    parser.add_argument("--menus", type=Path)
    parser.add_argument("--ui", type=Path)
    parser.add_argument("--names", type=Path)
    parser.add_argument("--font", choices=FONTS, default="vazirmatn")
    parser.add_argument("--armips", type=Path, default=REF / "armips-build/armips")
    args = parser.parse_args()
    if args.cheats and (
        not args.hub
        or not args.spaced_alarm
        or not args.dynamic_fa
        or args.font != "arad"
    ):
        parser.error("--cheats requires --hub --spaced-alarm --dynamic-fa --font arad")
    if args.menus and not args.ui:
        parser.error("--menus requires --ui")
    with TemporaryDirectory(dir=PROJECT / "private") as temp:
        image = build(args, Path(temp))
    with args.output.open("xb") as file:
        file.write(image)
    print(args.output.name, hashlib.sha256(image).hexdigest())


if __name__ == "__main__":
    main()
