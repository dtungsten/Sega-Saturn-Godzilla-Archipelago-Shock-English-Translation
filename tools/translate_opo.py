#!/usr/bin/env python3
"""
translate_opo.py -- render English mission-name text into the OPO.BIN
mission-name sprites (height-24, grayscale RAMP, index 1=white, index 0=transparent).

Each sprite keeps its ORIGINAL width AND must re-encode into its ORIGINAL RLE
span (English is less compressible than the kanji). We render at the tallest
height that still fits the span, condensing horizontally to fit the width.
"""
import os, json, sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opo_tool import rle_decode, rle_encode_dp

FONT = '/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf'
OUTDIR = 'opo_en'
OPO = 'OPO.BIN'
os.makedirs(OUTDIR, exist_ok=True)

NAMES = {
    0x0103f0: ('HARUMI', 40, 24),
    0x0105ec: ('OSAKA', 40, 24),
    0x010798: ('HARUMI WHARF', 80, 24),
    0x010b8c: ('HIROSHIMA', 40, 24),
    0x010d1c: ('KUMAMOTO', 40, 24),
    0x010eec: ('SAPPORO', 40, 24),
    0x0110f4: ('NAGOYA', 64, 24),
    0x0112ec: ('KYOTO', 40, 24),
    0x0114dc: ('IMPERIAL PALACE', 40, 24),
    0x011690: ('YOKOHAMA', 40, 24),
    0x0118c8: ('AOMORI', 40, 24),
    0x017810: ('IKIGAOKA', 64, 24),
    0x017a24: ('MUGEN BRIDGE', 80, 24),
    0x017d84: ('KAMINARI PLAIN', 120, 24),
    0x018114: ('MESH PIER', 80, 24),
    0x0184ec: ('KASUMI STRAIT', 104, 24),
    0x018908: ('SAPPORO', 40, 24),
    0x018b34: ('ROKKASHO VILLAGE', 80, 24),
    0x018e68: ('KYOTO', 40, 24),
    0x019054: ('TOKYO', 40, 24),
}

def render_at(name, w, h, target_h):
    f = ImageFont.truetype(FONT, target_h)
    bbox = f.getbbox(name)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tmp = Image.new('L', (tw + 4, th + 4), 0)
    ImageDraw.Draw(tmp).text((2 - bbox[0], 2 - bbox[1]), name, fill=1, font=f)
    ink = tmp.getbbox()
    tmp = tmp.crop(ink)
    if tmp.width > w:
        tmp = tmp.resize((w, tmp.height), Image.LANCZOS)
    out = Image.new('L', (w, h), 0)
    px = tmp.load(); op = out.load()
    ox = (w - tmp.width) // 2
    oy = (h - tmp.height) // 2
    for yy in range(tmp.height):
        for xx in range(tmp.width):
            if px[xx, yy] > 0.5:
                op[ox + xx, oy + yy] = 1
    return out

def main():
    d = open(OPO, 'rb').read()
    manifest = []
    for off, (name, w, h) in NAMES.items():
        data, L, endi = rle_decode(d, off)
        span = endi - off
        chosen = None
        for th in range(14, 5, -1):
            img = render_at(name, w, h, th)
            enc = rle_encode_dp(bytes(img.getdata()))
            if len(enc) + 4 <= span:
                chosen = (th, img, len(enc) + 4)
                break
        if chosen is None:
            th, img = 6, render_at(name, w, h, 6)
            chosen = (th, img, len(rle_encode_dp(bytes(img.getdata()))) + 4)
        th, img, enc_len = chosen
        p = Image.frombytes('P', img.size, bytes(img.getdata()))
        RAMP = {1: 248, 255: 0}
        pal = []
        for k in range(256):
            g = RAMP.get(k, 0 if k == 0 else k)
            pal += [g, g, g]
        p.putpalette(pal)
        fn = os.path.join(OUTDIR, '%s_%06x.png' % (name.replace(' ', '_'), off))
        p.save(fn)
        manifest.append({'offset': '0x%06x' % off, 'name': name, 'file': fn,
                         'w': w, 'h': h, 'height': th, 'enc': enc_len, 'span': span})
        print('%-16s h=%-2d enc=%-4d span=%-4d %s' % (name, th, enc_len, span,
              'OK' if enc_len <= span else 'OVER'))
    json.dump(manifest, open(os.path.join(OUTDIR, 'manifest.json'), 'w'), indent=1)
    print('rendered %d english sprites -> %s/' % (len(manifest), OUTDIR))

if __name__ == '__main__':
    main()
