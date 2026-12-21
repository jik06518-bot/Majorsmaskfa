"""US Redux file select, name expansion and numeral textures."""

import struct
from xml.etree import ElementTree

from extract_messages import MM_SOURCE
from PIL import Image, ImageDraw
from rtl import RTL, face, pack4

# Keep all vanilla 0..64 names and the 0x3e space intact.
LETTERS = "ضصثقفغعهخحجچژشسیبلاتنمکگءؤظطزرذدپوآأئۀة"
SHORTCUTS = "لینکارسمهوپدش"
FILE_VRAM = 0x80804010


def joins(letter):
    return 0 if letter == "ء" else 1 if letter in "ادذرزژوآأؤةۀ" else 3


def glyph(family, letter, form):
    flags = joins(letter) & form
    text = ("\u200d" if flags & 1 else "") + letter + ("\u200d" if flags & 2 else "")
    font = face(family, 16)
    left, _, right, bottom = font.getbbox(text, anchor="ls", **RTL)
    ink = Image.new("L", (max(1, right - left), 16))
    ImageDraw.Draw(ink).text(
        (-left, min(12, 16 - bottom)), text, font=font, anchor="ls", fill=255, **RTL
    )
    box = ink.getbbox()
    if not box:
        raise ValueError(f"No glyph for U+{ord(letter):04X}")
    ink = ink.crop((box[0], 0, box[2], 16))
    if ink.width > 16:
        ink = ink.resize((16, 16), Image.Resampling.LANCZOS)
    out = Image.new("L", (16, 16))
    x = 16 - ink.width if flags == 1 else 0 if flags & 2 else (16 - ink.width) // 2
    out.paste(ink, (x, 0))
    # The pen ends at a fixed baseline in the two font families.
    if flags:
        draw = ImageDraw.Draw(out)
        if flags & 2:
            draw.line((0, 11, x + 2, 11), fill=255, width=2)
        if flags & 1:
            draw.line((ink.width + x - 2, 11, 15, 11), fill=255, width=2)
    return pack4(min(15, int(p * 1.14) >> 4) for p in out.tobytes())


def jal(address):
    return 0x0C000000 | ((address >> 2) & 0x3FFFFFF)


def apply_words(data, base, patches):
    for addr, original, replacement in patches:
        pos = addr - base
        if struct.unpack_from(">I", data, pos)[0] != original:
            raise ValueError(f"Unexpected instruction at {addr:08X}")
        struct.pack_into(">I", data, pos, replacement)


def install_names(cart, code, payload, family, hub=None):
    if len(LETTERS) != 39 or len(set(LETTERS)) != 39:
        raise ValueError("Invalid Persian keyboard")
    if any(payload[0x10000:0x14E00]) or any(payload[0x7F40:0x7FE7]):
        raise ValueError("Redux name slots unavailable")
    payload[0x7FC0:0x7FE7] = bytes(map(joins, LETTERS))
    payload[0x10000:0x14E00] = b"".join(
        glyph(family, c, form) for form in range(4) for c in LETTERS
    )
    if code[0x801BDB30 - 0x800A5AC0 :][:92].index(140) != 91:
        raise ValueError("Unexpected font ordering")
    apply_words(
        code,
        0x800A5AC0,
        [
            (0x800F5074, 0x8FB10018, jal(0x80757B30) - 0x4000000),
            (0x8015B6C0, 0x3C12801F, jal(0x80757B50)),
            (0x8015B6C4, 0x02519021, 0),
            (0x8015B6C8, 0x9252F69C, 0),
            (0x8015B788, 0x0C03D3D5, jal(0x80757B90)),
            (0x8015DF7C, 0x87AD00DA, jal(0x807579A0)),
            (0x8015DF80, 0x00D15021, 0),
            (0x8015DF84, 0x915900DE, 0x87AD00DA),
            (
                0x801D0600,
                0x41300000,
                0x41600000 if hub and "reflow" in hub else 0x41400000,
            ),
        ],
    )
    overlay = cart.segment(35)
    start = 0x808141F0 - FILE_VRAM
    if overlay[start : start + 52] != bytes(range(10, 62)):
        raise ValueError("Unknown keyboard")
    layout = bytes(96 + LETTERS.index(c) for c in LETTERS + SHORTCUTS)
    if len(layout) != 52:
        raise ValueError("Invalid shortcut row")
    payload[0x7F40:0x7F74] = overlay[start : start + 52]
    payload[0x7F80:0x7FB4] = layout
    overlay[start : start + 52] = layout
    # Horizontal offsets are only defined for 65 Latin symbols. Texture
    # bearings for the new glyphs are already baked into their 16x16 cells.
    apply_words(
        overlay,
        FILE_VRAM,
        [
            (0x808086B4, 0x00047840, 0x00007825),
            (0x808086BC, 0x872E0000, 0x00007025),
            (0x8080DF70, 0x000DC040, 0x0000C025),
            (0x8080DF78, 0x84AE0000, 0x00007025),
            (0x80808C1C, 0x91CE4414, jal(0x80757C10)),
            (0x8080F398, 0x93184414, jal(0x80757C30)),
            (0x8080F450, 0x91CE4414, jal(0x80757C40)),
            (0x80808E20, 0x00008825, jal(0x80757D50)),
        ],
    )
    if hub:
        from hub import menu_hook

        menu_hook(overlay, hub)
    cart.replace(35, overlay)


def numeral(family, digit, width, height):
    font = face(family, 20)
    text = chr(0x6F0 + digit)
    l, t, r, b = font.getbbox(text)
    im = Image.new("L", (r - l, b - t))
    ImageDraw.Draw(im).text((-l, -t), text, font=font, fill=255)
    im = im.crop(im.getbbox())
    w, h = width - 1, min(height - 1, round(width * 1.35))
    if digit == 0:
        w = h = round(width * 0.54)
    elif digit == 1:
        w = max(2, round(width * 0.35))
    im = im.resize((w, h), Image.Resampling.LANCZOS).point(
        lambda v: min(255, int(v * 1.26))
    )
    out = Image.new("L", (width, height))
    out.paste(im, ((width - w) // 2, (height - h) // 2))
    return out


def install_digits(cart, family, extra=None):
    font = cart.segment(28)
    for i in range(10):
        im = Image.new("L", (16, 16))
        im.paste(numeral(family, i, 10, 16), (0, 0))
        pos = (16 + i) * 128
        font[pos : pos + 128] = pack4(p >> 4 for p in im.tobytes())
    cart.replace(28, font)
    hud = cart.segment(1126)
    xml = ElementTree.parse(MM_SOURCE / "assets/xml/interface/parameter_static.xml")
    found = 0
    for tex in xml.iter("Texture"):
        name = tex.get("OutName", "")
        if not name[-1:].isdigit() or not name.startswith(
            ("counter_digit_", "ammo_digit_", "final_hours_clock_digit_")
        ):
            continue
        index = int(name[-1])
        im = numeral(family, index, int(tex.get("Width")), int(tex.get("Height")))
        raw = im.tobytes()
        if tex.get("Format") == "ia8":
            raw = bytes((p & 0xF0) | (p >> 4) for p in raw)
        elif tex.get("Format") != "i8":
            raise ValueError(name)
        off = int(tex.get("Offset"), 16)
        hud[off : off + len(raw)] = raw
        found += 1
    if found != 30:
        raise ValueError("Unexpected digit count")
    if extra:
        from native_ui import encode, label

        hud[0x2AE0:0x2BA0] = encode(label(extra["tatl"], family, 32, 12, 1), "ia4")
    cart.replace(1126, hud)
