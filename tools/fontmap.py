#!/usr/bin/env python3
"""
fontmap.py - one-character-per-glyph density map of KANJI.BIN.

Prints the whole 4468-glyph atlas as a grid where each cell is a single
character encoding ink density:
  ' ' = blank (0 bits)
  '.' = very sparse (1-6)
  ':' = sparse (7-18)
  '*' = medium (19-40)
  '#' = dense (41+)

This reveals the block structure (where kana, kanji, symbols, and gaps
live) at a glance, so we can zoom into boundaries instead of guessing.

Usage:
  python3 fontmap.py KANJI.BIN [cols]
"""
import sys

PER = 18

def ink(raw):
    return sum(bin(b).count('1') for b in raw)

def main():
    path = sys.argv[1]
    cols = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    with open(path, 'rb') as f:
        data = f.read()
    total = len(data) // PER
    print(f'{path}: {total} glyphs, {cols} per row')
    print('    ' + ''.join(str((c//10)%10) for c in range(cols)))
    print('    ' + ''.join(str(c%10) for c in range(cols)))
    for i in range(total):
        if i % cols == 0:
            if i > 0:
                print()
            print(f'{i:4d} ', end='')
        n = ink(data[i*PER:(i+1)*PER])
        if n == 0:
            ch = ' '
        elif n <= 6:
            ch = '.'
        elif n <= 18:
            ch = ':'
        elif n <= 40:
            ch = '*'
        else:
            ch = '#'
        print(ch, end='')
    print()

if __name__ == '__main__':
    main()
