#!/usr/bin/env python3
"""
inject_text.py - write a translation back into GAM.BIN (the SECOND half of
the translation kit).

Pair with extract_text.py. Workflow:
  1. python3 extract_text.py GAM.BIN source_text.tsv
  2. Open source_text.tsv, add a `translation` column, fill it in.
  3. python3 inject_text.py GAM.BIN source_text.tsv GAM_translated.BIN

Encoding rules (pitch-matched, so the text renders at the right cell width):
  * fullwidth field  -> each char is 2 bytes at 2-cell pitch. ASCII letters
    are converted to FULLWIDTH Latin (U+FF21..) so they occupy one 2-cell
    glyph each. Greek and Cyrillic are already 2-byte in cp932 (JIS X 0208
    rows 6-7) and the ROM font has those glyphs, so they pass through. CJK
    passes through. Budget = (footprint - 1) // 2 chars.
  * halfwidth field  -> each char is 1 byte at 1-cell pitch. ASCII stays
    ASCII. Budget = footprint - 1 chars.

Every record is written back to its EXACT original footprint: text bytes,
then one 00 terminator, then FF fill to the footprint length. The file size
never changes. If a translation overruns its budget it is truncated at a
word boundary (or you can pass --strict to abort instead).
"""
import csv
import sys


def norm(s):
    for a, b in [("\u2014", "-"), ("\u2013", "-"), ("\u2019", "'"),
                 ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'),
                 ("\u2026", "...")]:
        s = s.replace(a, b)
    return s


def to_fullwidth(s):
    out = []
    for ch in s:
        o = ord(ch)
        if 0x21 <= o <= 0x7E:
            out.append(chr(o + 0xFEE0))
        elif ch == " ":
            out.append("\u3000")
        else:
            out.append(ch)
    return "".join(out)


def fit(text, budget, padchar, strict):
    if len(text) <= budget:
        return text + padchar * (budget - len(text))
    if strict:
        raise ValueError(f"over budget: {len(text)} > {budget}: {text!r}")
    cut = text[:budget]
    sp = cut.rfind(" ")
    if sp > 0:
        cut = cut[:sp]
    return cut + padchar * (budget - len(cut))


def footprint(data, off):
    i = off
    while i < len(data) and data[i] != 0:
        i += 1
    j = i + 1
    while j < len(data) and data[j] == 0xFF:
        j += 1
    return j - off


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 1
    src, tsv, out = sys.argv[1], sys.argv[2], sys.argv[3]
    strict = "--strict" in sys.argv

    data = bytearray(open(src, "rb").read())
    rows = list(csv.DictReader(open(tsv, encoding="utf-8"), delimiter="\t"))

    patched = skipped = bad = 0
    for r in rows:
        trans = (r.get("translation") or "").strip()
        if not trans:
            skipped += 1
            continue
        off = int(r["offset"], 16)
        pitch = r.get("pitch", "full")
        F = footprint(data, off)
        max_bytes = F - 1
        if pitch == "half":
            budget = max_bytes
            txt = fit(norm(trans), budget, " ", strict)
        else:
            budget = max_bytes // 2
            txt = fit(to_fullwidth(norm(trans)), budget, "\u3000", strict)
        tb = txt.encode("cp932", "replace")
        if len(tb) > max_bytes:
            bad += 1
            continue
        payload = tb + b"\x00" + b"\xff" * (F - len(tb) - 1)
        if len(payload) != F:
            bad += 1
            continue
        data[off:off + F] = payload
        patched += 1

    open(out, "wb").write(data)
    print(f"patched={patched} skipped(empty)={skipped} bad={bad}")
    print(f"wrote {out} ({len(data)} bytes; size unchanged={len(data)==len(open(src,'rb').read())})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
