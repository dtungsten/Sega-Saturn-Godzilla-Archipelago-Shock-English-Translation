#!/usr/bin/env python3
"""patch_gam_fit2.py - GAM.BIN text with PITCH-MATCHED encoding.

Model (from in-game evidence):
 - Fullwidth Japanese fields render at 2-cell pitch; each character (jp or latin)
   occupies 2 cells. So the field holds exactly len(jp_chars) characters.
   Writing 1-byte ASCII there double-spaces and overflows. FIX: emit FULLWIDTH
   Latin (cp932 2-byte, e.g. A->U+FF21) so each char is 1 glyph at 2-pitch.
 - Halfwidth-katakana fields (unit table 0x34604+) render at 1-cell pitch; each
   char is 1 cell = 1 byte. Emit HALFWIDTH ASCII there.
Budget in both cases = number of original characters. Pad to budget with the
matching-width space (U+3000 fullwidth / 0x20 halfwidth), then 00, then FF fill
to the exact original byte footprint (file size unchanged).
"""
import csv, sys

SRC='disc_patch/GAM.BIN'; OUT='disc_patch/GAM.BIN'; ORIG='GAM.BIN'
TRANS='gam_text_worksheet_translated.tsv'

# Per-field overrides (applied to the english before fullwidth conversion).
# Pilot-name fields are 5 fullwidth chars; prefer the name over the rank.
# The ST-row dash field is right-aligned in the original, so pad on the left.
OVR = {
 0x34AD8:'Shoma',
 0x34AE4:'Kuram',
 0x34AF0:'Miyat',
 0x34184:'  -',   # right-align the dash (2 fullwidth spaces + dash)
}

def norm(s):
    for a,b in [('\u2014','-'),('\u2013','-'),('\u2019',"'"),('\u2018',"'"),
                ('\u201c','"'),('\u201d','"'),('\u2026','...')]:
        s=s.replace(a,b)
    return s

def to_fullwidth(s):
    out=[]
    for ch in s:
        o=ord(ch)
        if 0x21<=o<=0x7e: out.append(chr(o+0xFEE0))
        elif ch==' ': out.append('\u3000')
        else: out.append(ch)
    return ''.join(out)

def is_halfwidth_katakana(jp_str):
    # Halfwidth katakana live at U+FF61..U+FF9F. Detect on the DECODED string,
    # never on raw cp932 bytes (second bytes of fullwidth chars often fall in
    # 0xA1-0xDF and would be misread as halfwidth).
    return any(0xFF61 <= ord(c) <= 0xFF9F for c in jp_str)

def fit_chars(text, budget, padchar):
    if len(text)<=budget: return text+padchar*(budget-len(text))
    cut=text[:budget]; sp=cut.rfind(' ')
    if sp>0: cut=cut[:sp]
    return cut+padchar*(budget-len(cut))

def load(p):
    rows=[]
    with open(p,encoding='utf-8') as f:
        r=csv.reader(f,delimiter='\t'); next(r)
        for row in r:
            if len(row)<2: continue
            rows.append(row)
    return rows

def main():
    dry='--dry' in sys.argv
    data=bytearray(open(SRC,'rb').read())
    orig=open(ORIG,'rb').read()
    trans=load(TRANS)
    def footprint(off):
        i=off
        while i<len(orig) and orig[i]!=0: i+=1
        j=i+1
        while j<len(orig) and orig[j]==0xff: j+=1
        return j-off
    MAP_LO,MAP_HI=0x3136c,0x315ac
    prev=[]; patched=0; skipped=0; bad=0
    for r in trans:
        off=int(r[0],16); jp=r[1]; en=r[2] if len(r)>2 else ''
        en=OVR.get(off, en)
        if 'corrupt' in en.lower() or 'unreadable' in en.lower(): skipped+=1; continue
        if MAP_LO<=off<MAP_HI: skipped+=1; continue
        jb=jp.encode('cp932','replace')
        if bytes(data[off:off+len(jb)])!=jb: skipped+=1; continue
        F=footprint(off)
        max_bytes=F-1  # room for text before the 00 terminator
        # Halfwidth-katakana fields render ascii as garbage tiles (green), so
        # leave them in the original Japanese for now. Only fullwidth fields
        # get fullwidth Latin (pitch-matched, renders like the SMAP dialogue).
        if is_halfwidth_katakana(jp):
            skipped+=1; continue
        budget=max_bytes//2
        txt=fit_chars(to_fullwidth(norm(en)), budget, '\u3000')
        tb=txt.encode('cp932','replace')
        if len(tb)>max_bytes: bad+=1; continue
        payload=tb+b'\x00'+b'\xff'*(F-len(tb)-1)
        if len(payload)!=F: bad+=1; continue
        data[off:off+F]=payload
        patched+=1
        prev.append((off,budget,txt))
    print(f'patched={patched} skipped={skipped} bad={bad}')
    for off,b,txt in prev:
        print(f'0x{off:06X} [{b:2d}] {txt}')
    if dry: print('(dry)'); return 0
    open(OUT,'wb').write(data)
    print(f'wrote {OUT} ({len(data)} bytes)')
    return 0

if __name__=='__main__':
    sys.exit(main())
