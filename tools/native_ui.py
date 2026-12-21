"""Rebuild English UI textures in the existing N64 IA4, IA8, IA16 and I4 slots."""

from xml.etree import ElementTree

from extract_messages import MM_SOURCE
from PIL import Image, ImageChops, ImageFilter
from rtl import pack4, raster


def label(text, family, width, height, margin):
    ink = raster(text, family, 16)
    ink = ink.crop(ink.getbbox())
    scale = min(1, (width - 2 * margin) / ink.width, (height - 2 * margin) / ink.height)
    if scale < 1:
        ink = ink.resize(
            (round(ink.width * scale), round(ink.height * scale)),
            Image.Resampling.LANCZOS,
        )
    mask = Image.new("L", (width, height))
    mask.paste(ink, ((width - ink.width) // 2, (height - ink.height) // 2))
    return mask


def encode(mask, fmt):
    values = mask.tobytes()
    if fmt == "i4":
        return pack4(v >> 4 for v in values)
    # The vanilla menus tint the white letters and expect an embedded black edge.
    alpha = mask.filter(ImageFilter.MaxFilter(3)).tobytes()
    if fmt == "ia8":
        return bytes((v & 0xF0) | (a >> 4) for v, a in zip(values, alpha))
    if fmt == "ia4":
        return pack4(
            ((min(255, v * 3 // 2) >> 5) * 2 + 1) if a >= 72 else 0
            for v, a in zip(values, alpha)
        )
    raise ValueError(f"Unknown texture format {fmt}")


def button(original, mask):
    """Preserve the bevel and alpha. Keep the centre brighter than the black label."""
    w, h = mask.size
    result = bytearray(original)
    shadow = ImageChops.offset(mask, 1, 1)
    for y in range(2, h - 2):
        for x in range(4, w - 4):
            grey = 165 + round(57 * (1 - abs(x * 2 / w - 1)))
            grey += round((255 - grey) * shadow.getpixel((x, y)) / 255)
            result[(y * w + x) * 2] = round(grey * (1 - mask.getpixel((x, y)) / 255))
    return result


def heading(data, textures, key, text, family):
    # Rebuild the title band only. Long English headings straddle three tiles.
    columns = [i for i in range(3) if f"{key}_{i}_0" in textures]
    w = 80 * len(columns)
    mask = label(text, family, w, 16, 1)
    for col, idx in enumerate(columns):
        offset, _, _, _ = textures[f"{key}_{idx}_0"]
        for y in range(3, 19):
            for x in range(80):
                screen = col * 80 + x
                radius = 33 if w == 80 else 57
                if abs(screen - w // 2) > radius:
                    continue
                pos = offset + y * 80 + x
                # Continue the menu's horizontal metallic gradient across the label.
                luminosity = 244 - abs(screen - w // 2) - ((x * 7 + y * 11) % 17)
                grey = round(luminosity * (1 - mask.getpixel((screen, y - 3)) / 255))
                data[pos] = (grey & 0xF0) | (data[pos] & 15)


def patch_ui(cart, labels, family, extra=None, compact_return=False):
    for directory, name in (
        ("misc", "title_static"),
        ("interface", "do_action_static"),
        ("interface", "icon_item_jpn_static"),
    ):
        index = cart.names.index(name)
        data = cart.segment(index)
        tree = ElementTree.parse(MM_SOURCE / "assets/xml" / directory / f"{name}.xml")
        textures = {
            node.get("OutName").removesuffix("_eng"): (
                int(node.get("Offset"), 16),
                int(node.get("Width")),
                int(node.get("Height")),
                node.get("Format"),
            )
            for node in tree.iter("Texture")
            if node.get("OutName", "").endswith("_eng")
        }
        for key, text in labels[name].items():
            offset, width, height, fmt = textures[key]
            if fmt == "ia16":
                mask = label(text, family, width - 8, height, 2)
                full = Image.new("L", (width, height))
                full.paste(mask, (4, 0))
                buf = button(data[offset : offset + 2 * width * height], full)
            else:
                mask = label(text, family, width, height, 1)
                if compact_return and name == "do_action_static" and key == "return":
                    # B and Start use this same texture only 35px apart.
                    l, _, r, _ = mask.getbbox()
                    word = mask.crop((l, 0, r, height)).resize(
                        (28, height), Image.Resampling.LANCZOS
                    )
                    mask = Image.new("L", (width, height))
                    mask.paste(word, ((width - 28) // 2, 0))
                buf = encode(mask, fmt)
            if offset + len(buf) > len(data):
                raise ValueError(f"{key} exceeds {name}")
            data[offset : offset + len(buf)] = buf
        if name == "icon_item_jpn_static":
            for key, text in labels["headings"].items():
                heading(data, textures, key, text, family)
        cart.replace(index, data)
    patch_calendar(cart, labels["title_static"], family, extra)
    if extra:
        patch_extra(cart, labels["title_static"], extra, family)
    print(f"UI: {sum(map(len, labels.values()))} labels")


def name_archive(original, rows, family):
    """CmpDma uses byte offsets and independent Yaz0 streams, not a single texture bank."""
    import struct

    import crunch64

    (header,) = struct.unpack_from(">I", original)
    count = header // 4 - 1
    offsets = [0, *struct.unpack_from(f">{count}I", original, 4)]
    if not set(rows) <= {str(k) for k in range(count)}:
        raise ValueError("Invalid name index")
    data = bytearray(header)
    struct.pack_into(">I", data, 0, header)
    for i, offset in enumerate(offsets[:-1]):
        # Redux interchanges two indices. Adjacent pointers aren't always ordered.
        src = original[header + offset :]
        if not src.startswith(b"Yaz0"):
            raise ValueError("Bad compressed name")
        if str(i) in rows:
            raw = encode(label(rows[str(i)], family, 128, 16, 1), "ia4")
        else:
            raw = bytes(crunch64.yaz0.decompress(bytes(src)))
        if len(raw) != 0x400:
            raise ValueError("Unexpected name size")
        stream = bytes(crunch64.yaz0.compress(raw))
        data.extend(stream.ljust((len(stream) + 15) & ~15, b"\0"))
        struct.pack_into(">I", data, 4 * (i + 1), len(data) - header)
    if len(data) > len(original):
        raise ValueError(
            f"Name archive exceeds original by {len(data) - len(original)}"
        )
    return data.ljust(len(original), b"\0")


def patch_names(cart, labels, family):
    for name in ("item_name_static", "map_name_static"):
        index = cart.names.index(name)
        cart.replace(index, name_archive(cart.segment(index), labels[name], family))
        print(f"{name}: {len(labels[name])} names")


def patch_calendar(cart, labels, family, extra=None):
    """Reuse the existing day labels in the three-day clock and the notebook."""
    from player_names import numeral

    for name in ("schedule_static", "week_static"):
        idx = cart.names.index(name)
        data = cart.segment(idx)
        tree = ElementTree.parse(MM_SOURCE / "assets/xml/interface" / f"{name}.xml")
        textures = {t.get("OutName"): t for t in tree.iter("Texture")}

        def write(key, mask, fmt, textures=textures, data=data):
            tex = textures[key]
            w, h = int(tex.get("Width")), int(tex.get("Height"))
            pos = int(tex.get("Offset"), 16)
            if mask.size != (w, h) or tex.get("Format") != fmt or not mask.getbbox():
                raise ValueError(f"Bad calendar asset {key}")
            raw = mask.tobytes() if fmt == "i8" else encode(mask, fmt)
            if pos + len(raw) > len(data):
                raise ValueError(key)
            data[pos : pos + len(raw)] = raw

        for day, key, width in (
            ("1st", "first_day", 38),
            ("2nd", "second_day", 42),
            ("final", "final_day", 46),
        ):
            if name == "week_static":
                write("clock_day_" + day, label(labels[key], family, 48, 27, 2), "i8")
            else:
                # The stock time popup draws a small circle at x=56.
                # Offsets are 16, 12 and 9 respectively for the three days.
                row = Image.new("L", (48, 22))
                row.paste(label(labels[key], family, width, 22, 1), (0, 0))
                write("bombers_notebook_day_" + day + "_eng", row, "ia8")
        if name == "schedule_static":
            if extra:
                write(
                    "bombers_notebook_time_of_day_eng",
                    large_label(extra["clock"], family, 96, 20, 18),
                    "i4",
                )
            # Use the per-digit advance from z_play_hireso.c.
            for i, advance in enumerate((13, 8, 12, 13, 14, 13, 12, 12, 13, 12)):
                digit = Image.new("L", (16, 17))
                digit.paste(numeral(family, i, advance, 17), (0, 0))
                write(f"bombers_notebook_digit_{i}", digit, "i4")
            write("bombers_notebook_1800", label("۱۸:۰۰", family, 48, 11, 1), "ia4")
        cart.replace(idx, data)


def large_label(text, family, w, h, size):
    """Render a connected line before cutting at the original tile boundaries."""
    from PIL import ImageDraw
    from rtl import RTL, face

    font = face(family, size)
    l, t, r, b = font.getbbox(text, **RTL)
    im = Image.new("L", (r - l, b - t))
    ImageDraw.Draw(im).text((-l, -t), text, font=font, fill=255, **RTL)
    im = im.crop(im.getbbox())
    scale = min(1, (w - 4) / im.width, (h - 3) / im.height)
    if scale < 1:
        im = im.resize(
            (round(im.width * scale), round(im.height * scale)),
            Image.Resampling.LANCZOS,
        )
    out = Image.new("L", (w, h))
    out.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return out


def patch_extra(cart, titles, extra, family):
    # The blank slot is transparent. Preserve the 1F border and rebuild the face.
    floors = cart.segment(11)
    template = bytes(floors[0x180:0x300])
    for i in range(16):
        digit = chr(0x6F1 + i % 8)
        text = ("ز" if i >= 8 else "ط") + digit
        mask = label(text, family, 20, 10, 0)
        buf = bytearray(template)
        for y in range(mask.height):
            for x in range(mask.width):
                pos = (y + 2) * 24 + x + 2
                lum = 12 if y < 5 else 11
                buf[pos] = (round(lum * (255 - mask.getpixel((x, y))) / 255) << 4) | (
                    buf[pos] & 15
                )
        off = (i + 1) * 0x180
        floors[off : off + 0x180] = buf
    cart.replace(11, floors)
    game = cart.segment(12)
    header = large_label(extra["game_over"], family, 192, 32, 31)
    for i in range(3):
        part = header.crop((64 * i, 0, 64 * (i + 1), 32))
        game[i * 2048 : (i + 1) * 2048] = encode(part, "ia8")
    game[0x2980:0x3300] = encode(label(extra["continue"], family, 152, 16, 1), "ia8")
    cart.replace(12, game)
    day = cart.segment(1128)
    for i, key in enumerate(("first_day", "second_day", "final_day", "new_day")):
        text = titles[key] if key != "new_day" else extra[key]
        row = Image.new("L", (256, 64))
        row.paste(large_label(extra["dawn"], family, 256, 26, 23), (0, 0))
        row.paste(large_label(text, family, 256, 38, 38), (0, 26))
        for j in range(2):
            pos = (2 * i + j) * 4096
            day[pos : pos + 4096] = encode(
                row.crop((128 * j, 0, 128 * j + 128, 64)), "i4"
            )
    for i, n in enumerate(("72", "48", "24")):
        pos = 0x8000 + i * 0x900
        day[pos : pos + 0x900] = encode(
            large_label(extra[n], family, 144, 32, 20), "i4"
        )
    cart.replace(1128, day)
