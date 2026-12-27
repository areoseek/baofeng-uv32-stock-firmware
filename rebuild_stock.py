#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Rebuild the stock Baofeng UV-32 Ver0.30 app image from your own radio's dump.

  rebuild_stock.py flash.bin UV25Pro_NRF_401+_V0.23_250522.kdhx uv32-stock-rebuilt.bin

flash.bin is the 128 KB MCU flash read by blowfang's one-page dumper. Loading that dumper costs the first 2 KB of the
app, because the loader erases each page it stores AND the next one. Those 2 KB are Keil start-up and library code, and
Baofeng's public UV-25 Plus V0.23 update holds the same code. This takes it from there, drops the one 40-byte routine
the UV-32 leaves out (0x684), and points every call, handler and literal at the UV-32's own addresses.
It only accepts Ver0.30: the addresses below belong to that build.
"""
import hashlib, struct, sys

BASE, PAGE = 0x08001000, 1024
KEPT_SHA = "bd8e35391ebb90a7e1ceba55bb3456f6bf3ec7290941e21c76599dcf2b573d84"   # app pages 2-98 of Ver0.30
KDHX_SIZE = 105400
OUT_SHA = "5effed18379c734a166c970737acbffc26e2559307ee59068165aef8dbe77170"
CUT, CUT_LEN, END = 0x684, 0x28, 0x828                 # template offsets
STACK, MAIN, SYSTEM_INIT, CTYPE = 0x200059A8, 0x1414C, 0x110F4, 0x17B64
ERRNO = {0x12DB4: 0x12A8C}
HANDLERS = {0x0800C647: 0xB5C2, 0x08009CFD: 0x8E00, 0x0800FD27: 0xE91A, 0x0800CE29: 0xBDE0,
            0x08012341: 0x11018, 0x08003C49: 0x2D28, 0x08012DE1: 0x11850, 0x08012DED: 0x1185C}


def unscramble(wire):
    """a .kdhx holds the pages as sent: all but the first and last two are XORed by the loader's rule"""
    n, out = -(-len(wire) // PAGE), b""
    for i in range(n):
        page = wire[i * PAGE:(i + 1) * PAGE]
        key = {1: b"KDHT", 2: b"RBGI"}.get(i % 3) if 2 <= i < n - 2 else None
        if key:
            page = bytes(c if c in (0, 255, key[j % 4], key[j % 4] ^ 255) else c ^ key[j % 4]
                         for j, c in enumerate(page))
        out += page
    return out


def bl_target(im, o):
    h1, h2 = struct.unpack_from("<HH", im, o)
    if h1 & 0xF800 != 0xF000 or h2 & 0xD000 != 0xD000:
        return None
    s = h1 >> 10 & 1
    i1, i2 = 1 ^ (h2 >> 13 & 1) ^ s, 1 ^ (h2 >> 11 & 1) ^ s
    d = s << 24 | i1 << 23 | i2 << 22 | (h1 & 0x3FF) << 12 | (h2 & 0x7FF) << 1
    return o + 4 + (d - (1 << 25) if s else d)


def bl(o, target):
    d = target - (o + 4)
    s = int(d < 0)
    d &= 0x1FFFFFF
    j1, j2 = 1 ^ (d >> 23 & 1) ^ s, 1 ^ (d >> 22 & 1) ^ s
    return struct.pack("<HH", 0xF000 | s << 10 | d >> 12 & 0x3FF, 0xD000 | j1 << 13 | j2 << 11 | d >> 1 & 0x7FF)


def main(dump, kdhx, out):
    flash, wire = open(dump, "rb").read(), open(kdhx, "rb").read()
    if len(flash) != 0x20000:
        sys.exit("the dump should be 131072 bytes (the whole MCU flash)")
    kept = flash[0x1000 + 2 * PAGE:0x1000 + 99 * PAGE]
    if hashlib.sha256(kept).hexdigest() != KEPT_SHA:
        sys.exit("this dump is not the Ver0.30 this script knows: its addresses would be wrong, nothing written")
    if len(wire) != KDHX_SIZE:
        sys.exit("not the UV-25 Plus V0.23 update file")
    t = unscramble(wire)
    move = lambda o: o if o < CUT else o - CUT_LEN
    new = bytearray(t[:CUT] + t[CUT + CUT_LEN:END])
    o = 0xC0
    while o < END - 2:
        if CUT <= o < CUT + CUT_LEN:
            o = CUT + CUT_LEN
            continue
        g = bl_target(t, o)
        if g is None or not 0 <= g < len(t):
            o += 2
            continue
        if g not in ERRNO and (g >= 0xA24 or CUT <= g < CUT + CUT_LEN):
            sys.exit("unexpected call to %#x in the template" % g)
        new[move(o):move(o) + 4] = bl(move(o), ERRNO.get(g) or move(g))
        o += 4
    put = lambda o, v: struct.pack_into("<I", new, o, v)
    for i in range(1, 48):
        v, = struct.unpack_from("<I", t, 4 * i)
        put(4 * i, BASE + HANDLERS[v] + 1 if v in HANDLERS else v)
    for at in (0, 0xD0, 0x108):
        put(at, STACK)
    put(0xCC, BASE + MAIN + 1)
    put(0x124, BASE + SYSTEM_INIT + 1)
    put(0x184, BASE + CTYPE)
    image = bytes(new) + kept
    got = hashlib.sha256(image).hexdigest()
    if got != OUT_SHA:
        sys.exit("the result is %s, not the expected image: nothing written" % got)
    open(out, "wb").write(image)
    print("wrote %s: %d bytes, sha256 %s" % (out, len(image), got))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
