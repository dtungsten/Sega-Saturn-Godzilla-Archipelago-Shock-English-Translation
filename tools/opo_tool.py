#!/usr/bin/env python3
"""
opo_tool.py -- general extractor / re-inserter for OPO.BIN
(Godzilla: Archipelago Shock, Sega Saturn).

OPO.BIN is a container of RLE-compressed 8bpp indexed images plus 256-entry
RGB555 palettes. This tool decodes every image stream to an editable PNG and
splices an edited PNG back in, so translators / font designers can redo the
art without touching the rest of the file.

Stream format (confirmed by disassembly of the decompressor at GAM.BIN
0x06027320):
    header: 00 00 LL LL  (16-bit big-endian decoded length; if the high bit
            of the first 16-bit word is set, an extra 32-bit length follows)
    tokens: C < 0x80  -> run of (C+2) copies of the next byte
            C >= 0x80 -> literal run of (256-C) bytes

Usage:
    python3 opo_tool.py list   OPO.BIN
    python3 opo_tool.py extract OPO.BIN outdir
    python3 opo_tool.py insert  OPO.BIN edited.png out.BIN --offset 0x103f0
"""
import sys, os, json, argparse
from PIL import Image

# Grayscale ramp used by the text/banner sprites (index -> gray 0..248).
# Index 0 is the transparent colorkey; 255 is black.
RAMP = {1:248,2:240,3:232,4:232,5:224,6:216,7:208,8:200,9:200,10:208,11:200,
        12:192,13:200,14:192,15:200,16:192,17:192,18:184,19:184,20:176,
        21:184,22:184,23:176,24:176,25:184,26:176,27:176,28:168,29:168,
        30:168,31:160,32:168,33:168,34:160,35:160,36:160,37:160,38:152,
        39:152,40:144,42:144,43:144,44:144,45:136,46:128,47:136,48:128,
        49:120,50:112,51:112,52:104,53:96,54:96,55:88,56:88,57:88,58:80,
        59:80,60:72,61:80,62:72,63:64,64:64,65:64,66:56,67:56,68:48,69:48,
        70:48,71:40,72:32,73:24,74:16,75:8,255:0}

# Container layout: (palette_offset, region_end). A stream belongs to the
# palette of the last palette block at or before its offset.
PALETTE_BLOCKS = [0x0000, 0x12b4, 0x46ec]

# Known image dimensions, keyed by stream offset.
#   kind 'text'  -> render with the grayscale RAMP (index 0 transparent)
#   kind 'color' -> render with the region's RGB555 palette
# Authoritative dimensions, read from the OPO sprite table in GAM.BIN
# (records at 0x301b8..0x30518: u32 offset, u32 0x01000000, u32 (w<<16)|h).
# Every entry's w*h equals its decoded stream length.
DIMS = {
    0x000200: (304, 32, 'text'),
    0x000b40: (304, 32, 'text'),
    0x0014b4: (32, 32, 'color'),
    0x00175c: (32, 32, 'color'),
    0x001a10: (32, 32, 'color'),
    0x001cbc: (32, 32, 'color'),
    0x001f5c: (32, 32, 'color'),
    0x002234: (32, 32, 'color'),
    0x002524: (32, 32, 'color'),
    0x0027b4: (32, 32, 'color'),
    0x002a70: (32, 32, 'color'),
    0x002d6c: (32, 32, 'color'),
    0x003054: (32, 32, 'color'),
    0x003308: (32, 33, 'color'),
    0x003654: (32, 32, 'color'),
    0x003910: (32, 32, 'color'),
    0x003bcc: (32, 32, 'color'),
    0x003e4c: (32, 32, 'color'),
    0x00411c: (32, 32, 'color'),
    0x004408: (32, 32, 'color'),
    0x0048ec: (80, 80, 'color'),
    0x005798: (80, 80, 'color'),
    0x006644: (80, 80, 'color'),
    0x0074f0: (144, 104, 'color'),
    0x009458: (72, 40, 'color'),
    0x0099a8: (144, 80, 'color'),
    0x00b030: (144, 88, 'color'),
    0x00c94c: (144, 96, 'color'),
    0x00e8e0: (88, 176, 'color'),
    0x0100f8: (48, 16, 'color'),
    0x010274: (48, 16, 'color'),
    0x0103f0: (40, 24, 'text'),
    0x0105ec: (40, 24, 'text'),
    0x010798: (80, 24, 'text'),
    0x010b8c: (40, 24, 'text'),
    0x010d1c: (40, 24, 'text'),
    0x010eec: (40, 24, 'text'),
    0x0110f4: (64, 24, 'text'),
    0x0112ec: (40, 24, 'text'),
    0x0114dc: (40, 24, 'text'),
    0x011690: (40, 24, 'text'),
    0x0118c8: (40, 24, 'text'),
    0x011a98: (96, 136, 'color'),
    0x013100: (144, 88, 'color'),
    0x014bfc: (48, 144, 'color'),
    0x01622c: (136, 80, 'color'),
    0x017810: (64, 24, 'text'),
    0x017a24: (64, 24, 'text'),
    0x017d84: (120, 24, 'text'),
    0x018114: (80, 24, 'text'),
    0x0184ec: (104, 24, 'text'),
    0x018908: (40, 24, 'text'),
    0x018b34: (80, 24, 'text'),
    0x018e68: (40, 24, 'text'),
    0x019054: (40, 24, 'text'),
}

# Mission-name sprites (height-24 text). width = decoded_length / 24.
MISSION_NAMES = {
    0x0103f0: 'Harumi', 0x0105ec: 'Osaka', 0x010798: 'HarumiWharf',
    0x010b8c: 'Hiroshima', 0x010d1c: 'Kumamoto', 0x010eec: 'Sapporo',
    0x0110f4: 'Nagoya', 0x0112ec: 'Kyoto', 0x0114dc: 'Kokyo',
    0x011690: 'Yokohama', 0x0118c8: 'Aomori', 0x017810: 'Ikigaoka',
    0x017a24: 'MugenMachine', 0x017d84: 'KaminariPlain', 0x018114: 'MeshPier',
    0x0184ec: 'KasumiStrait', 0x018908: 'Sapporo2', 0x018b34: 'RokkashoVillage',
    0x018e68: 'Kyoto2', 0x019054: 'Tokyo',
}


def rle_decode(src, off):
    i = off
    h = (src[i] << 8) | src[i+1]; i += 2
    if h & 8:
        L = (src[i] << 24) | (src[i+1] << 16) | (src[i+2] << 8) | src[i+3]; i += 4
    else:
        L = (src[i] << 8) | src[i+1]; i += 2
    out = bytearray()
    while len(out) < L:
        c = src[i]; i += 1
        if c < 0x80:
            run = c + 2; b = src[i]; i += 1
            out += bytes([b]) * run
        else:
            run = 256 - c
            out += src[i:i+run]; i += run
    return bytes(out), L, i


def rle_encode_dp(data):
    """DP-optimal RLE encode (same token format as the game)."""
    n = len(data)
    INF = float('inf')
    dp = [INF] * (n + 1)
    choice = [None] * (n + 1)
    dp[n] = 0
    for i in range(n - 1, -1, -1):
        maxl = min(128, n - i)
        for l in range(1, maxl + 1):
            c = 1 + l + dp[i + l]
            if c < dp[i]:
                dp[i] = c; choice[i] = ('lit', l)
        j = i
        while j < n and data[j] == data[i]:
            j += 1
        runlen = j - i
        for r in range(2, min(runlen, 129) + 1):
            c = 2 + dp[i + r]
            if c < dp[i]:
                dp[i] = c; choice[i] = ('run', r)
    out = bytearray()
    i = 0
    while i < n:
        kind, ln = choice[i]
        if kind == 'lit':
            out.append(256 - ln); out += data[i:i+ln]
        else:
            out.append(ln - 2); out.append(data[i])
        i += ln
    return bytes(out)


def find_streams(d):
    """Return list of (offset, decoded_len, end_offset) for every clean stream."""
    streams = []
    i = 0
    while i < len(d) - 4:
        if d[i] == 0 and d[i+1] == 0:
            L = (d[i+2] << 8) | d[i+3]
            if 16 <= L <= 200000:
                try:
                    data, LL, endi = rle_decode(d, i)
                except Exception:
                    data = None
                if data is not None and len(data) == LL and LL == L:
                    streams.append((i, L, endi))
                    i += 2
                    continue
        i += 2
    return streams


def region_palette(off):
    # All color sprites in OPO.BIN use the palette at 0x0 (verified by
    # neighbor-smoothness: palette 0x0 gives ~3.7 vs ~113-120 for the others).
    return PALETTE_BLOCKS[0]


def read_palette(d, pal_off):
    pal = []
    for k in range(256):
        w = d[pal_off + k*2] | (d[pal_off + k*2 + 1] << 8)
        r = (w & 31) << 3; g = ((w >> 5) & 31) << 3; b = ((w >> 10) & 31) << 3
        pal += [r, g, b]
    return pal


def render(data, off, L, d):
    if off in DIMS:
        w, h, kind = DIMS[off]
    elif off in MISSION_NAMES:
        w, h, kind = L // 24, 24, 'text'
    elif L % 24 == 0 and L // 24 >= 16:
        w, h, kind = L // 24, 24, 'text'
    else:
        return None
    if kind == 'text':
        # indexed 'P' image whose pixel VALUE is the raw index; palette is the
        # grayscale ramp so it looks right and edits stay index-exact.
        pal = []
        for k in range(256):
            g = RAMP.get(k, 0 if k == 0 else k)
            pal += [g, g, g]
        img = Image.frombytes('P', (w, h), data[:w*h])
        img.putpalette(pal)
        img.info['transparency'] = 0
        return img, kind
    else:
        pal = read_palette(d, region_palette(off))
        img = Image.frombytes('P', (w, h), data[:w*h])
        img.putpalette(pal)
        img.info['transparency'] = 0
        return img, kind


def cmd_list(args):
    d = open(args.file, 'rb').read()
    streams = find_streams(d)
    print("%-10s %-7s %-11s %-6s %-6s %s" % ("offset", "L", "dims", "kind", "name", "pal"))
    for off, L, endi in streams:
        r = render(rle_decode(d, off)[0], off, L, d)
        if r is None:
            dims = "?"; kind = "?"
        else:
            img, kind = r
            dims = "%dx%d" % img.size
        name = MISSION_NAMES.get(off, "")
        pal = ("0x%x" % region_palette(off)) if kind == 'color' else 'RAMP'
        print("0x%06x  %-7d %-11s %-6s %-6s %s" % (off, L, dims, kind, name, pal))


def cmd_extract(args):
    d = open(args.file, 'rb').read()
    os.makedirs(args.outdir, exist_ok=True)
    streams = find_streams(d)
    manifest = []
    for off, L, endi in streams:
        data = rle_decode(d, off)[0]
        r = render(data, off, L, d)
        if r is None:
            continue
        img, kind = r
        name = MISSION_NAMES.get(off, "")
        fname = "%s_%06x.png" % (name or "img", off)
        img.save(os.path.join(args.outdir, fname))
        manifest.append({"offset": "0x%06x" % off, "file": fname,
                         "w": img.size[0], "h": img.size[1], "kind": kind,
                         "name": name})
    json.dump(manifest, open(os.path.join(args.outdir, "manifest.json"), "w"), indent=1)
    print("extracted %d images -> %s/" % (len(manifest), args.outdir))


def cmd_insert(args):
    d = bytearray(open(args.file, 'rb').read())
    off = int(args.offset, 0)
    data, L, endi = rle_decode(d, off)
    if off in DIMS:
        w, h, kind = DIMS[off]
    elif off in MISSION_NAMES:
        w, h, kind = L // 24, 24, 'text'
    else:
        w, h, kind = L // 24, 24, 'text'
    img = Image.open(args.png)
    if img.size != (w, h):
        print("WARNING: PNG %dx%d, expected %dx%d -- resizing" % (img.size + (w, h)))
        img = img.resize((w, h), Image.NEAREST)
    # convert edited PNG back to index bytes. Both text and color sprites are
    # stored as indexed 'P' PNGs whose pixel value IS the raw index, so a
    # roundtrip is byte-exact. If the editor flattened to RGB, fall back to
    # nearest-palette matching.
    if img.mode == 'P':
        out = bytearray(img.getdata())
    else:
        # flatten: match each pixel to nearest palette entry
        pal = img.convert('P', palette=Image.ADAPTIVE, colors=256)
        out = bytearray(pal.getdata())
    enc = rle_encode_dp(bytes(out))
    full = bytes([0x00, 0x00, (L >> 8) & 0xff, L & 0xff]) + enc
    orig_span = endi - off
    if len(full) > orig_span:
        print("ERROR: re-encoded stream %d bytes > original span %d at 0x%x" %
              (len(full), orig_span, off))
        sys.exit(2)
    d[off:off+len(full)] = full
    for k in range(off + len(full), off + orig_span):
        d[k] = 0x00
    open(args.out, 'wb').write(bytes(d))
    print("wrote %s (spliced %d bytes at 0x%x, span %d)" %
          (args.out, len(full), off, orig_span))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('list'); p.add_argument('file'); p.set_defaults(func=cmd_list)
    p = sub.add_parser('extract'); p.add_argument('file'); p.add_argument('outdir'); p.set_defaults(func=cmd_extract)
    p = sub.add_parser('insert'); p.add_argument('file'); p.add_argument('png')
    p.add_argument('out'); p.add_argument('--offset', required=True); p.set_defaults(func=cmd_insert)
    args = ap.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
