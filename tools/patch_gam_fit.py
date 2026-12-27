#!/usr/bin/env python3
"""patch_gam_fit.py - translate the rest of GAM.BIN, respecting the renderer's
FIXED CHARACTER-CELL width per field.

Diagnosis: each string in the 0x31cbc+ region is drawn into a field whose width
equals the ORIGINAL JAPANESE CHARACTER COUNT (not byte count). English longer
than that spills into the adjacent field (e.g. "155mm SP Howitzer" in an 8-cell
field ran into "PLU"). Fix: english truncated to <= jp_char_count, padded with
SPACES to exactly jp_char_count, then 00 terminator, then FF fill to the exact
original byte footprint (so no data shifts).
"""
import csv, sys

SRC = 'disc_patch/GAM.BIN'
OUT = 'disc_patch/GAM.BIN'
ORIG = 'GAM.BIN'
TRANS = 'gam_text_worksheet_translated.tsv'

def norm(s):
    s = s.replace('\u2014','-').replace('\u2013','-')
    s = s.replace('\u2019',"'").replace('\u2018',"'")
    s = s.replace('\u201c','"').replace('\u201d','"')
    s = s.replace('\u2026','...')
    return s

def fit(text, maxchars):
    """Truncate text to <= maxchars, preferring a word boundary; pad with spaces."""
    if len(text) <= maxchars:
        return text + ' '*(maxchars-len(text))
    cut = text[:maxchars]
    sp = cut.rfind(' ')
    if sp > 0:
        cut = cut[:sp]
    return cut + ' '*(maxchars-len(cut))

def load(p):
    rows=[]
    with open(p, encoding='utf-8') as f:
        r=csv.reader(f, delimiter='\t'); next(r)
        for row in r:
            if len(row)<2: continue
            rows.append(row)
    return rows

def main():
    dry = '--dry' in sys.argv
    data = bytearray(open(SRC,'rb').read())
    orig = open(ORIG,'rb').read()
    trans = load(TRANS)

    def footprint(off):
        i=off
        while i<len(orig) and orig[i]!=0: i+=1
        j=i+1
        while j<len(orig) and orig[j]==0xff: j+=1
        return j-off

    MAP_LO,MAP_HI=0x3136c,0x315ac
    preview=[]; patched=0; skipped=0; bad=0
    for r in trans:
        off=int(r[0],16); jp=r[1]; en=r[2] if len(r)>2 else ''
        if 'corrupt' in en.lower() or 'unreadable' in en.lower():
            skipped+=1; continue
        if MAP_LO<=off<MAP_HI:
            skipped+=1; continue
        jb=jp.encode('cp932','replace')
        if bytes(data[off:off+len(jb)])!=jb:
            skipped+=1; continue   # already patched
        F=footprint(off)
        # Field width in cells = the original Japanese BYTE count (each jp char
        # is 2 cp932 bytes, and the field renders that many half-width cells).
        # Verified: 8-char "１５５ミリ自走砲" (16 bytes) showed exactly 16 chars
        # before the adjacent PLU field in-game.
        maxchars=len(jb)
        txt=fit(norm(en), maxchars)
        tb=txt.encode('ascii','replace')
        if len(tb)>maxchars: bad+=1; continue
        payload=tb + b'\x00' + b'\xff'*(F-len(tb)-1)
        if len(payload)!=F: bad+=1; continue
        data[off:off+F]=payload
        patched+=1
        preview.append((off,maxchars,txt.rstrip()))

    print(f'patched={patched} skipped={skipped} bad={bad}')
    print(f'{"offset":9} {"cells":5} text')
    for off,mc,txt in preview:
        print(f'0x{off:06X} {mc:5d} {txt}')
    if dry:
        print('(dry run, nothing written)')
        return 0
    open(OUT,'wb').write(data)
    print(f'wrote {OUT} ({len(data)} bytes)')
    return 0

if __name__=='__main__':
    sys.exit(main())
