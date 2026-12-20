"""Split a private source catalog and validate the resulting translation batches."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import unicodedata
from zipfile import ZIP_DEFLATED, ZipFile


TABLES = ("messages", "credits")
BUTTON = re.compile(r"\[(?:[ABLRCZ]|C-(?:Up|Down|Left|Right)|Control-Pad)\]|▼")


def read_json(path):
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def batches(source, size):
    for table in TABLES:
        rows = [row for row in source.get(table, []) if any(isinstance(part, str) for part in row[1])]
        for offset in range(0, len(rows), size):
            batch = {key: source[key] for key in ("format", "version", "language")}
            batch[table] = rows[offset:offset + size]
            name = f"{table}-{offset // size + 1:03d}.json"
            yield name, json.dumps(batch, ensure_ascii=False, separators=(",", ":")) + "\n"


def split(source, output, size):
    output.mkdir(mode=0o700, parents=True)
    for name, body in batches(source, size):
        (output / name).write_text(body, encoding="utf-8")


def pack(source, path, output, previous=None):
    if source.get("version") not in {"n64-us", "n64-us-redux-drive"} or any(not source.get(table) for table in TABLES):
        raise ValueError("The translator kit requires the complete US source.")
    if previous and (source["version"] != "n64-us-redux-drive" or previous.get("version") != "n64-us"):
        raise ValueError("--compare-us expects the US source when packing Redux.")
    docs = Path(__file__).resolve().parents[1] / "docs"
    with ZipFile(output, "x", compression=ZIP_DEFLATED) as archive:
        archive.write(path, "translation-source.json")
        for guide in ("translator.fa.md", "glossary.fa.md", "voices.fa.md"):
            archive.write(docs / guide, guide)
        if previous:
            before = dict(previous["messages"])
            changed = {**source, "credits": [], "messages": [[k, v] for k, v in source["messages"] if before.get(k) != v]}
            for name, body in batches(changed, 40):
                archive.writestr("review-us-to-redux/" + name, body)
        for name, body in batches(source, 40):
            archive.writestr("batches/" + name, body)


def check(source, paths, complete):
    expected = {
        (table, key): [part for part in parts if isinstance(part, str)]
        for table in TABLES
        for key, parts in source.get(table, [])
    }
    seen = set()
    for path in paths:
        result = read_json(path)
        if not isinstance(result, dict) or not result or set(result) - set(TABLES):
            raise ValueError(f"{path.name}: expected messages and/or credits.")
        for table, rows in result.items():
            if not isinstance(rows, list) or not rows:
                raise ValueError(f"{path.name}: {table} must be a nonempty array.")
            for row in rows:
                if (not isinstance(row, list) or len(row) != 2 or not isinstance(row[0], str)
                        or not isinstance(row[1], list) or not all(isinstance(s, str) for s in row[1])):
                    raise ValueError(f"{path.name}: expected [message ID, [translated strings]].")
                key, translated = row
                location = f"{path.name} {table}/{key}"
                id_pair = (table, key)
                if id_pair not in expected or id_pair in seen:
                    raise ValueError(f"{location}: unknown or repeated ID.")
                original = expected[id_pair]
                if len(original) != len(translated):
                    raise ValueError(f"{location}: expected {len(original)} text fragments, got {len(translated)}.")
                for src, dst in zip(original, translated, strict=True):
                    if not src.strip() and src != dst:
                        raise ValueError(f"{location}: preserve whitespace-only fragments exactly.")
                    if Counter(BUTTON.findall(src)) != Counter(BUTTON.findall(dst)):
                        raise ValueError(f"{location}: button or icon placeholders differ from the source.")
                    if "\n" in dst or "\r" in dst or not unicodedata.is_normalized("NFC", dst):
                        raise ValueError(f"{location}: text fragments must be NFC and single-line.")
                    if src.strip() and not dst.strip():
                        raise ValueError(f"{location}: a nonblank source fragment has a blank translation.")
                seen.add(id_pair)
    required = {key for key, texts in expected.items() if texts}
    print(f"Validated {len(seen & required)} of {len(required)} text-bearing messages.")
    if complete and required - seen:
        raise ValueError(f"{len(required - seen)} text-bearing messages are missing.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("split")
    make.add_argument("source", type=Path)
    make.add_argument("output", type=Path)
    make.add_argument("--size", type=int, default=40)
    kit = commands.add_parser("pack", help="Bundle both US tables, guides and batches for translation.")
    kit.add_argument("source", type=Path)
    kit.add_argument("output", type=Path)
    kit.add_argument("--compare-us", type=Path)
    verify = commands.add_parser("check")
    verify.add_argument("source", type=Path)
    verify.add_argument("translations", nargs="+", type=Path)
    verify.add_argument("--complete", action="store_true")
    args = parser.parse_args()
    try:
        source = read_json(args.source)
        if source.get("format") != "mmfa-translation-source-v1":
            raise ValueError("Expected a translation-source.json catalog.")
        if args.command == "pack":
            pack(source, args.source, args.output, read_json(args.compare_us) if args.compare_us else None)
        elif args.command == "split":
            if args.size < 1:
                parser.error("--size must be positive.")
            split(source, args.output, args.size)
        else:
            check(source, args.translations, args.complete)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
