#!/usr/bin/env python3
"""
glyphrender.py - render KANJI.BIN glyphs as ASCII art so we can read what
character lives at each index and infer the atlas ordering.

KANJI.BIN: 80424 bytes = 4468 glyphs, 12x12 1bpp, 18 bytes/glyph, MSB-first,
row-major (each row = 12 bits packed into 2 bytes, 12 rows = 24 bytes? no:
18 bytes/glyph means rows are packed tightly, 12 rows * 12 bits = 144 bits =
18 bytes exactly). So bit stream is 144 bits, MSB-first, row-major.

Usage:
  python3 glyphrender.py KANJI.BIN <start> <count> [cols]
"""
import sys

PER = 18
W = 12
H = 12

def glyph_bits(data, idx):
    raw = data[idx*PER:(idx+1)*PER]
    bits = []
    for byte in raw:
        for b in range(7, -1, -1):
            bits.append((byte >> b) & 1)
    return bits  # 144 bits

def render_grid(data, start, count, cols):
    total = len(data) // PER
    rows = (count + cols - 1) // cols
    for r in range(rows):
        idxs = [start + r*cols + c for c in range(cols)]
        idxs = [i for i in idxs if i < total][:cols]
        if not idxs:
            break
        # header line of indices
        hdr = '  '.join(f'[{i:4d}]'.ljust(W) for i in idxs)
        print(hdr)
        for y in range(H):
            line = []
            for i in idxs:
                bits = glyph_bits(data, i)
                row = bits[y*W:(y+1)*W]
                line.append(''.join('#' if b else '.' for b in row))
            print('  '.join(line))
        print()

def main():
    path = sys.argv[1]
    start = int(sys.argv[2])
    count = int(sys.argv[3])
    cols = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    with open(path, 'rb') as f:
        data = f.read()
    print(f'{path}: {len(data)} bytes, {len(data)//PER} glyphs')
    print(f'rendering indices {start}..{start+count-1} in {cols} columns\n')
    render_grid(data, start, count, cols)

if __name__ == '__main__':
    main()
