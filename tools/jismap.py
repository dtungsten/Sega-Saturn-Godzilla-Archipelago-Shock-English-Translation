#!/usr/bin/env python3
"""
jismap.py - build and TEST a font_index -> character map for KANJI.BIN.

Hypothesis: the atlas is JIS X 0208 kuten order, packed with blank slots
where the game reserved unused cells. So: enumerate every valid JIS X 0208
character in kuten order, enumerate the non-blank glyph indices in order,
and zip them. Then test the mapping against known game strings by rendering
the predicted glyph for each character.

Usage:
  python3 jismap.py KANJI.BIN --test 晴海埠頭
  python3 jismap.py KANJI.BIN --dump map.tsv
"""
import sys

PER = 18
W = 12

def ink(raw):
    return sum(bin(b).count('1') for b in raw)

def glyph_bits(data, idx):
    raw = data[idx*PER:(idx+1)*PER]
    bits = []
    for byte in raw:
        for b in range(7, -1, -1):
            bits.append((byte >> b) & 1)
    return bits

def render(data, idx):
    bits = glyph_bits(data, idx)
    out = []
    for y in range(W):
        out.append(''.join('#' if bits[y*W+x] else '.' for x in range(W)))
    return out

def jis_chars():
    """All valid JIS X 0208 chars in kuten order (rows 1-94, cols 1-94)."""
    chars = []
    for row in range(1, 95):
        for col in range(1, 95):
            b1 = (row + 0x20) | 0x80
            b2 = (col + 0x20) | 0x80
            try:
                ch = bytes([b1, b2]).decode('euc_jp')
                if len(ch) == 1:
                    chars.append((row, col, ch))
            except Exception:
                pass
    return chars

def build_map(data):
    total = len(data) // PER
    nonblank = [i for i in range(total) if ink(data[i*PER:(i+1)*PER]) > 0]
    jis = jis_chars()
    # zip: each non-blank glyph consumes the next JIS char
    mapping = {}
    n = min(len(nonblank), len(jis))
    for k in range(n):
        idx = nonblank[k]
        row, col, ch = jis[k]
        mapping[idx] = (row, col, ch)
    return mapping, len(nonblank), len(jis)

def main():
    path = sys.argv[1]
    with open(path, 'rb') as f:
        data = f.read()
    mapping, nb, nj = build_map(data)
    print(f'non-blank glyphs: {nb}, valid JIS chars: {nj}, mapped: {len(mapping)}')

    if '--test' in sys.argv:
        s = sys.argv[sys.argv.index('--test') + 1]
        # invert: char -> index
        inv = {v[2]: k for k, v in mapping.items()}
        for ch in s:
            idx = inv.get(ch)
            if idx is None:
                print(f'  {ch!r}: NOT in map')
                continue
            r, c, _ = mapping[idx]
            print(f'  {ch!r} -> glyph {idx} (JIS {r:02d}-{c:02d})')
            for line in render(data, idx):
                print('      ' + line)
            print()

    if '--dump' in sys.argv:
        out = sys.argv[sys.argv.index('--dump') + 1]
        with open(out, 'w') as f:
            f.write('index\tjis_row\tjis_col\tchar\n')
            for idx in sorted(mapping):
                r, c, ch = mapping[idx]
                f.write(f'{idx}\t{r}\t{c}\t{ch}\n')
        print(f'wrote {out}')

if __name__ == '__main__':
    main()
