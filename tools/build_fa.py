"""Build a Persian preview using the verified, private US Redux image."""

import argparse
import hashlib
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

import crunch64
import ipl3checksum

from extract_messages import (PROJECT, MM_SOURCE, VERSION, REDUX_MD5, decode_tables,
                              extract_segments, load_rom, write_translation_source)
from native_ui import patch_ui, patch_names
from rtl import Compiler, FONTS, REF
from translation_batches import check, read_json

CODE = 0x800A5AC0
ATLAS = 0x03900000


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
                data = compiler.compile(data, translations[key])
            except (ValueError, StopIteration) as error:
                raise ValueError(f"{key}: {error}") from error
        struct.pack_into(">I", code, offset + 4, 0x08000000 + len(bank))
        bank.extend(data)
    return bytes(bank).ljust(align(max(len(bank), len(original))), b"\0")


def hooks(code, payload, scratch, armips):
    subprocess.run([armips, PROJECT / "patch/rtl.asm"], cwd=scratch, check=True)
    data = (scratch / "hooks.bin").read_bytes()
    if not 256 < len(data) <= 0x500 or any(payload[0x7900:0x8000]):
        raise ValueError("Unexpected Redux hook space")
    payload[0x7900:0x7900 + len(data)] = data
    for vram, before, after in (
        (0x801748C4, 0x34C67870, 0x34C68000),
        (0x8015E684, 0x0C03D3D5, 0x0C1D5E40),  # jal 80757900
        (0x8015AE4C, 0x0C052657, 0x0C1D5E80),  # jal 80757A00
        (0x8015AE7C, 0x0C052657, 0x0C1D5E80),
    ):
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
        self.counts = {}

    def segment(self, index):
        e = self.dma[index]
        if e.is_compressed():
            return bytearray(crunch64.yaz0.decompress(bytes(self.image[e.rom_start:e.rom_end])))
        return self.image[e.rom_start:e.rom_start + e.vrom_end - e.vrom_start]

    def allocate(self, size):
        for space, pos in sorted(self.spaces):
            if space >= size:
                self.spaces.remove((space, pos))
                self.spaces.append((space - size, pos + size))
                return pos
        raise ValueError(f"No contiguous space for {size} bytes")

    def replace(self, index, contents):
        e = self.dma[index]
        end = e.vrom_start + len(contents)
        if end != e.vrom_end and not (index == 29 and e.vrom_end <= end <= self.dma[30].vrom_start):
            raise ValueError(f"Segment {index} exceeds VROM allocation by {end - e.vrom_end}")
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
        self.image[pos:pos + len(data)] = data
        struct.pack_into(">IIII", self.image, self.start + 16 * index, e.vrom_start, end, pos,
                         pos + len(data) if e.is_compressed() else 0)

    def finish(self, atlas):
        slot = self.start + 16 * len(self.dma)
        if any(self.image[slot:slot + 32]) or not atlas:
            raise ValueError("No free DMA slot or empty atlas")
        pos = self.allocate(len(atlas))
        self.image[pos:pos + len(atlas)] = atlas
        struct.pack_into(">IIII", self.image, slot, ATLAS, ATLAS + len(atlas), pos, 0)
        crc = ipl3checksum.CICKind.CIC_X105.calculateChecksum(bytes(self.image))
        struct.pack_into(">II", self.image, 16, *crc)
        return self.image


def build(args, scratch):
    sys.path.insert(0, str(MM_SOURCE / "tools"))
    from version import version_config
    from text import msgdis

    config = version_config.load_version_config(VERSION)
    base = load_rom(args.redux, REDUX_MD5)
    cart = Cartridge(base, config)
    extract_segments(base, config, ("code", "message_data_static", "staff_message_data_static"),
                     scratch, redux=True)
    catalogs = decode_tables(scratch, config, redux=True)
    write_translation_source(catalogs, scratch, "n64-us-redux-drive")
    check(read_json(scratch / "translation-source.json"), args.inputs, False)
    translations = {}
    for path in args.inputs:
        batch = read_json(path)
        if "credits" in batch:
            raise ValueError("Credits use a different rendering path")
        translations.update(batch["messages"])
    code = bytearray((scratch / "code").read_bytes())
    payload = cart.segment(-1)
    hooks(code, payload, scratch, args.armips.resolve())
    compiler = Compiler(args.font, msgdis.MessageDecoderNES())
    bank = rewrite_messages(code, (scratch / "message_data_static").read_bytes(),
                            config.variables["sMessageTableNES"] - CODE, translations, compiler)
    cart.replace(31, code)
    cart.replace(29, bank)
    cart.replace(len(cart.dma) - 1, payload)
    print(f"{len(translations)} messages, {len(compiler.tiles)} tiles, {len(bank)} bytes")
    if args.ui:
        patch_ui(cart, read_json(args.ui), args.font)
    if args.names:
        patch_names(cart, read_json(args.names), args.font)
    return cart.finish(b"".join(compiler.tiles))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("redux", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--ui", type=Path)
    parser.add_argument("--names", type=Path)
    parser.add_argument("--font", choices=FONTS, default="vazirmatn")
    parser.add_argument("--armips", type=Path, default=REF / "armips-build/armips")
    args = parser.parse_args()
    with TemporaryDirectory(dir=PROJECT / "private") as temp:
        image = build(args, Path(temp))
    with args.output.open("xb") as file:
        file.write(image)
    print(args.output.name, hashlib.sha256(image).hexdigest())


if __name__ == "__main__":
    main()
