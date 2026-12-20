"""Private, non-linguistic stress input. Never distribute the resulting ROM."""

import argparse
import json
import random
import sys
from pathlib import Path

from build_fa import CODE, Cartridge
from extract_messages import MM_SOURCE, PROJECT, REDUX_MD5, VERSION, load_rom
from intake import raw_rows
from rtl import Compiler
from translation_batches import BUTTON, read_json


def sample(text, factor, rng):
    if not text.strip():
        return text
    # Deliberately vary letter joins and strip boundaries. These strings are
    # random glyph sequences and must not enter any translation batch.
    length = max(1, int(len(BUTTON.sub("", text)) * factor))
    return "".join(rng.choices("پتجچثسشعغقهکگلمنبیزوراد", k=length)) + "".join(
        BUTTON.findall(text)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    if not args.destination.resolve().is_relative_to((PROJECT / "private").resolve()):
        parser.error("Use a new private fixture file")
    sys.path.insert(0, str(MM_SOURCE / "tools"))
    from text import msgdis
    from version import version_config

    config = version_config.load_version_config(VERSION)
    cart = Cartridge(load_rom(PROJECT / "private/redux.z64", REDUX_MD5), config)
    code = cart.segment(31)
    source = read_json(PROJECT / "private/n64-us-redux-drive/translation-source.json")
    pilot = dict(
        row
        for name in ("intro", "masks", "time", "forest")
        for row in read_json(PROJECT / f"translations/{name}.json")["messages"]
    )
    c = Compiler("vazirmatn", msgdis.MessageDecoderNES())
    credits = msgdis.MessageDecoderCredits()
    rng = random.Random(107)
    out = {}
    for table, symbol, index in [
        ("messages", "sMessageTableNES", 29),
        ("credits", "sMessageTableCredits", 30),
    ]:
        out[table] = []
        data = dict(
            raw_rows(
                code,
                cart.segment(index),
                config.variables[symbol] - CODE,
                len(source[table]),
            )
        )
        for key, parts in source[table]:
            strings = [s for s in parts if isinstance(s, str)]
            if not strings:
                continue
            for factor in (0.88, 0.61, 0.35, 0.1):
                tr = pilot.get(key, [sample(s, factor, rng) for s in strings])
                try:
                    if table == "messages":
                        c.compile(
                            data[key], tr, narration=0x1F52 <= int(key, 16) <= 0x1F56
                        )
                    else:
                        c.credits(data[key], tr, credits)
                    out[table].append([key, tr])
                    break
                except ValueError as exc:
                    if factor == 0.1 or "Line too long" not in str(exc):
                        raise ValueError(f"{table}/{key}: {exc}") from exc
        print(table, len(out[table]))
    with args.destination.open("x", encoding="utf-8") as file:
        json.dump(out, file, ensure_ascii=False)


if __name__ == "__main__":
    main()
