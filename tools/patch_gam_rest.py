#!/usr/bin/env python3
"""patch_gam_rest.py - translate the REST of GAM.BIN text (everything past the
already-done map-name table). Strings from 0x31cbc onward are sequential
null-terminated (00) records with FF filler; no pointer table references them.
Strategy: keep each string's exact byte span so no data shifts. Write
<english><00><FF fill> to fill the original span. English that overflows is
replaced by a compact override that fits span-1 bytes.
"""
import csv, sys

SRC = 'disc_patch/GAM.BIN'          # current staged file (map names already done)
OUT = 'disc_patch/GAM.BIN'
ORIG = 'GAM.BIN'
TRANS = 'gam_text_worksheet_translated.tsv'

# Compact overrides for strings whose full English exceeds span-1 bytes.
OVR = {
 0x031CBC:"Osaka - Ancient Monster",
 0x031CD4:"Harumi - Messenger of Infant Isle",
 0x031CF8:"Kumamoto - Robot Monster Threat",
 0x031D18:"Sapporo - Alien Invasion",
 0x031D34:"Nagoya - Space Beast Wrath",
 0x031D50:"Aomori - Nuclear Peril",
 0x031D68:"Yokohama - Demon Return",
 0x031D80:"Kyoto - Destruction God",
 0x031DC0:"Tokyo - Archipelago",
 0x0336BA:"BX command OK",
 0x033DFC:"Durab.",
 0x034008:"MissionFail",
 0x0341B0:"Durab. /",
 0x0343D0:"Scale Pwd",
 0x033FFC:"Objective",
 0x034190:"AntiAir",
 0x0341A0:"Accur.",
 0x034230:"Attack properly",
 0x034258:"Manual orders",
 0x03426C:"Gnd 1",
 0x034274:"Gnd 4",
 0x03427C:"Gnd 6",
 0x03429C:"Phys.",
 0x0342B4:"Grav Beam",
 0x0342C0:"Rad Flame",
 0x03436C:"Shockwv",
 0x034498:"Auto-Tracking Laser",
 0x0344B0:"Surface-Air Laser",
 0x0344E8:"Bombard",
 0x03460C:"SPG",
 0x034614:"AA Tank",
 0x034620:"AG Tank",
 0x034628:"Anti-G SPG",
 0x034634:"Support",
 0x03463C:"Copter",
 0x03464C:"Anti-G Ftr",
 0x034658:"Spprt Ftr",
 0x034664:"Anti-G Bmr",
 0x034670:"AirFrt",
 0x0346A4:"Shoma HQ destroyed",
 0x0346CC:"Egg cargo ship sinks",
 0x0346E4:"Defeat Fake Godz.",
 0x034728:"Defeat Ghidorah",
 0x03473C:"Defeat Mechagodz.",
 0x034764:"Reactor hit",
 0x034810:"Godzill",
 0x034884:"Mechagodz.",
 0x0348B0:"Type 61 Tk",
 0x0348BC:"Type 74 Tk",
 0x0348C8:"Type 90 Tk",
 0x0348F8:"155mm SP Howitzer",
 0x03490C:"205mm SP Howitzer",
 0x034920:"Type 75 SAM",
 0x034934:"Type 67 SAM",
 0x034974:"Supply",
 0x03497C:"Repair",
 0x0349C8:"Maser Atk Plane",
 0x034A1C:"Escort",
 0x034A24:"Destro.",
 0x034A2C:"EM Net",
 0x034A58:"SPG",
 0x034A60:"AA Tank",
 0x034A78:"Anti-G SPG",
 0x034A84:"Support",
 0x034A8C:"Copter",
 0x034AA0:"Anti-G Ftr",
 0x034AAC:"Spprt Ftr",
 0x034AB8:"Anti-G Bmr",
 0x034AC4:"Air Fort",
 0x034AD8:"Capt. Shoma",
 0x034AE4:"Capt Kuramo",
 0x034AF0:"Capt Miyata",
}

def norm(s):
    # normalize unicode punctuation to ASCII equivalents
    s = s.replace('\u2014','-').replace('\u2013','-')
    s = s.replace('\u2019',"'").replace('\u2018',"'")
    s = s.replace('\u201c','"').replace('\u201d','"')
    s = s.replace('\u2026','...')
    return s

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
    offs = sorted(int(r[0],16) for r in trans)

    def span_for(off):
        # True footprint of THIS null-terminated string in the ORIGINAL file:
        # text bytes up to the 00 terminator, plus that 00, plus the run of
        # FF filler immediately after it. Never reaches into unrelated data.
        i=off
        while i<len(orig) and orig[i]!=0: i+=1
        j=i+1
        while j<len(orig) and orig[j]==0xff: j+=1
        return j-off

    patched=0; skipped=0; overflow=[]
    for r in trans:
        off=int(r[0],16); jp=r[1]; en=r[2] if len(r)>2 else ''
        if 'corrupt' in en.lower() or 'unreadable' in en.lower():
            skipped+=1; continue
        jb=jp.encode('cp932','replace')
        cur=bytes(data[off:off+len(jb)])
        if cur!=jb:
            skipped+=1; continue   # already patched
        span=span_for(off)
        text = OVR.get(off)
        if text is None:
            text = norm(en)
        tb = text.encode('ascii','replace')
        if len(tb) > span-1:
            overflow.append((off,span,text,tb)); continue
        payload = tb + b'\x00' + b'\xff'*(span-1-len(tb))
        assert len(payload)==span, (hex(off),len(payload),span)
        data[off:off+span]=payload
        patched+=1

    print(f'patched={patched} skipped={skipped} overflow={len(overflow)}')
    for off,span,text,tb in overflow:
        print(f'  OVERFLOW 0x{off:06X} span={span} budget={span-1} len={len(tb)} :: {text!r}')
    if overflow:
        print('ABORT: fix overrides before writing')
        return 1
    if dry:
        print('(dry run, nothing written)')
        return 0
    open(OUT,'wb').write(data)
    print(f'wrote {OUT} ({len(data)} bytes)')
    return 0

if __name__=='__main__':
    sys.exit(main())
