"""Export the English message tables from a local Majora's Mask US N64 dump."""

import argparse
from array import array
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

PROJECT = Path(__file__).resolve().parents[1]
MM_SOURCE = PROJECT.parent / "majora-references" / "mm"
VERSION = "n64-us"
ROM_SIZE = 32 * 1024 * 1024


def load_rom(path, checksum):
    if path.stat().st_size != ROM_SIZE:
        raise ValueError("Expected a 32 MiB retail US N64 cartridge dump.")
    data = path.read_bytes()
    magic = data[:4]
    if magic in (b"\x37\x80\x40\x12", b"\x40\x12\x37\x80"):
        words = array("H" if magic[0] == 0x37 else "I", data)
        words.byteswap()
        data = words.tobytes()
    elif magic != b"\x80\x37\x12\x40":
        raise ValueError("Unrecognized N64 ROM header.")

    actual = hashlib.md5(data, usedforsecurity=False).hexdigest()
    if actual != checksum:
        raise ValueError(f"Expected Majora's Mask n64-us MD5 {checksum}; got {actual}.")
    return data


def extract_segments(rom, config, segment_names, destination):
    import crunch64
    from buildtools import dmadata

    entries = dmadata.read_dmadata(memoryview(rom), config.dmadata_start)
    segments = dict(zip(config.dmadata_segments, entries, strict=True))
    for name in segment_names:
        entry = segments[name]
        size = entry.vrom_end - entry.vrom_start
        start = entry.rom_start
        if entry.is_compressed():
            contents = crunch64.yaz0.decompress(bytes(rom[start:entry.rom_end]))
        else:
            contents = rom[start:start + size]
        if len(contents) != size:
            raise ValueError(f"{name}: expected {size} bytes, got {len(contents)}.")
        (destination / name).write_bytes(contents)


def decode_tables(segments, config):
    from text import msgdis

    class TokenOutput:
        def decode(self, message):
            return super().decode(message) if message else []

        def emit_tokens(self, tokens):
            output = []
            text_index = 0
            for name, value in tokens:
                if name == "TEXT":
                    output.append({
                        "type": "text",
                        "index": text_index,
                        "text": value.replace(r'\"', '"'),
                    })
                    text_index += 1
                else:
                    output.append({"type": "control", "name": name, "value": value})
            return output

    class DialogueDecoder(TokenOutput, msgdis.MessageDecoderNES):
        pass

    class CreditsDecoder(TokenOutput, msgdis.MessageDecoderCredits):
        pass

    code = (segments / "code").read_bytes()
    code_vram = config.dmadata_segments["code"].vram
    version_info = msgdis.GameVersionInfo(code_vram, config.variables)
    tables = (
        ("messages", msgdis.MessageTableDesc(
            "sMessageTableNES", "message_data_static", DialogueDecoder(), None
        ), {0xFFFC, 0xFFFD}),
        ("credits", msgdis.MessageTableDesc(
            "sMessageTableCredits", "staff_message_data_static", CreditsDecoder(), None
        ), set()),
    )
    catalogs = {}
    for table_name, descriptor, internal_ids in tables:
        messages = msgdis.collect_messages([descriptor], segments, version_info, code_vram, code)
        entries = []
        for message_id, message in sorted(messages.items()):
            if message_id in internal_ids:
                continue
            data = message.data[0]
            tokens = data.decoded_text
            entries.append({
                "id": f"0x{message_id:04X}",
                "box_type": data.box_type,
                "box_position": data.box_pos,
                "source_tokens": tokens,
                "texts_fa": [""] * sum(token["type"] == "text" for token in tokens),
            })
        if not entries:
            raise ValueError(f"No entries were decoded for {table_name}.")
        catalogs[table_name] = entries
    return catalogs


def write_catalogs(catalogs, output_dir, version):
    # A new directory prevents an extraction from replacing any translation work.
    output_dir.mkdir(parents=True, mode=0o700)
    for table, entries in catalogs.items():
        catalog = {
            "format": "mmfa-message-catalog-v1",
            "version": version,
            "language": "en",
            "table": table,
            "entries": entries,
        }
        (output_dir / f"{table}.json").write_text(
            json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        lines = [f"# {version} / {table}"]
        for entry in entries:
            tokens = (
                f"«{token['index']}: {token['text']}»"
                if token["type"] == "text" else f"[{token['value']}]"
                for token in entry["source_tokens"]
            )
            lines.append(f"{entry['id']}  {''.join(tokens)}")
        (output_dir / f"{table}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path, help="Local US cartridge dump in z64, v64 or n64 byte order")
    parser.add_argument("--mm-source", type=Path, default=MM_SOURCE, help="ZeldaRET mm checkout")
    parser.add_argument(
        "--out", type=Path, default=PROJECT / "private" / "n64-us",
        help="New directory for private JSON and TXT exports",
    )
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(args.mm_source.resolve() / "tools"))

    try:
        if args.out.exists():
            raise FileExistsError(f"Output directory already exists: {args.out}")
        checksum_path = args.mm_source / "baseroms" / VERSION / "checksum-compressed.md5"
        expected = checksum_path.read_text(encoding="utf-8").split()[0]
        rom = load_rom(args.rom, expected)

        from version import version_config

        config = version_config.load_version_config(VERSION)
        private_dir = PROJECT / "private"
        private_dir.mkdir(mode=0o700, exist_ok=True)
        with TemporaryDirectory(prefix="mmfa-", dir=private_dir) as temporary:
            segments = Path(temporary)
            extract_segments(
                rom, config, ("code", "message_data_static", "staff_message_data_static"), segments
            )
            catalogs = decode_tables(segments, config)
        write_catalogs(catalogs, args.out, VERSION)
    except (ImportError, OSError, ValueError) as error:
        parser.exit(1, f"Extraction failed: {error}\n")

    for table, entries in catalogs.items():
        print(f"{table}: {len(entries)} entries in {args.out}")


if __name__ == "__main__":
    main()
