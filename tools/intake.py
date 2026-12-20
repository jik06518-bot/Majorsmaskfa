"""Validate returned batches and measure every translated row in both N64 fonts."""

import argparse
import json
import struct
import sys
import unicodedata
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from build_fa import CODE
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
from fontTools.ttLib import TTFont
from rtl import FONTS, Compiler
from translation_batches import BUTTON, TABLES, check, read_json


def raw_rows(code, bank, table, count):
    # Source catalogs are sorted by ID. The game table is not.
    for j in range(count):
        mid, ptr, nxt = struct.unpack_from(">H2xI4xI", code, table + 8 * j)
        start = ptr & 0xFFFFFF
        stop = nxt & 0xFFFFFF if nxt else len(bank)
        if not 0 <= start < stop <= len(bank):
            raise ValueError(f"Bad bank offset for {mid:04X}")
        yield f"0x{mid:04X}", bank[start:stop]


def glyph_errors(parts, coverage):
    errors = set()
    for part in parts:
        for char in BUTTON.sub("", part):
            if char in "\u200c\u200d":
                continue
            if (
                unicodedata.category(char) in {"Cf", "Cc", "Zl", "Zp"}
                or ord(char) not in coverage
            ):
                errors.add(f"U+{ord(char):04X}")
    return sorted(errors)


def unpack(paths, scratch):
    """Treat archive paths as labels only. Never extract into the project."""
    files = []
    limit = 32 << 20
    for path in paths:
        if path.suffix.lower() != ".zip":
            files.append(path)
            continue
        try:
            with ZipFile(path) as archive:
                selected = [
                    m
                    for m in archive.infolist()
                    if m.filename.lower().endswith(".json")
                    and not m.filename.startswith("__MACOSX/")
                ]
                if not selected or len(selected) > 5000:
                    raise ValueError(f"{path.name}: unexpected number of JSON entries")
                for m in selected:
                    if m.file_size > limit or m.flag_bits & 1:
                        raise ValueError(f"{path.name}: oversized or encrypted JSON")
                    label = "".join(
                        ch if ch.isalnum() or ch in "-_." else "_"
                        for ch in Path(m.filename).name
                    )
                    target = scratch / f"part-{len(files):05d}-{label[-50:]}"
                    raw = archive.read(m)
                    limit -= len(raw)
                    target.write_bytes(raw)
                    files.append(target)
        except BadZipFile as exc:
            raise ValueError(f"{path.name}: invalid ZIP") from exc
    return files


def assemble(source, paths, preview):
    # An explicit submission can replace a pilot row. Two submissions for the
    # same ID remain an error, even if the texts look identical.
    check(source, paths, False)
    rows = {key: {} for key in TABLES}
    if preview:
        for name in ("intro", "forest", "masks", "time"):
            rows["messages"].update(
                read_json(PROJECT / "translations" / f"{name}.json")["messages"]
            )
    for path in paths:
        for key, data in read_json(path).items():
            rows[key].update(data)
    return rows


def inspect(scratch, paths, preview):
    sys.path.insert(0, str(MM_SOURCE / "tools"))
    from text import msgdis
    from version import version_config

    config = version_config.load_version_config(VERSION)
    image = load_rom(PROJECT / "private/redux.z64", REDUX_MD5)
    extract_segments(
        image,
        config,
        ("code", "message_data_static", "staff_message_data_static"),
        scratch,
        redux=True,
    )
    catalogs = decode_tables(scratch, config, redux=True)
    write_translation_source(catalogs, scratch, "n64-us-redux-drive")
    source = read_json(scratch / "translation-source.json")
    rows = assemble(source, unpack(paths, scratch), preview)
    code = (scratch / "code").read_bytes()
    report = {"missing": {}, "errors": [], "fonts": {}}
    tables = {}
    for key, segment, symbol in (
        ("messages", "message_data_static", "sMessageTableNES"),
        ("credits", "staff_message_data_static", "sMessageTableCredits"),
    ):
        tables[key] = dict(
            raw_rows(
                code,
                (scratch / segment).read_bytes(),
                config.variables[symbol] - CODE,
                len(source[key]),
            )
        )
        report["missing"][key] = [
            mid
            for mid, parts in source[key]
            if mid not in rows[key] and any(isinstance(v, str) for v in parts)
        ]
    staff = msgdis.MessageDecoderCredits()
    for family, path in FONTS.items():
        with TTFont(path) as tt:
            coverage = set(tt.getBestCmap())
        compiler = Compiler(family, msgdis.MessageDecoderNES())
        narrowed = []
        for key, entries in rows.items():
            for mid, parts in entries.items():
                raw = tables[key][mid]
                try:
                    errors = glyph_errors(parts, coverage)
                    if errors:
                        raise ValueError(
                            "Missing or forbidden characters: " + ", ".join(errors)
                        )
                    start = len(compiler.adjustments)
                    if key == "credits":
                        compiler.credits(raw, parts, staff)
                    else:
                        compiler.compile(
                            raw, parts, narration=0x1F52 <= int(mid, 16) <= 0x1F56
                        )
                    if len(compiler.adjustments) > start:
                        narrowed.append([key, mid, compiler.adjustments[start:]])
                except ValueError as exc:
                    report["errors"].append([family, key, mid, str(exc)])
        report["fonts"][family] = {
            "tiles": len(compiler.tiles),
            "bytes": 128 * len(compiler.tiles),
            "narrowed": narrowed,
        }
    return report, {key: sorted(data.items()) for key, data in rows.items() if data}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--with-preview", action="store_true")
    parser.add_argument("--complete", action="store_true")
    args = parser.parse_args()
    args.destination.mkdir(parents=True, mode=0o700)
    try:
        with TemporaryDirectory(dir=PROJECT / "private") as scratch:
            report, merged = inspect(Path(scratch), args.inputs, args.with_preview)
    except (ValueError, OSError) as exc:
        report = {"errors": [str(exc)]}
    result = args.destination / "report.json"
    result.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    if report["errors"] or (args.complete and any(report["missing"].values())):
        raise SystemExit(f"Review {result}. No merged file written.")
    (args.destination / "merged.json").write_text(
        json.dumps(merged, ensure_ascii=False, indent=1) + "\n"
    )
    for font, stats in report["fonts"].items():
        print(f"{font}: {stats['tiles']} tiles, {len(stats['narrowed'])} rows fitted")
    print(f"Missing {sum(map(len, report['missing'].values()))} rows. See {result}")


if __name__ == "__main__":
    main()
