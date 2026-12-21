"""Build and link resident US Redux extra settings, clock picker and title art."""

import hashlib
import re
import struct
import subprocess
import sys

from extract_messages import MM_SOURCE, PROJECT
from native_ui import button, encode, label
from PIL import Image
from player_names import FILE_VRAM, apply_words, jal
from rtl import raster

ORIGIN = 0x8074A000
PATCH = PROJECT / "patch"


def artwork(cart, family):
    src = cart.segment(cart.names.index("title_static"))[0x277B0:0x27FB0]
    bezel = b"".join(
        src[i : i + 64] + src[i + 32 : i + 96] + src[i + 64 : i + 128]
        for i in range(0, len(src), 128)
    )
    blank = button(bezel, Image.new("L", (96, 16)))
    caption = button(bezel, label("قابلیت‌های مازاد", family, 96, 16, 3))
    # PRESS START has two five-cell groups with a gap, 7px advance at 0.63 scale.
    title = bytearray()
    for s in ("بزن", "استارت"):
        ink = raster(s, family)
        mask = Image.new("L", (55, 16))
        mask.paste(ink, ((55 - ink.width if s == "بزن" else 0), 0))
        for i in range(5):
            cell = Image.new("L", (16, 16))
            cell.paste(mask.crop((11 * i, 0, 11 * i + 11, 16)))
            title.extend(encode(cell, "i4"))
    rows = {"startLabel": title, "bevel": blank, "caption": caption}
    for key, text, w in [
        ("clockText", "انتخاب ساعت", 96),
        ("flashText", "کاهش فلاش", 96),
        ("onText", "روشن", 48),
        ("offText", "خاموش", 48),
        ("earlier", "›", 16),
        ("later", "‹", 16),
    ]:
        rows[key] = encode(label(text, family, w, 16, 1), "i4")
    # Shape the entire numeral so the bidi algorithm keeps the colon between
    # the hour and the minutes. A 48-pixel I4 row occupies three TMEM words.
    digits = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    rows["hours"] = b"".join(
        encode(label(f"{hour:02d}:00".translate(digits), family, 48, 16, 1), "i4")
        for hour in range(24)
    )
    return rows


def box_art(family):
    def texture(text, width):
        return encode(label(text, family, width, 16, 1), "i4")

    def clock_digit(text):
        mask = label(text, family, 16, 16, 1)
        if text != ":":
            left, _, right, _ = mask.getbbox()
            if right - left > 7:
                narrow = mask.crop((left, 0, right, 16)).resize(
                    (7, 16), Image.Resampling.LANCZOS
                )
                mask = Image.new("L", (16, 16))
                mask.paste(narrow, (4, 0))
        return encode(mask, "i4")

    names = (
        "جان نامحدود",
        "شارژ جادو",
        "حفظ روپی",
        "حفظ تیر",
        "بمب و بمبچو",
        "چوب و گردو",
        "ساعت ۲۴ ساعته",
        "جای جهت‌نما",
        "قطع هشدار جان",
        "کاهش فلاش",
        "انتخاب ساعت",
    )
    return {
        "boxRows": b"".join(texture(text, 112) for text in names),
        "cheatTitle": texture("چیت‌باکس", 96),
        "toolsTitle": texture("ابزار بازی", 96),
        "rightSide": texture("راست", 48),
        "leftSide": texture("چپ", 48),
        "hidden": texture("پنهان", 48),
        "boxKeys": texture("تغییر A    صفحه Z    پاک‌کردن R    خروج B", 192),
        "clockDigits": b"".join(clock_digit(d) for d in "۰۱۲۳۴۵۶۷۸۹:"),
    }


def compile_hub(cart, family, scratch, cheats=False):
    data = artwork(cart, family)
    origin = 0x80744000 if cheats else ORIGIN
    script = PATCH / "hub.ld"
    if cheats:
        data.update(box_art(family))
        script = scratch / "cheats.ld"
        script.write_text(
            (PATCH / "hub.ld").read_text().replace("0x8074a000", hex(origin))
        )
    header = ""
    for name, buf in data.items():
        dim = {
            "hours": "[24][384]",
            "boxRows": "[11][896]",
            "clockDigits": "[11][128]",
        }.get(name, "[]")
        header += (
            f"static const u8 {name}{dim} __attribute__((aligned(8)))={{"
            + ",".join(map(str, buf))
            + "};\n"
        )
    if cheats:
        from cheat_hooks import dialogue_header

        header += dialogue_header(cart)
    (scratch / "art.h").write_text(header)
    zig = [sys.executable, "-m", "ziglang"]
    subprocess.run(
        zig
        + [
            "cc",
            "-target",
            "mips-freestanding-none",
            "-mcpu=mips2",
            "-mabi=32",
            "-mno-abicalls",
            "-fno-pic",
            "-ffreestanding",
            "-fno-stack-protector",
            "-fno-sanitize=all",
            "-Oz",
            *(["-DCHEATS"] if cheats else []),
            "-D_LANGUAGE_C",
            "-DF3DEX_GBI_2",
            "-I",
            MM_SOURCE / "include",
            "-I",
            scratch,
            "-c",
            PATCH / "hub.c",
            "-o",
            scratch / "hub.o",
        ],
        check=True,
    )
    elf = scratch / "hub.elf"
    subprocess.run(
        zig
        + [
            "ld.lld",
            "-m",
            "elf32btsmip",
            "-T",
            script,
            scratch / "hub.o",
            "-o",
            elf,
        ],
        check=True,
    )
    table = subprocess.check_output(["readelf", "-Ws", elf], text=True)
    syms = {
        k: int(v, 16)
        for v, k in re.findall(
            r"\d+: ([0-9a-f]{8})\s+\d+\s+\w+\s+GLOBAL\s+DEFAULT\s+\d+ (\w+)", table
        )
    }
    table = subprocess.check_output(["readelf", "-WS", elf], text=True)
    addr, off, size = (
        int(x, 16)
        for x in re.search(r"\.hub\s+PROGBITS\s+(\w+)\s+(\w+)\s+(\w+)", table).groups()
    )
    if (
        addr != origin
        or size > 0x80750000 - origin
        or not all(addr <= v < addr + size for v in syms.values())
    ):
        raise ValueError(f"Hub outside reserved memory {addr:x} {size}")
    return elf.read_bytes()[off : off + size], syms


def menu_hook(file, s):
    apply_words(
        file,
        FILE_VRAM,
        [
            (0x80813578, 0x0320F809, jal(s["updateMenu"])),
            (0x8081357C, 0, 0x03202825),
            (0x808135A4, 0x0320F809, jal(s["drawMenu"])),
            (0x808135A8, 0, 0x03202825),
        ],
    )


def install_cheats(code, payload, s):
    from cheat_hooks import apply_hooks

    apply_hooks(code, payload, s)


def install_hub(cart, code, payload, scratch, family, cheats=False):
    blob, s = compile_hub(cart, family, scratch, cheats)
    low = 0x4000 if cheats else 0xA000
    length = 0x10000 - low
    if any(payload[0x18000 : 0x18000 + length]) or any(payload[0x77C0:0x7800]):
        raise ValueError("Hub ROM space in use")
    payload[0x18000 : 0x18000 + len(blob)] = blob
    # Load the new area before tail-calling the original Redux initializer.
    # Keep the Redux C heap, main tables, and existing assembly untouched.
    boot = [
        0x27BDFFE8,
        0xAFBF0014,
        0x3C048074,
        0x34840000 | low,
        0x3C050381,
        0x34A58000,
        jal(0x80080C90),
        0x34060000 | length if cheats else 0x24066000,
        0x8FBF0014,
        0x081D4000,
        0x27BD0018,
    ]
    struct.pack_into(">11I", payload, 0x77C0, *boot)
    base = 0x800A5AC0
    apply_words(
        code,
        base,
        [
            (0x801748C8, 0x0C1D4000, jal(0x807577C0)),
            (0x80174C4C, 0x3C188075, 0x3C188074),
            (0x80174C50, 0x37180000, 0x37180000 | low),
            (0x800FB308, 0x0C03EBDD, jal(s["lightning"])),
            (0x80168B14, 0x0C03F111, jal(s["fill"])),
            (0x80167F98, 0x0C0559D6, jal(s["songDraw"])),
            (0x801576B4, 0x0C051D89, jal(s["songInput"])),
        ],
    )

    def block(a, b, digest, words):
        if hashlib.sha256(code[a - base : b - base]).hexdigest() != digest:
            raise ValueError("Unexpected Song of Double Time instructions")
        code[a - base : b - base] = struct.pack(
            ">" + str(len(words)) + "I", *words
        ).ljust(b - a, b"\0")

    # Retain the scene restriction branch, then join at the original return path.
    block(
        0x80157F58,
        0x80158074,
        "ed0202c956770df841fc25376c0a38b01fef19259de65cdf3fcd184a6839d160",
        [jal(s["startSong"]), 0x02002025, 0x3C07801C, 0x0805604B, 0x24E76A7C],
    )
    block(
        0x801576D0,
        0x8015770C,
        "470d16192c3da7c5f1862f1db63da13bb2898e16cdcac8c881f8f6cb637cea52",
        [
            jal(s["applyHour"]),
            0,
            0x3C06801F,
            0x24C6F670,
            0x3C010001,
            0x00300821,
            0x240E001A,
            0xA42E6932,
        ],
    )
    idx = cart.names.index("ovl_En_Test6")
    six = cart.segment(idx)
    # Night destinations stay in the same cycle. A 06:00 boundary still
    # runs the normal dawn transition; don't mark earlier hours as a new day.
    apply_words(
        six,
        0x80A90730,
        [
            (0x80A92F00, 0x0041082A, 0x24010001),
            (0x80A92F08, 0x28414000, 0x24010000),
            (0x80A930F4, 0x34018001, 0x34014000),
            (0x80A930FC, 0x0101082A, 0x01010826),
            (0x80A93100, 0x54200060, 0x50200060),
        ],
    )
    cart.replace(idx, six)
    idx = cart.names.index("ovl_En_Mag")
    mag = cart.segment(idx)
    if mag[0x3654:0x365E] != bytes.fromhex("191b0e1c1c1c1d0a1b1d"):
        raise ValueError("Unexpected PRESS START font indices")
    mag[0x3654:0x365E] = bytes(range(10))
    apply_words(mag, 0x8096B310, [(0x8096B52C, 0x0C03D401, jal(s["title"]))])
    cart.replace(idx, mag)
    if cheats:
        install_cheats(code, payload, s)
    return s


def fit_lines(messages, revision="09"):
    import json

    fixes = json.loads((PROJECT / f"translations/fit{revision}.json").read_text())
    for mid, changes in fixes.items():
        texts = list(messages[mid])
        for old, new in changes:
            if texts.count(old) != 1:
                raise ValueError(f"Stale layout edit for {mid} {old!r}")
            texts[texts.index(old)] = new
        messages[mid] = texts
