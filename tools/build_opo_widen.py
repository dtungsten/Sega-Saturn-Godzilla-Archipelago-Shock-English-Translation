import struct, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0,'.')
from opo_tool import rle_decode, rle_encode_dp, RAMP

FONT="/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf"
f=ImageFont.truetype(FONT,24)
H=24
TITLES={0x0103f0:"Harumi",0x0105ec:"Osaka",0x010b8c:"Hiroshima",0x010d1c:"Kumamoto",
 0x010eec:"Sapporo",0x0112ec:"Kyoto",0x0114dc:"Kokyo",0x011690:"Yokohama",
 0x0118c8:"Aomori",0x018908:"Sapporo2",0x018e68:"Kyoto2",0x019054:"Tokyo"}
WIDE={0x010798:"HarumiWharf",0x0110f4:"Nagoya",0x017810:"Ikigaoka",0x017a24:"MugenMachine",
 0x017d84:"KaminariPlain",0x018114:"MeshPier",0x0184ec:"KasumiStrait",0x018b34:"RokkashoVillage"}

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

opo=open("OPO.BIN","rb").read()
gam=bytearray(open("disc_patch/GAM.BIN","rb").read())  # has all text edits
en=open("OPO_en.BIN","rb").read()
base=0x301b8
recs=[]
for i in range(55):
    off=base+i*16
    a,b,c,e=struct.unpack(">IIII", gam[off:off+16])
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
    elif a in WIDE:
        data,L,endi=rle_decode(en,a)  # english render at original offset in OPO_en
        enc=rle_encode_dp(data)
        full=bytes([0,0,(L>>8)&0xff,L&0xff])+enc
        newstreams[i]=(full, c>>16, c&0xffff)
    else:
        data,L,endi=rle_decode(opo,a)
        newstreams[i]=(opo[a:endi], c>>16, c&0xffff)

# lay out
out=bytearray(opo[:REGION_START])
cur=REGION_START
newoffs={}
for r in reg:
    i=r[0]
    full,W,H=newstreams[i]
    newoffs[i]=cur
    out+=full
    cur+=len(full)

# splice banners from client pngs (RGBA -> ramp quantize)
pref={}
from collections import Counter, defaultdict
prefc=defaultdict(Counter)
for off in [0x200,0xb40]:
    data,L,endi=rle_decode(opo,off)
    for idx in set(data):
        prefc[RAMP.get(idx,0)][idx]+=data.count(idx)
prefmap={g:c.most_common(1)[0][0] for g,c in prefc.items()}
g2i=defaultdict(list)
for k,g in RAMP.items(): g2i[g].append(k)
def gray_to_index(gray):
    ng=min(248, max(0, round(gray/8)*8))
    if ng==0: return 255
    if ng in prefmap: return prefmap[ng]
    return min(g2i[ng])
def convert(png):
    im=Image.open(png).convert("RGBA")
    return bytes(gray_to_index(p[0]) for p in im.getdata())
for off,nxt,png in [(0x200,0xb40,"banner1.png"),(0xb40,0x12b4,"banner2.png")]:
    data,L,endi=rle_decode(opo,off)
    px=convert(png)
    enc=rle_encode_dp(px)
    full=bytes([0,0,(L>>8)&0xff,L&0xff])+enc
    if len(full)>nxt-off: print("banner overrun",png); sys.exit(2)
    out[off:off+len(full)]=full
    for k in range(off+len(full), nxt): out[k]=0

# update sprite table
for r in reg:
    i=r[0]
    off=base+i*16
    i0,a,b,c,e=r
    newa=newoffs[i]
    full,W,H=newstreams[i]
    struct.pack_into(">IIII", gam, off, newa, b, (W<<16)|H, e)

open("OPO_widen.BIN","wb").write(bytes(out))
open("GAM_widen.BIN","wb").write(bytes(gam))
print("wrote OPO_widen.BIN",len(out),"GAM_widen.BIN")
