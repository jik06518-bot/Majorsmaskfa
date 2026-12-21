"""Verify DMA, message controls, text pointers, and atlas references after a build."""

import struct
import sys
from itertools import pairwise
from pathlib import Path

import ipl3checksum
from build_fa import ATLAS, BANK, CODE, STAFF, Cartridge
from extract_messages import MM_SOURCE, PROJECT, REDUX_MD5, VERSION, load_rom
from rtl import records
from verify_base import redux_settings


def verify(image):
    if not __debug__:
        raise RuntimeError("Run without python -O so assertions are active")
    sys.path.insert(0, str(MM_SOURCE / "tools"))
    from buildtools import dmadata
    from text import msgdis
    from version import version_config

    cfg = version_config.load_version_config(VERSION)
    baseline = load_rom(PROJECT / "private/redux.z64", REDUX_MD5)
    cart = Cartridge(baseline, cfg)
    data = image.read_bytes()
    cart.dma = dmadata.read_dmadata(memoryview(data), cfg.dmadata_start)
    cart.image = data
    assert len(data) in (32 << 20, 48 << 20, 64 << 20) and len(cart.dma) in (1547, 1548)
    assert [e.vrom_start for e in cart.dma[-2:]] == [BANK, ATLAS]
    if len(cart.dma) == 1548:
        assert cart.dma[-3].vrom_start == STAFF
    assert tuple(
        ipl3checksum.CICKind.CIC_X105.calculateChecksum(data)
    ) == struct.unpack_from(">II", data, 16)
    assert redux_settings(data) == redux_settings(baseline)
    ranges = sorted(
        (e.rom_start, e.rom_end or e.rom_start + e.vrom_end - e.vrom_start)
        for e in cart.dma
        if e.rom_start != 0xFFFFFFFF
    )
    assert all(b <= c for (a, b), (c, d) in pairwise(ranges))
    assert ranges[-1][-1] <= len(data)
    code = cart.segment(31)
    src = Cartridge(baseline, cfg)
    orig = src.segment(31)
    tiles = len(cart.segment(-1)) // 128
    seen = set()
    for table, start, idx, old, n, decoder in [
        ("sMessageTableNES", 11, -2, 29, 4587, msgdis.MessageDecoderNES()),
        ("sMessageTableCredits", 0, -3, 30, 45, msgdis.MessageDecoderCredits()),
    ]:
        if idx == -3 and len(cart.dma) == 1547:
            idx = old
        bank = cart.segment(idx)
        before = src.segment(old)

        def extract(code, bank, j, table=table):
            k, p, q = struct.unpack_from(
                ">H2xI4xI", code, cfg.variables[table] - CODE + j * 8
            )
            return k, bank[p & 0xFFFFFF : (q & 0xFFFFFF) or len(bank)]

        for j in range(n):
            k, raw = extract(code, bank, j)
            k0, prior = extract(orig, before, j)
            assert k == k0 and raw[:start] == prior[:start] and len(raw) <= 1280
            if raw == prior:
                continue
            expected = [
                v
                for t, v in records(prior, decoder.control_codes, start)
                if t != "TEXT"
            ]
            i = start
            actual = []
            while i < len(raw):
                token = raw[i]
                if 128 <= token <= 131:
                    num = (token - 128) * 65536 + int.from_bytes(
                        raw[i + 2 : i + 4], "big"
                    )
                    assert num < tiles and raw[i + 1] < 244
                    seen.add(num)
                    i += 4
                elif token in decoder.control_codes:
                    t, fmt = decoder.control_codes[token][:2]
                    length = 1 + sum(2 if c == "h" else 1 for c in fmt)
                    actual.append(raw[i : i + length])
                    i += length
                    if t == "END":
                        break
                else:
                    assert token in decoder.extraction_charmap, (hex(k), hex(token))
                    i += 1
            assert actual == expected and all(x == 0 for x in raw[i:]), (
                hex(k),
                actual,
                expected,
            )
        print(table, n, len(bank))
    if len(seen) < tiles:
        from dynamic_fa import warp_art
        from rtl import FONTS

        tail = bytes(cart.segment(-1)[len(seen) * 128 :])
        assert any(tail == warp_art(family) for family in FONTS)
        assert max(seen) < len(seen)
        tiles = len(seen)
    assert len(seen) == tiles
    print("verified all", tiles, "tiles through", max(seen))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify_build.py file.z64")
    verify(Path(sys.argv[1]))
