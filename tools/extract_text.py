#!/usr/bin/env python3
"""
extract_text.py - strip the translatable Japanese source text out of a
Godzilla: Archipelago Shock disc file (GAM.BIN) into an editable worksheet.

This is the FIRST half of the translation kit. It runs against a file YOU
extracted from your own disc, and writes the source strings to a local TSV.
Nothing here redistributes copyrighted Japanese text: the worksheet is
generated on your machine, from your copy, for your own translation work.

Record model (verified against GAM.BIN):
  * Text records are delimited by the two-byte terminator  00 FF.
  * The bytes between terminators are Shift-JIS (cp932). Some records carry
    a cp932 private-use control prefix (U+E000..U+F8FF) that the renderer
    strips before drawing; it is preserved verbatim in the raw column.
  * A record's FOOTPRINT is: text bytes, then one 00, then FF fill up to the
    next record. The footprint is fixed; the file size never changes.
  * Fullwidth fields render at 2-cell pitch: each fullwidth char is 2 bytes,
    so the character BUDGET = (footprint - 1) // 2.
  * Halfwidth-katakana fields render at 1-cell pitch: each char is 1 byte,
    so the BUDGET = footprint - 1.

Usage:
  python3 extract_text.py GAM.BIN source_text.tsv
  python3 extract_text.py GAM.BIN source_text.tsv --min-len 2
"""
import sys


DELIM = b"\x00\xff"


def decode(b):
    try:
        return b.decode("cp932")
    except Exception:
        return None


def has_japanese(s):
    return any(
        0x3040 <= ord(c) <= 0x30FF      # kana
        or 0x4E00 <= ord(c) <= 0x9FFF   # CJK
        or 0xFF66 <= ord(c) <= 0xFF9F   # halfwidth katakana
        or 0x3000 <= ord(c) <= 0x303F   # CJK punctuation
        for c in s
    )


def is_halfwidth_katakana(s):
    return any(0xFF61 <= ord(c) <= 0xFF9F for c in s)


def is_clean(part):
    """A real text record has no raw control bytes (0x00-0x1F, 0x7F) and
    decodes as cp932. Binary garbage that happens to contain halfwidth
    katakana bytes fails this and is dropped."""
    if any(b < 0x20 or b == 0x7F for b in part):
        return False
    return decode(part) is not None


def strip_ctrl(s):
    """Drop cp932 private-use control chars (U+E000..U+F8FF) for display."""
    return "".join(c for c in s if not (0xE000 <= ord(c) <= 0xF8FF))


def footprint(data, off):
    """Bytes from off to the end of the FF fill that follows the 00."""
    i = off
    while i < len(data) and data[i] != 0:
        i += 1
    j = i + 1
    while j < len(data) and data[j] == 0xFF:
        j += 1
    return j - off


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    path, out = sys.argv[1], sys.argv[2]
    min_len = 2
    if "--min-len" in sys.argv:
        min_len = int(sys.argv[sys.argv.index("--min-len") + 1])

    data = open(path, "rb").read()
    rows = []
    off = 0
    for part in data.split(DELIM):
        s = decode(part)
        if s is not None and len(part) >= min_len and is_clean(part) and has_japanese(s):
            F = footprint(data, off)
            half = is_halfwidth_katakana(s)
            budget = (F - 1) if half else (F - 1) // 2
            rows.append((off, F, budget, "half" if half else "full", s))
        off += len(part) + len(DELIM)

    with open(out, "w", encoding="utf-8") as f:
        f.write("offset\tfootprint\tbudget_chars\tpitch\tjapanese\n")
        for off, F, budget, pitch, s in rows:
            jp = s.replace("\t", " ").replace("\n", " ")
            f.write(f"0x{off:06X}\t{F}\t{budget}\t{pitch}\t{jp}\n")

    print(f"{path}: {len(rows)} Japanese text records -> {out}")
    print(f"  fullwidth fields : {sum(1 for r in rows if r[3]=='full')}")
    print(f"  halfwidth fields : {sum(1 for r in rows if r[3]=='half')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
