"""Shape logical Persian runs and compile native message streams for the US engine."""

import math
import struct
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, features
from translation_batches import BUTTON

REF = Path(__file__).resolve().parents[2] / "majora-references"
FONTS = {
    "vazirmatn": REF / "vazirmatn/fonts/ttf/Vazirmatn-SemiBold.ttf",
    "arad": REF / "Arad/Fonts/Main_Fonts/Static_TTF/Arad-SemiBold.ttf",
}
RTL = {"direction": "rtl", "language": "fa"}


@lru_cache(maxsize=32)
def face(family, size):
    if not features.check_feature("raqm"):
        raise RuntimeError("Pillow with RAQM is required")
    return ImageFont.truetype(FONTS[family], size, layout_engine=ImageFont.Layout.RAQM)


def raster(text, family, size=16):
    # Use a common baseline, including across colour transitions.
    font = face(family, size)
    left, top, right, bottom = font.getbbox(text, anchor="ls", **RTL)
    width = max(1, right - left, math.ceil(font.getlength(text, **RTL)))
    y = min(max(12, -top), 16 - bottom)
    im = Image.new("L", (width, max(16, bottom - top)))
    ImageDraw.Draw(im).text(
        (-left, max(y, -top)), text, font=font, anchor="ls", fill=255, **RTL
    )
    if im.height > 16:
        im = im.resize((im.width, 16), Image.Resampling.LANCZOS)
    return im.point(lambda v: min(255, int(v * 1.17)))


def pack4(values):
    it = iter(values)
    return bytes((a << 4) | b for a, b in zip(it, it, strict=True))


def strips(im):
    width = (im.width + 15) // 16 * 16
    padded = Image.new("L", (width, 16))
    padded.paste(im, (width - im.width, 0))
    for x in range(width - 16, -1, -16):
        tile = padded.crop((x, 0, x + 16, 16))
        yield pack4(v >> 4 for v in tile.tobytes())


def records(raw, codes):
    """Split only at actual control boundaries. Parameters can contain BF or 00."""
    pos = 11
    while pos < len(raw):
        start = pos
        token = raw[pos]
        if token in codes:
            name, fmt = codes[token][:2]
            pos += 1 + sum(2 if c == "h" else 1 for c in fmt)
            yield name, raw[start:pos]
            if token == 0xBF:
                return
        else:
            while pos < len(raw) and raw[pos] not in codes:
                pos += 1
            yield "TEXT", raw[start:pos]
    raise ValueError("Missing END")


class Compiler:
    def __init__(self, family, decoder):
        self.family = family
        self.decoder = decoder
        self.buttons = {v: k for k, v in decoder.extraction_charmap.items()}
        self.tiles = {}

    def add(self, x, tile):
        idx = self.tiles.setdefault(tile, len(self.tiles))
        if not 32 <= x <= 275 or idx > 0xFFFF:
            raise ValueError("Tile position or atlas index out of range")
        self.output.extend(struct.pack(">BBH", 0x80, x - 32, idx))
        self.slots += 1
        self.decoded += 1

    def native(self, data, width, count):
        # A transparent tile sets X before the stock character advance (9px).
        self.x -= width
        self.add(self.x - 9, bytes(128))
        self.output.extend(data)
        self.slots += count
        self.decoded += count

    def text(self, value):
        cursor = 0
        for match in BUTTON.finditer(value):
            self.run(value[cursor : match.start()])
            self.native(bytes([self.buttons[match.group()]]), 14, 1)
            cursor = match.end()
        self.run(value[cursor:])

    def run(self, value):
        if not value:
            return
        im = raster(value, self.family)
        for j, tile in enumerate(strips(im)):
            self.add(self.x - 12 * (j + 1), tile)
        self.x -= math.ceil(im.width * 0.75)
        if self.x < 52:
            raise ValueError(f"Line too long by {52 - self.x}px. Shorten {value!r}")

    def compile(self, raw, translated, narration=False):
        self.output = bytearray(raw[:11])
        self.slots = self.decoded = 0
        right = 232 if narration else 258
        self.x = right
        remaining = iter(translated)
        for name, data in records(raw, self.decoder.control_codes):
            if name == "TEXT":
                self.text(next(remaining))
            elif name == "NAME":
                self.native(data, 79, 8)
            else:
                if data[0] not in {
                    *range(9),
                    0x0A,
                    *range(0x10, 0x20),
                    0xBF,
                    0xC2,
                    0xC3,
                }:
                    raise ValueError(f"Unsupported dynamic field {name}")
                self.output.extend(data)
                self.decoded += data[1] if name == "SHIFT" else len(data)
            if name in {"TWO_CHOICE", "THREE_CHOICE"}:
                # The engine draws the cursor at X=48, left of short answers.
                right = self.x = 91
            if name == "TEXT_SPEED":
                self.decoded += 1
            if self.slots > 120 or self.decoded >= 200:
                raise ValueError("Page exceeds native font or message buffer")
            if name in {
                "NEWLINE",
                "CARRIAGE_RETURN",
                "BOX_BREAK",
                "BOX_BREAK2",
                "BOX_BREAK_DELAYED",
            }:
                self.x = right
            if name.startswith("BOX_BREAK"):
                self.slots = self.decoded = 0
                right = self.x = 232 if narration else 258
        if next(remaining, None) is not None or len(self.output) > 1280:
            raise ValueError("Invalid fragment count or message exceeds 1280 bytes")
        return bytes(self.output).ljust((len(self.output) + 3) & ~3, b"\0")
