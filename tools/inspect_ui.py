"""Decode the shipped N64 texture banks and make a visual QA sheet."""

import argparse
import json
import struct
import sys
from pathlib import Path
from xml.etree import ElementTree

import crunch64
from build_fa import Cartridge
from extract_messages import MM_SOURCE, PROJECT, REDUX_MD5, VERSION, load_rom
from PIL import Image, ImageDraw, ImageFont


def decode(raw, pos, w, h, fmt):
    n = w * h
    if fmt in ("i4", "ia4"):
        packed = raw[pos : pos + n // 2]
        values = [p for b in packed for p in (b >> 4, b & 15)]
        if fmt == "i4":
            pixels = bytes(ch for p in values for ch in (255, p * 17))
        else:
            pixels = bytes(
                ch for p in values for ch in ((p >> 1) * 255 // 7, (p & 1) * 255)
            )
    elif fmt == "ia16":
        pixels = bytes(raw[pos : pos + 2 * n])
    elif fmt == "ia8":
        pixels = bytes(
            ch for p in raw[pos : pos + n] for ch in ((p >> 4) * 17, (p & 15) * 17)
        )
    elif fmt == "i8":
        pixels = bytes(ch for p in raw[pos : pos + n] for ch in (255, p))
    else:
        raise ValueError(fmt)
    if len(pixels) != 2 * n:
        raise ValueError("Texture extends past bank")
    return Image.frombytes("LA", (w, h), pixels).convert("RGBA")


def texture_index(name):
    folder = "misc" if name in ("title_static", "daytelop_static") else "interface"
    xml = ElementTree.parse(MM_SOURCE / "assets/xml" / folder / f"{name}.xml")
    return {
        t.get("OutName", "").removesuffix("_eng"): (
            int(t.get("Offset"), 16),
            int(t.get("Width")),
            int(t.get("Height")),
            t.get("Format"),
        )
        for t in xml.iter("Texture")
        if name
        in (
            "parameter_static",
            "schedule_static",
            "week_static",
            "icon_item_gameover_static",
            "daytelop_static",
            "icon_item_dungeon_static",
        )
        or t.get("OutName", "").endswith("_eng")
    }


def samples(cart):
    def bank(key):
        return cart.segment(cart.names.index(key))

    ui = json.loads((PROJECT / "translations/ui.json").read_text())
    for name in ("title_static", "do_action_static", "icon_item_jpn_static"):
        data = bank(name)
        index = texture_index(name)
        for key in ui[name]:
            yield key, decode(data, *index[key])
    for key in ui["headings"]:
        row = Image.new("RGBA", (240, 16))
        for col in range(3):
            part = f"{key}_{col}_0"
            if part in index:
                row.paste(
                    decode(data, *index[part]).crop((0, 3, 80, 19)), (col * 80, 0)
                )
        yield key, row
    for name, rows in json.loads(
        (PROJECT / "translations/names.json").read_text()
    ).items():
        data = bank(name)
        header = struct.unpack_from(">I", data)[0]
        for k in rows:
            left, right = struct.unpack_from(">II", data, int(k) * 4)
            if int(k) == 0:
                left = 0
            raw = crunch64.yaz0.decompress(bytes(data[header + left : header + right]))
            yield f"{name.split('_')[0]} {k}", decode(raw, 0, 128, 16, "ia4")
    hud = bank("parameter_static")
    index = texture_index("parameter_static")
    font = bank("nes_font_static")
    for group in ("counter_digit", "ammo_digit", "final_hours_clock_digit", "dialogue"):
        row = Image.new("RGBA", (160, 16))
        for i in range(10):
            im = (
                decode(font, (16 + i) * 128, 16, 16, "i4")
                if group == "dialogue"
                else decode(hud, *index[f"{group}_{i}"])
            )
            if not im.getbbox():
                raise ValueError(f"{group} digit {i} is blank")
            row.paste(im, (16 * i, 0))
        yield group, row


def calendar_samples(cart):
    for name, prefix in (
        ("week_static", "clock_day_"),
        ("schedule_static", "bombers_notebook_day_"),
    ):
        data = cart.segment(cart.names.index(name))
        index = texture_index(name)
        for day in ("1st", "2nd", "final"):
            key = prefix + day
            yield key, decode(data, *index[key])
    yield "bombers_notebook_1800", decode(data, *index["bombers_notebook_1800"])
    digits = Image.new("RGBA", (160, 17))
    for i in range(10):
        im = decode(data, *index[f"bombers_notebook_digit_{i}"])
        if not im.getbbox():
            raise ValueError(f"Missing notebook digit {i}")
        digits.paste(im, (16 * i, 0))
    yield "bombers_notebook_digits", digits


def extra_samples(cart):
    def group(name):
        data = cart.segment(cart.names.index(name))
        index = texture_index(name)
        return lambda key: decode(data, *index[key])

    yield "time_of_day", group("schedule_static")("bombers_notebook_time_of_day")
    yield "tatl", group("parameter_static")("tatl_c_up")
    game = group("icon_item_gameover_static")
    yield "continue", game("continue_playing_nes")
    header = Image.new("RGBA", (192, 32))
    for j in range(3):
        header.paste(game(f"game_over_p{j + 1}"), (64 * j, 0))
    yield "game_over", header
    floor = group("icon_item_dungeon_static")
    for j in range(1, 9):
        for key in (f"{j}f", f"b{j}"):
            yield key, floor(f"dungeon_map_{key}_button")
    day = group("daytelop_static")
    for key in ("first_day", "second_day", "final_day", "new_day"):
        title = Image.new("RGBA", (256, 64))
        for j, side in enumerate(("left", "right")):
            title.paste(day(f"{key}_{side}_nes"), (128 * j, 0))
        yield key, title
    for hours in (72, 48, 24):
        yield f"{hours}h", day(f"{hours}_hours_nes")


def inspect(rom, output):
    sys.path.insert(0, str(MM_SOURCE / "tools"))
    from buildtools import dmadata
    from version import version_config

    cfg = version_config.load_version_config(VERSION)
    cart = Cartridge(load_rom(PROJECT / "private/redux.z64", REDUX_MD5), cfg)
    cart.image = rom.read_bytes()
    cart.dma = dmadata.read_dmadata(memoryview(cart.image), cfg.dmadata_start)
    rows = [*samples(cart), *calendar_samples(cart), *extra_samples(cart)]
    canvas = Image.new("RGB", (4 * 520, ((len(rows) + 3) // 4) * 82), "#101824")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=15)
    for i, (key, im) in enumerate(rows):
        if not im.getbbox() or im.width > 256 or im.height > 64:
            raise ValueError(f"Check {key}, {im.size}")
        x, y = (i % 4) * 520, (i // 4) * 82
        draw.rounded_rectangle((x + 3, y + 3, x + 515, y + 79), 6, fill="#253548")
        draw.text((x + 18, y + 6), key, fill="#9bd1e7", font=font)
        scale = min(2, 52 / im.height)
        view = im.resize(
            (round(im.width * scale), round(im.height * scale)),
            Image.Resampling.NEAREST,
        )
        canvas.paste(view, (x + 260 - view.width // 2, y + 51 - view.height // 2), view)
    with output.open("xb") as file:
        canvas.save(file, format="PNG")
    print(output, len(rows), "samples")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    inspect(args.rom, args.output)
