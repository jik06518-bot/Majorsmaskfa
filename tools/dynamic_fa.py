"""Localize text generated outside of the US message bank."""

import hashlib
import struct
import subprocess

from PIL import Image
from extract_messages import PROJECT
from player_names import apply_words
from rtl import raster, strips

DESTINATIONS = (
    "کرانهٔ خلیج بزرگ",
    "دماغهٔ آبزادان",
    "سپیدکوه",
    "روستای کوهستان",
    "شهر ساعت",
    "راه شیری",
    "مرداب‌بیشه",
    "مرداب جنوبی",
    "درهٔ خاموشان",
    "برج سنگی",
    "ورودی",
)
WARP = 0x80159300
END = 0x80159404


def warp_art(family):
    result = bytearray()
    for name in DESTINATIONS:
        word = raster(name, family)
        if word.width > 144:
            word = word.resize((144, 16), Image.Resampling.LANCZOS)
        canvas = Image.new("L", (144, 16))
        canvas.paste(word, ((144 - word.width) // 2, 0))
        result.extend(b"".join(reversed(list(strips(canvas)))))
    return bytes(result)


def install_fields(code, base, address, scratch, armips):
    # The compiler places the Persian unit to the left of the native digits.
    # Return the final digit index instead of appending an English suffix.
    words = []
    for pos, old in (
        (0x80158C04, (0x27BDFFB0, 0xAFB70034, 0xAFB40028, 0x3C14801F)),
        (0x80158D98, (0x27BDFFC8, 0xAFB40030, 0xAFB3002C, 0x00809825)),
        (0x80158A24, (0x27BDFFC0, 0xAFB40028, 0xAFB20020, 0x00809025)),
    ):
        new = (0x84A80000, 0x2508FFFF, 0x03E00008, 0xA4A80000)
        words.extend(
            (pos + 4 * i, a, b) for i, (a, b) in enumerate(zip(old, new, strict=True))
        )
    # Hours are expanded inline. Pass the last digit to the common increment.
    words.extend(
        [
            (0x8015D694, 0x87B900DA, 0x87AA00DA),
            (0x8015D698, 0x240D0020, 0x080579BA),
            (0x8015D69C, 0x02802025, 0x254AFFFF),
        ]
    )
    apply_words(code, base, words)
    original = code[WARP - base : END - base]
    if (
        hashlib.sha256(original).hexdigest()
        != "ecb6919aa048aba0d37a6cc4a07279f6c3cc5334615cef662e204040b57eda85"
    ):
        raise ValueError("Unexpected warp decoder")
    subprocess.run([armips, PROJECT / "patch/warp.asm"], cwd=scratch, check=True)
    hook = (scratch / "warp.bin").read_bytes()
    marker = bytes.fromhex("3c05fade34a5cafe")
    if len(hook) > len(original) or hook.count(marker) != 1:
        raise ValueError("Unexpected warp hook")
    hook = hook.replace(
        marker,
        struct.pack(
            ">II", 0x3C050000 | (address >> 16), 0x34A50000 | (address & 65535)
        ),
    )
    code[WARP - base : END - base] = hook.ljust(len(original), b"\0")
