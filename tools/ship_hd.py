"""Generate new UI art at 4x for 2Ship 5.0.1. No input game textures are copied."""

import argparse
import json
import struct
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile

from extract_messages import MM_SOURCE, PROJECT
from PIL import Image, ImageDraw, ImageFilter
from rtl import FONTS, RTL, face

SCALE = 4


def render(text, family, w, h, style="caption"):
    size = w * SCALE, h * SCALE
    ink = Image.new("L", size)
    f = face(family, min(160, round(h * SCALE * 0.94)))
    l, t, r, b = f.getbbox(text, **RTL)
    mask = Image.new("L", (r - l, b - t))
    ImageDraw.Draw(mask).text((-l, -t), text, font=f, fill=255, **RTL)
    mask = mask.crop(mask.getbbox())
    margin = 12 if style == "button" else 4
    ratio = min(
        1,
        (size[0] - 2 * margin) / mask.width,
        (size[1] - (16 if style == "button" else 6)) / mask.height,
    )
    if ratio < 1:
        mask = mask.resize(
            tuple(max(1, round(v * ratio)) for v in mask.size), Image.Resampling.LANCZOS
        )
    ink.paste(mask, ((size[0] - mask.width) // 2, (size[1] - mask.height) // 2))
    if style == "button":
        img = Image.new("RGBA", size)
        draw = ImageDraw.Draw(img)
        for i, k in [(0, 40), (2, 250), (5, 175)]:
            draw.rounded_rectangle(
                (i, i, size[0] - 1 - i, size[1] - 1 - i),
                radius=10 - i,
                fill=(k, k, k, 255),
            )
        img.paste((12, 12, 12, 255), (0, 0, *size), ink)
        return img
    if style == "plain":
        return Image.merge("RGBA", (ink, ink, ink, ink))
    return Image.merge("RGBA", (ink, ink, ink, ink.filter(ImageFilter.MaxFilter(7))))


def resource(im):
    # libultraship 7cb1022, ResourceFactoryBinaryTextureV1. Full RGBA upload
    # (TEX_FLAG_LOAD_AS_IMG), with the original tile/UV layout.
    return (
        struct.pack("<IIIQ", 0, 0x4F544558, 1, 0xDEADBEEFDEADBEEF).ljust(64, b"\0")
        + struct.pack("<IIIIffI", 1, *im.size, 2, 1.0, 1.0, im.width * im.height * 4)
        + im.tobytes()
    )


def assets(family):
    def load(name):
        return json.loads((PROJECT / "translations" / (name + ".json")).read_text())

    ui, names, extra = load("ui"), load("names"), load("menu-extra")
    for group, folder in (
        ("title_static", "misc"),
        ("do_action_static", "interface"),
        ("icon_item_jpn_static", "interface"),
        ("item_name_static", "archives"),
        ("map_name_static", "archives"),
        ("schedule_static", "interface"),
        ("week_static", "interface"),
        ("parameter_static", "interface"),
        ("icon_item_gameover_static", "interface"),
        ("icon_item_dungeon_static", "interface"),
        ("daytelop_static", "misc"),
    ):
        xml = ElementTree.parse(MM_SOURCE / "assets/xml" / folder / (group + ".xml"))
        for index, t in enumerate(xml.iter("Texture")):
            key = t.get("OutName", "")
            w, h = int(t.get("Width")), int(t.get("Height"))
            im = None
            text = None
            style = "plain" if t.get("Format") in ("i4", "i8") else "caption"
            if group in ui and key.endswith("_eng"):
                text = ui[group].get(key[:-4])
                if t.get("Format") == "ia16":
                    style = "button"
            elif group in names:
                if group == "item_name_static" and "JPN" in t.get("Name"):
                    continue
                text = names[group].get(str(index))
                if group == "item_name_static":
                    # PC uses US item IDs. Redux swaps blue fire with drums.
                    if index == 28:
                        text = names[group]["5"]
                    if index in (2, 3, 4) and text:
                        text = text.split(" (")[0]
            elif key == "tatl_c_up_eng":
                text = extra["tatl"]
            elif key == "bombers_notebook_time_of_day_eng":
                text = extra["clock"]
            elif key == "bombers_notebook_1800":
                text = "۱۸:۰۰"
            elif key.startswith(("clock_day_", "bombers_notebook_day_")):
                suffix = key.split("day_")[1].removesuffix("_eng")
                if suffix in ("1st", "2nd", "final"):
                    text = ui["title_static"][
                        {"1st": "first_day", "2nd": "second_day", "final": "final_day"}[
                            suffix
                        ]
                    ]
            elif key.startswith("game_over_p"):
                start = (int(key[-1]) - 1) * w * SCALE
                im = render(extra["game_over"], family, 192, 32).crop(
                    (start, 0, start + w * SCALE, h * SCALE)
                )
            elif key == "continue_playing_nes":
                text = extra["continue"]
            elif (
                group == "icon_item_dungeon_static"
                and key.endswith("_button")
                and "blank" not in key
            ):
                if 1 <= index <= 16:
                    text = ("ز" if index > 8 else "ط") + chr(0x6F1 + (index - 1) % 8)
                    style = "button"
            elif group == "daytelop_static":
                if "_hours_" in key:
                    text = extra[key.split("_")[0]]
                elif "_day_" in key:
                    heading = key.split("_day_")[0] + "_day"
                    name = (
                        extra[heading]
                        if heading == "new_day"
                        else ui["title_static"][heading]
                    )
                    im = Image.new("RGBA", (w * 2 * SCALE, h * SCALE))
                    im.paste(render(extra["dawn"], family, 256, 26, "plain"), (0, 0))
                    im.paste(render(name, family, 256, 38, "plain"), (0, 26 * SCALE))
                    x = w * SCALE if "_right_" in key else 0
                    im = im.crop((x, 0, x + w * SCALE, h * SCALE))
            if text:
                im = render(text, family, w, h, style)
            if im is not None:
                prefix = "misc/" if folder == "misc" else ""
                yield prefix + group + "/" + t.get("Name"), resource(im)


def pack(output, family, reference=None):
    textures = dict(assets(family))
    if reference:
        with ZipFile(reference) as archive:
            for key, raw in textures.items():
                original = archive.read(key)
                width, height = struct.unpack_from("<II", original, 68)
                if (width * SCALE, height * SCALE) != struct.unpack_from(
                    "<II", raw, 68
                ):
                    raise ValueError(f"Different source dimensions for {key}")
    with ZipFile(output, "x", compression=ZIP_DEFLATED) as out:
        for key, raw in textures.items():
            out.writestr(key, raw)
    print(output, len(textures))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--font", choices=FONTS, default="vazirmatn")
    p.add_argument("--reference", type=Path)
    args = p.parse_args()
    pack(args.output, args.font, args.reference)
