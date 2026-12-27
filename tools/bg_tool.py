#!/usr/bin/env python3
"""
bg_tool.py - extract / insert the 320x224 tilemap backgrounds (OP.BIN and the
BG/STBK family) of Godzilla: Archipelago Shock.

This is the background counterpart to opo_tool.py. OP.BIN is the "Strategy
Meeting" screen and is the one background that carries text; the same format
covers the other BG*.BIN / STBK.BIN screens.

Format (verified against OP.BIN and BG01):
  0x000  256-entry RGB555 big-endian palette (512 bytes)
  0x200  tilemap: 14 rows x 20 cols of u16 BE, row stride 64 bytes
         (20 used entries + 12 zero slots). entry = 2*(tile_index + 1)
  0x0B00 local tile pool: 256-byte 16x16 tiles (four 8x8 sub-blocks in
         raster order TL,TR,BL,BR), 8bpp palette indices.

Tile index resolution (unified rule):
  ti <  pool_count        -> local pool tile ti
  ti >= 512               -> local pool tile (ti - 512), HORIZONTALLY FLIPPED

Usage:
  python3 bg_tool.py extract OP.BIN OP.png
  python3 bg_tool.py insert  OP.BIN edited.png OP_new.BIN
"""
import sys
import struct
from PIL import Image

PAL_OFF = 0
TBL_OFF = 0x200
POOL_OFF = 0xB00
ROWS, COLS, ROWSTRIDE = 14, 20, 64
W, H = 320, 224
MIRROR_BASE = 512


def rgb555(v):
    return ((v & 0x1F) << 3, ((v >> 5) & 0x1F) << 3, ((v >> 10) & 0x1F) << 3)


def hmirror(tb):
    """Horizontally flip a 16x16 tile stored as four 8x8 sub-blocks."""
    out = bytearray(256)

    def sub(si):
        return tb[si * 64:si * 64 + 64]

    TL, TR, BL, BR = sub(0), sub(1), sub(2), sub(3)

    def hflip(s):
        r = bytearray(64)
        for v in range(8):
            for u in range(8):
                r[v * 8 + u] = s[v * 8 + (7 - u)]
        return r

    out[0:64] = hflip(TR)
    out[64:128] = hflip(TL)
    out[128:192] = hflip(BR)
    out[192:256] = hflip(BL)
    return bytes(out)


def extract(infile, outfile):
    d = open(infile, "rb").read()
    pal = [rgb555(struct.unpack_from(">H", d, PAL_OFF + i * 2)[0]) for i in range(256)]
    bm = d[POOL_OFF:]
    nt = len(bm) // 256
    img = Image.new("RGB", (W, H), (0, 0, 0))
    miss = []
    for r in range(ROWS):
        for c in range(COLS):
            ti = struct.unpack_from(">H", d, TBL_OFF + r * ROWSTRIDE + c * 2)[0] // 2 - 1
            if 0 <= ti < nt:
                tile = bm[ti * 256:ti * 256 + 256]
            elif 0 <= ti - MIRROR_BASE < nt:
                tile = hmirror(bm[(ti - MIRROR_BASE) * 256:(ti - MIRROR_BASE) * 256 + 256])
            else:
                miss.append((r * COLS + c, ti))
                continue
            for v in range(16):
                for u in range(16):
                    blk = (v // 8) * 2 + (u // 8)
                    o = blk * 64 + (v % 8) * 8 + (u % 8)
                    img.putpixel((c * 16 + u, r * 16 + v), pal[tile[o]])
    img.save(outfile)
    print(f"{infile} -> {outfile}  local_tiles={nt}  misses={miss}")


def insert(infile, pngfile, outfile):
    d = bytearray(open(infile, "rb").read())
    pal = [rgb555(struct.unpack_from(">H", d, PAL_OFF + i * 2)[0]) for i in range(256)]
    palmap = {}
    for i, c in enumerate(pal):
        palmap.setdefault(c, i)

    img = Image.open(pngfile).convert("RGB")
    if img.size != (W, H):
        print(f"WARNING: PNG {img.size} != {(W, H)}, resizing")
        img = img.resize((W, H), Image.NEAREST)
    px = img.load()

    # quantize to the palette
    idx = [[0] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            c = px[x, y]
            if c in palmap:
                idx[y][x] = palmap[c]
            else:
                best = 0
                bd = 1 << 30
                for i, pc in enumerate(pal):
                    dd = (c[0] - pc[0]) ** 2 + (c[1] - pc[1]) ** 2 + (c[2] - pc[2]) ** 2
                    if dd < bd:
                        bd = dd
                        best = i
                idx[y][x] = best

    def make_tile(cx, cy):
        tb = bytearray(256)
        for v in range(16):
            for u in range(16):
                blk = (v // 8) * 2 + (u // 8)
                o = blk * 64 + (v % 8) * 8 + (u % 8)
                tb[o] = idx[cy * 16 + v][cx * 16 + u]
        return bytes(tb)

    alltiles = [make_tile(c, r) for r in range(ROWS) for c in range(COLS)]

    pool = []
    exact = {}
    entries = []
    for tb in alltiles:
        if tb in exact:
            entries.append(exact[tb])
            continue
        mt = hmirror(tb)
        if mt in exact:
            entries.append(MIRROR_BASE + exact[mt])
            continue
        ti = len(pool)
        pool.append(tb)
        exact[tb] = ti
        entries.append(ti)

    capacity = (len(d) - POOL_OFF) // 256
    print(f"unique tiles after mirror dedupe: {len(pool)}  capacity: {capacity}")
    if len(pool) > capacity:
        print(f"ERROR: pool overflow by {len(pool) - capacity} tiles; cannot fit in the file")
        return 2

    out = bytearray(d)
    for r in range(ROWS):
        for c in range(COLS):
            e = entries[r * COLS + c]
            struct.pack_into(">H", out, TBL_OFF + r * ROWSTRIDE + c * 2, 2 * (e + 1))
    for i, tb in enumerate(pool):
        out[POOL_OFF + i * 256:POOL_OFF + i * 256 + 256] = tb
    for i in range(len(pool), capacity):
        out[POOL_OFF + i * 256:POOL_OFF + i * 256 + 256] = bytes(256)
    open(outfile, "wb").write(bytes(out))
    print(f"wrote {outfile} ({len(out)} bytes)")
    return 0


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 1
    cmd = sys.argv[1]
    if cmd == "extract":
        extract(sys.argv[2], sys.argv[3])
    elif cmd == "insert":
        if len(sys.argv) < 5:
            print(__doc__)
            return 1
        return insert(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
