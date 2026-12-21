"""Compare the Arad 08 and 09 layout of each affected line. Only export metrics."""

import json
import math
import struct
import sys
from pathlib import Path

from check_cycle import CODE, load_cart
from extract_messages import PROJECT, VERSION
from hub import fit_lines
from PIL import Image, ImageDraw
from rtl import FIELDS, Compiler


class Review(Compiler):
    localize_fields = True

    def add(self, x, tile):
        super().add(x, tile)
        raw = bytes(v * 17 for byte in tile for v in (byte >> 4, byte & 15))
        im = Image.frombytes("L", (16, 16), raw).resize(
            (12, 12), Image.Resampling.LANCZOS
        )
        self.picture.paste("white", (x, 2, x + 12, 14), im)

    def layout(self, line, right, left, choice, centered=False):
        self.picture = Image.new("RGB", (320, 16), "#122437")
        width = sum(math.ceil(im.width * 0.75) for kind, im in line if kind == "ink")
        room = right - left - sum(FIELDS.get(k, (0, 0))[0] for k, _ in line)
        n = len(self.adjustments)
        super().layout(line, right, left, choice, centered)
        used = self.adjustments[-1][1] if len(self.adjustments) > n else width
        self.samples.append((width, room, used, self.picture))

    def inspect(self, raw, fragments, mid):
        self.samples = []
        self.compile(raw, fragments, 0x1F52 <= mid <= 0x1F56)
        return self.samples


def review(out):
    out.mkdir(exist_ok=True, parents=True)
    cart = load_cart(PROJECT / "private/redux.z64")
    from text import msgdis
    from version import version_config

    bank = cart.segment(29)
    code = cart.segment(31)
    table = (
        version_config.load_version_config(VERSION).variables["sMessageTableNES"] - CODE
    )
    source = dict(
        json.loads((PROJECT / "private/06/run1/merged.json").read_text())["messages"]
    )
    edits = source.copy()
    fit_lines(edits)
    a, b = [Review("arad", msgdis.MessageDecoderNES()) for _ in range(2)]
    b.wide_lines = True
    rows = []
    for j in range(4587):
        mid, lo, hi = struct.unpack_from(">H2xI4xI", code, table + j * 8)
        key = f"0x{mid:04X}"
        if key not in source:
            continue
        raw = bank[lo & 0xFFFFFF : hi & 0xFFFFFF]
        old = a.inspect(raw, source[key], mid)
        if all(w <= r for w, r, *_ in old) and source[key] == edits[key]:
            continue
        new = b.inspect(raw, edits[key], mid)
        for n, ((w, r, u, before), (w2, r2, u2, after)) in enumerate(
            zip(old, new, strict=True), 1
        ):
            if w <= r:
                assert w2 == u2, (key, n)
                continue
            rows.append(
                (key, n, round(100 * u / w, 1), round(100 * u2 / w2, 1), before, after)
            )
    metrics = [row[:4] for row in rows]
    (out / "widths.json").write_text(json.dumps(metrics, indent=1))
    print(
        len({r[0] for r in rows}),
        len(rows),
        min(r[3] for r in rows),
        sum(r[3] < 100 for r in rows),
    )
    print([r[:4] for r in rows if r[3] < 90])
    sheet = Image.new("RGB", (2 * 724, 24 * ((len(rows) + 1) // 2)), "#122437")
    draw = ImageDraw.Draw(sheet)
    for i, (key, n, x, y, left, right) in enumerate(rows):
        xx = (i % 2) * 724
        yy = (i // 2) * 24
        draw.text((xx + 3, yy + 4), f"{key[2:]} {x:.0f}>{y:.0f}", fill="#89dbe0")
        sheet.paste(left, (xx + 78, yy + 4))
        sheet.paste(right, (xx + 398, yy + 4))
        draw.line((xx, yy, xx + 723, yy), fill="#1b344b")
    sheet.save(out / "fit.png")


if __name__ == "__main__":
    review(Path(sys.argv[1]))
