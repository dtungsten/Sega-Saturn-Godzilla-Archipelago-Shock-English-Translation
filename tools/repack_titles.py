import struct, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0,'.')
from opo_tool import rle_decode, rle_encode_dp

FONT="/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf"
f=ImageFont.truetype(FONT,24)
H=24
TITLES={
 0x0103f0:"Harumi",0x0105ec:"Osaka",0x010b8c:"Hiroshima",0x010d1c:"Kumamoto",
 0x010eec:"Sapporo",0x0112ec:"Kyoto",0x0114dc:"Kokyo",0x011690:"Yokohama",
 0x0118c8:"Aomori",0x018908:"Sapporo2",0x018e68:"Kyoto2",0x019054:"Tokyo",
}

def render_title(name):
    img=Image.new("L",(400,H),0)
    d=ImageDraw.Draw(img)
    bb=d.textbbox((0,0),name,font=f)
    tw=bb[2]-bb[0]
    W=((tw+4+7)//8)*8
    spr=Image.new("L",(W,H),0)
    dd=ImageDraw.Draw(spr)
    x=(W-tw)//2 - bb[0]
    y=(H-(bb[3]-bb[1]))//2 - bb[1]
    dd.text((x,y),name,fill=1,font=f)
    data=bytes(spr.getdata())
    enc=rle_encode_dp(data)
    full=bytes([0,0,(len(data)>>8)&0xff,len(data)&0xff])+enc
    return full, W, H

d=open("OPO.BIN","rb").read()
g=bytearray(open("GAM.BIN","rb").read())

base=0x301b8
recs=[]
for i in range(55):
    off=base+i*16
    a,b,c,e=struct.unpack(">IIII", g[off:off+16])
    recs.append([i,a,b,c,e])

REGION_START=0x48ec
reg=[r for r in recs if r[1]>=REGION_START]
reg.sort(key=lambda x:x[1])

# build new stream bytes per record
newstreams={}
for r in reg:
    i,a,b,c,e=r
    if a in TITLES:
        full,W,H=render_title(TITLES[a])
        newstreams[i]=(full,W,H)
    else:
        data,L,endi=rle_decode(d,a)
        newstreams[i]=(d[a:endi], c>>16, c&0xffff)

# lay out
out=bytearray(d[:REGION_START])
cur=REGION_START
newoffs={}
for r in reg:
    i=r[0]
    full,W,H=newstreams[i]
    newoffs[i]=cur
    out+=full
    cur+=len(full)

print("new file size:",len(out),"orig:",len(d),"growth:",len(out)-len(d))

# update sprite table
for r in reg:
    i=r[0]
    off=base+i*16
    i0,a,b,c,e=r
    newa=newoffs[i]
    full,W,H=newstreams[i]
    newc=(W<<16)|H
    struct.pack_into(">IIII", g, off, newa, b, newc, e)

open("OPO_widen.BIN","wb").write(bytes(out))
open("GAM_widen.BIN","wb").write(bytes(g))
print("wrote OPO_widen.BIN, GAM_widen.BIN")
for i in sorted(newoffs):
    r=[x for x in reg if x[0]==i][0]
    if r[1] in TITLES:
        print(f"  {TITLES[r[1]]:12s} rec{i:2d} 0x{r[1]:06x} -> 0x{newoffs[i]:06x} w={newstreams[i][1]}")
