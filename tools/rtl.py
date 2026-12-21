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


@lru_cache(maxsize=4096)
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


def records(raw, codes, start_at=11):
    """Split only at actual control boundaries. Parameters can contain BF or 00."""
    pos = start_at
    while pos < len(raw):
        start = pos
        token = raw[pos]
        if token in codes:
            name, fmt = codes[token][:2]
            pos += 1 + sum(2 if c == "h" else 1 for c in fmt)
            yield name, raw[start:pos]
            if name == "END":
                return
        else:
            while pos < len(raw) and raw[pos] not in codes:
                pos += 1
            yield "TEXT", raw[start:pos]
    raise ValueError("Missing END")


# Upper bounds for text expanded by Message_DecodeNES, in screen pixels and
# buffer entries. Dynamic values remain under the control of the game.
FIELDS = {
    "button": (14, 1),
    "NAME": (84, 8),
    "OWL_WARP": (118, 16),
    "INPUT_BANK": (96, 12),
    "INPUT_DOGGY_RACETRACK_BET": (96, 12),
    "INPUT_BOMBER_CODE": (62, 6),
    "INPUT_LOTTERY_CODE": (38, 4),
    "RUPEES_TOTAL": (80, 12),
    "RUPEES_SELECTED": (76, 11),
    "HELD_ITEM_PRICE": (80, 12),
    "TIMER_MINIGAME_2": (72, 9),
    "TIMER_POSTMAN": (72, 9),
    "TIME_UNTIL_MOON_CRASH": (64, 10),
    "TIME_UNTIL_NEW_DAY": (64, 10),
    "HOURS_UNTIL_MOON_CRASH": (58, 8),
    "BOMBER_CODE": (40, 5),
    "LOTTERY_CODE": (25, 3),
    "LOTTERY_CODE_GUESS": (25, 3),
    "TOKENS": (32, 4),
    "STRAY_FAIRIES": (32, 4),
    "CHEST_FLAGS": (32, 4),
    "POINTS_BOAT_ARCHERY": (32, 4),
    "HS_BOAT_ARCHERY": (32, 4),
    "HS_TOWN_SHOOTING_GALLERY": (32, 4),
    "HS_HORSE_BACK_BALLOON": (32, 4),
    **{
        f"STRAY_FAIRIES_LEFT_{area}": (18, 2)
        for area in ("WOODFALL", "SNOWHEAD", "GREAT_BAY", "STONE_TOWER")
    },
    **{f"SPIDER_HOUSE_MASK_CODE_{i}": (10, 3) for i in range(1, 7)},
    **{f"DEKU_PLAYGROUND_NAME_DAY_{i}": (96, 8) for i in range(1, 4)},
    **{f"HS_DEKU_PLAYGROUND_DAY_{i}": (68, 9) for i in range(1, 4)},
}
BREAKS = {"NEWLINE", "CARRIAGE_RETURN", "BOX_BREAK", "BOX_BREAK2", "BOX_BREAK_DELAYED"}
PASS = {*range(9), 0x0A, *range(0x10, 0x20), 0xBF, 0xC1, 0xC2, 0xC3, 0xD2, 0xE0}


UNITS = {
    "INPUT_BANK": "روپی",
    "INPUT_DOGGY_RACETRACK_BET": "روپی",
    "RUPEES_TOTAL": "روپی",
    "RUPEES_SELECTED": "روپی",
    "HELD_ITEM_PRICE": "روپی",
    "HOURS_UNTIL_MOON_CRASH": "ساعت",
}


@lru_cache(maxsize=8192)
def dialogue(text):
    """Vazirmatn for 12px N64 dialogue. Resample *before* cutting into tiles.

    All fragments, including suffixes in another colour, share the same pen.
    Fit unusually tall marks above/below it separately instead of moving a run.
    """
    font = face("vazirmatn", 30)
    l, t, r, b = font.getbbox(text, anchor="ls", **RTL)
    w = max(1, r - l, math.ceil(font.getlength(text, **RTL)))
    top, bottom = max(26, -t), max(11, b)
    src = Image.new("L", (w, top + bottom))
    ImageDraw.Draw(src).text((-l, top), text, font=font, anchor="ls", fill=255, **RTL)
    width = (w + 1) // 2
    out = Image.new("L", (width, 16))
    for start, end, y, h in [(0, top, 0, 11), (top, top + bottom, 11, 5)]:
        out.paste(
            src.crop((0, start, w, end)).resize((width, h), Image.Resampling.LANCZOS),
            (0, y),
        )
    return out.point(lambda v: min(255, round(v * 1.34)) if v >= 14 else 0)


# Width reserved for the largest value. The resident decoder reclaims slack
# only after the actual player name or number has been expanded.
FLOW = {
    "NAME": (0x16, 94),
    "RUPEES_TOTAL": (0xCE, 64),
    "RUPEES_SELECTED": (0xCD, 56),
    "HELD_ITEM_PRICE": (0xDE, 64),
    "HOURS_UNTIL_MOON_CRASH": (0xE7, 56),
    "STRAY_FAIRIES": (0x0C, 32),
    "TOKENS": (0x0D, 32),
    "CHEST_FLAGS": (0xCB, 32),
    "POINTS_BOAT_ARCHERY": (0xDB, 32),
    "HS_BOAT_ARCHERY": (0x0B, 32),
    "HS_TOWN_SHOOTING_GALLERY": (0xF6, 36),
}


def field_plan(key):
    if key not in UNITS:
        return (0, 0)
    im = dialogue(UNITS[key])
    return ((im.width + 15) // 16, math.ceil(im.width * 0.75) + 3)


class Compiler:
    readable = False

    def ink(self, text):
        return dialogue(text) if self.readable else raster(text, self.family)

    def field_width(self, key):
        if self.readable and key in FLOW:
            return FLOW[key][1]
        return FIELDS.get(key, (0, 0))[0]

    localize_fields = False
    wide_lines = False

    def __init__(self, family, decoder):
        self.family = family
        self.decoder = decoder
        self.buttons = {v: k for k, v in decoder.extraction_charmap.items()}
        self.tiles = {}
        self.adjustments = []

    def add(self, x, tile):
        idx = self.tiles.setdefault(tile, len(self.tiles))
        if not 32 <= x <= 275 or idx >= 1 << 18:
            raise ValueError("Tile position or atlas index out of range")
        self.output.extend(struct.pack(">BBH", 0x80 + (idx >> 16), x - 32, idx & 65535))
        self.slots += 1
        self.decoded += 1

    def parts(self, raw, translated):
        remaining = iter(translated)
        for name, data in records(raw, self.decoder.control_codes):
            if name == "TEXT":
                text = next(remaining, None)
                if text is None:
                    raise ValueError("Missing fragment")
                cursor = 0
                for match in BUTTON.finditer(text):
                    if match.start() > cursor:
                        yield "ink", self.ink(text[cursor : match.start()])
                    yield "button", bytes([self.buttons[match.group()]])
                    cursor = match.end()
                if cursor < len(text):
                    yield "ink", self.ink(text[cursor:])
            else:
                if data[0] not in PASS and name not in FIELDS:
                    raise ValueError(f"Unsupported dynamic field {name}")
                yield name, data
        if next(remaining, None) is not None:
            raise ValueError("Extra fragment")

    def layout(self, line, right, left, choice, centered=False):
        fixed = sum(self.field_width(key) for key, _ in line)
        widths = [math.ceil(im.width * 0.75) for key, im in line if key == "ink"]
        room = right - left - fixed
        total = sum(widths)
        # Borrow only unused outer padding. Keep the choice cursor and
        # item column fixed, and leave a margin inside the 32..288 box.
        if self.wide_lines and right == 258 and not choice and total > room:
            shift = min(12, total - room)
            right += shift
            room += shift
            if left == 52:
                room += 4
        minimum = 0.95 if self.readable else 0.74
        if room < 0 or total * minimum > room:
            raise ValueError(f"Line too long by {total - room}px at normal size")
        if total > room:
            self.adjustments.append((total, room))
            widths = [max(1, math.floor(w * room / total)) for w in widths]
        used = fixed + sum(widths)
        if choice:
            right = left + used  # keep the answer beside the native cursor at X=48
        if centered:
            right = 160 + used // 2
        widths = iter(widths)
        for key, data in line:
            if key == "ink":
                width = next(widths)
                if width * 4 < data.width * 3:
                    data = data.resize((width * 4 // 3, 16), Image.Resampling.LANCZOS)
                for j, tile in enumerate(strips(data)):
                    self.add(right - 12 * (j + 1), tile)
                right -= width
            elif key in FIELDS:
                width, count = self.field_width(key), FIELDS[key][1]
                right -= width
                anchor = right
                if self.localize_fields and key in UNITS:
                    tiles = list(strips(self.ink(UNITS[key])))
                    anchor += (
                        field_plan(key)[1] if self.readable else 12 * len(tiles) + 3
                    )
                    for j, tile in enumerate(tiles):
                        self.add(anchor - 3 - 12 * (j + 1), tile)
                self.add(anchor - 9, bytes(128))
                self.output.extend(data)
                self.slots += count
                self.decoded += count
            else:
                self.output.extend(data)
                self.decoded += data[1] if key == "SHIFT" else len(data)
                if key == "TEXT_SPEED":
                    self.decoded += 1
        if self.slots > 120 or self.decoded >= 200:
            raise ValueError("Page exceeds native font or message buffer")

    def compile(self, raw, translated, narration=False):
        self.output = bytearray(raw[:11])
        self.slots = self.decoded = 0
        choice = False
        line = []
        for name, data in self.parts(raw, translated):
            if name in {"TWO_CHOICE", "THREE_CHOICE"}:
                choice = True
            line.append((name, data))
            if name in BREAKS or name == "END":
                left = 68 if choice else (80 if raw[2] != 0xFE else 52)
                self.layout(line, 232 if narration else 258, left, choice)
                line = []
            if name.startswith("BOX_BREAK"):
                self.slots = self.decoded = 0
                choice = False
        return self.finish()

    def credits(self, raw, translated, decoder):
        self.output = bytearray()
        self.slots = self.decoded = 0
        remaining = iter(translated)
        for name, data in records(raw, decoder.control_codes, start_at=0):
            if name == "TEXT":
                text = next(remaining, None)
                if text is None:
                    raise ValueError("Missing credit fragment")
                self.layout([("ink", self.ink(text))], 288, 32, False, centered=True)
            elif name in {
                "SHIFT",
                "QUICKTEXT_ENABLE",
                "QUICKTEXT_DISABLE",
                "NEWLINE",
                "END",
                "PERSISTENT",
                "FADE2",
            }:
                self.output.extend(data)
                self.decoded += len(data)
            else:
                raise ValueError(f"Unexpected credit command {name}")
        if next(remaining, None) is not None or self.decoded >= 200:
            raise ValueError("Invalid credit length")
        return self.finish()

    def finish(self):
        if len(self.output) > 1280:
            raise ValueError("Message exceeds 1280 bytes")
        return bytes(self.output).ljust((len(self.output) + 3) & ~3, b"\0")
