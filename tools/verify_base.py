"""Verify the cartridge used for a US N64 patch and optionally compare Redux."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

import ipl3checksum

from extract_messages import MM_SOURCE, REDUX_MD5, VERSION, load_rom


def verified_rom(path, checksum, dma_start):
    from buildtools import dmadata

    data = load_rom(path, checksum)
    crc = ipl3checksum.CICKind.CIC_X105.calculateChecksum(data)
    if struct.unpack_from(">II", data, 0x10) != tuple(crc):
        raise ValueError(f"{path.name}: N64 header checksum mismatch.")
    dma = dmadata.read_dmadata(memoryview(data), dma_start)
    return data, dma


def redux_settings(data):
    # See Maroc-rh/Majora-s-Mask-REDUX, c/dpad.h and c/misc.h.
    # These layouts apply only to the verified Redux input.
    dpad = data.index(b"DPAD")
    misc = data.index(b"MISC")
    if (data.count(b"DPAD"), data.count(b"MISC")) != (1, 1):
        raise ValueError("Ambiguous Redux configuration.")
    if data[dpad + 4:dpad + 8] != bytes(4) or data[misc + 4:misc + 8] != bytes.fromhex("00000001"):
        raise ValueError("Unknown Redux configuration version.")
    flags, = struct.unpack_from(">I", data, misc + 0x18)
    return {
        "dpad_up_right_down_left": list(data[dpad + 8:dpad + 12]),
        "dpad_state": data[dpad + 0x18],
        "dpad_display": data[dpad + 0x19],
        "faster_pushing": bool(flags & 0x10000000),
        "underwater_ocarina": bool(flags & 0x08000000),
        "arrow_cycle": bool(flags & 0x00200000),
        "arrow_magic_display": bool(flags & 0x00100000),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--mm-source", type=Path, default=MM_SOURCE)
    parser.add_argument("--redux", type=Path, help="Optional second input with the known Redux MD5")
    parser.add_argument("--write-z64", type=Path, help="New file for the normalized compressed US ROM")
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(args.mm_source.resolve() / "tools"))
    try:
        from decompress_baserom import decompress_rom, pad_rom
        from version import version_config

        config = version_config.load_version_config(VERSION)
        metadata = args.mm_source / "baseroms" / VERSION
        compressed_md5 = (metadata / "checksum-compressed.md5").read_text().split()[0]
        original, entries = verified_rom(args.rom, compressed_md5, config.dmadata_start)
        if len(entries) != len(config.dmadata_segments):
            raise ValueError("Unexpected US DMA table length.")
        expanded = decompress_rom(original, config.dmadata_start, entries, False)
        expanded_md5 = hashlib.md5(pad_rom(expanded, entries), usedforsecurity=False).hexdigest()
        if expanded_md5 != (metadata / "checksum.md5").read_text().split()[0]:
            raise ValueError("Expanded US ROM does not match ZeldaRET.")
        print(f"US base verified: {compressed_md5}, expanded: {expanded_md5}, DMA records: {len(entries)}")
        if args.redux:
            redux, redux_entries = verified_rom(args.redux, REDUX_MD5, config.dmadata_start)
            print(f"Redux verified: {REDUX_MD5}, DMA records: {len(redux_entries)}")
            print(json.dumps(redux_settings(redux), indent=2))
        if args.write_z64:
            with args.write_z64.open("xb") as file:
                file.write(original)
    except (OSError, ImportError, ValueError) as error:
        parser.exit(1, f"Verification failed: {error}\n")


if __name__ == "__main__":
    main()
