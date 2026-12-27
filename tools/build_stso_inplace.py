#!/usr/bin/env python3
# Rebuild STSO.BIN with the 13 menu streams replaced IN PLACE (no offset changes).
import struct
from PIL import Image
GAM='GAM.BIN'; STSO='STSO.BIN'; TABLE=0x32388; NREC=121
OUT='STSO_inplace.BIN'
g=open(GAM,'rb').read(); s=bytearray(open(STSO,'rb').read())
def recs():
    r=[]
    for i in range(NREC):
        o=TABLE+i*16
        r.append((i,struct.unpack('>I',g[o:o+4])[0],struct.unpack('>H',g[o+8:o+10])[0],struct.unpack('>H',g[o+10:o+12])[0]))
    return r
def encode(px):
    out=bytearray(); i=0; n=len(px)
    while i<n:
        r=1
        while i+r<n and px[i+r]==px[i] and r<129: r+=1
        if r>=3: out.append(r-2); out.append(px[i]); i+=r
        else:
            j=i; lit=bytearray()
            while j<n and len(lit)<128:
                rr=1
                while j+rr<n and px[j+rr]==px[j] and rr<129: rr+=1
                if rr>=3: break
                lit.append(px[j]); j+=1
            out.append(256-len(lit)); out+=lit; i=j
    return bytes(out)
REPL={'Sound':15,'Load':51,'Game_Speed':16,'Map_Mode':50,'Story_Mode':49,'Load_Save':6,'Unit':8,'System':7,'System_b':52,'Victory_Conditions':9,'Amatsukaze_Air_Base':67,'Aircraft_Carrier_Yugiri':70,'Save':13,'Control':14,'Cancel':44,'Cancel_b':65,'Shigure_Air_Base':69}
TITLES={53:'R53',54:'R54',55:'R55',56:'R56',57:'R57',58:'R58',59:'R59',60:'R60',61:'R61',62:'R62'}
MISC={12:'R12',37:'R37',38:'R38',39:'R39',40:'R40',41:'R41',63:'R63',64:'R64',66:'R66',68:'R68'}
R=recs(); byoff={off:(i,w,h) for i,off,w,h in R}
def _rle_end(data,off):
    i=off
    h=(data[i]<<8)|data[i+1]; i+=2
    if h & 8:
        L=(data[i]<<24)|(data[i+1]<<16)|(data[i+2]<<8)|data[i+3]; i+=4
    else:
        L=(data[i]<<8)|data[i+1]; i+=2
    out=0
    while out<L and i<len(data):
        c=data[i]; i+=1
        if c<0x80:
            out+=c+2; i+=1
        else:
            n=256-c; out+=n; i+=n
    return i
span={}
for (i,off,w,h) in R:
    e=_rle_end(s,off)
    span[i]=(off,e-off)
overflow=[]
for name,rec in REPL.items():
    im=Image.open(f'menu_en2/{name}.png'); w,h=im.size; px=bytes(im.getdata())
    off,sp=span[rec]
    body=encode(px); hdr=struct.pack('>I',w*h)
    total=len(hdr)+len(body)
    if total>sp:
        overflow.append((name,rec,total,sp))
    else:
        s[off:off+total]=hdr+body
        s[off+total:off+sp]=b'\x00'*(sp-total)
for rec,fn in TITLES.items():
    im=Image.open(f'titles_en/{fn}.png'); w,h=im.size; px=bytes(im.getdata())
    off,sp=span[rec]
    body=encode(px); hdr=struct.pack('>I',w*h)
    total=len(hdr)+len(body)
    if total>sp:
        overflow.append((fn,rec,total,sp))
    else:
        s[off:off+total]=hdr+body
        s[off+total:off+sp]=b'\x00'*(sp-total)
for rec,fn in MISC.items():
    im=Image.open(f'misc_en/{fn}.png'); w,h=im.size; px=bytes(im.getdata())
    off,sp=span[rec]
    body=encode(px); hdr=struct.pack('>I',w*h)
    total=len(hdr)+len(body)
    if total>sp:
        overflow.append((fn,rec,total,sp))
    else:
        s[off:off+total]=hdr+body
        s[off+total:off+sp]=b'\x00'*(sp-total)
print("overflow:",overflow)
open(OUT,'wb').write(s)
print("wrote",OUT,len(s))
