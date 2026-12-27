#!/usr/bin/env python3
"""Translate SYSO.BIN text sprites (streams 04-17) to English."""
import struct
from PIL import Image, ImageDraw, ImageFont

def rle_decode(data, off):
    i=off
    h=(data[i]<<8)|data[i+1]; i+=2
    if h & 8:
        L=(data[i]<<24)|(data[i+1]<<16)|(data[i+2]<<8)|data[i+3]; i+=4
    else:
        L=(data[i]<<8)|data[i+1]; i+=2
    out=bytearray()
    while len(out)<L and i<len(data):
        c=data[i]; i+=1
        if c<0x80:
            out+=bytes([data[i]])*(c+2); i+=1
        else:
            n=256-c; out+=data[i:i+n]; i+=n
    return bytes(out),L,i

def rle_encode_dp(data):
    n=len(data); INF=10**9
    dp=[INF]*(n+1); choice=[None]*(n+1); dp[0]=0
    for i in range(n):
        if dp[i]>=INF: continue
        j=i
        while j<n and data[j]==data[i] and j-i<129: j+=1
        runlen=j-i
        if runlen>=2 and dp[i]+2<dp[j]:
            dp[j]=dp[i]+2; choice[j]=(i,'run',runlen)
        for ln in range(1,min(128,n-i)+1):
            if dp[i]+1+ln<dp[i+ln]:
                dp[i+ln]=dp[i]+1+ln; choice[i+ln]=(i,'lit',ln)
    out=bytearray(); pos=n; segs=[]
    while pos>0:
        i,typ,ln=choice[pos]; segs.append((i,typ,ln)); pos=i
    segs.reverse()
    for i,typ,ln in segs:
        if typ=='run': out.append(ln-2); out.append(data[i])
        else: out.append(256-ln); out+=data[i:i+ln]
    return bytes(out)

# stream offsets and dims
STREAMS={
 4:(0x800,48,16), 5:(0xa14,48,16), 6:(0xc14,48,16),
 7:(0xdfc,24,16), 8:(0xefc,24,16), 9:(0x1014,24,16), 10:(0x1104,24,16),
 11:(0x1220,24,16), 12:(0x1328,24,16), 13:(0x1430,24,16), 14:(0x1538,24,16),
 15:(0x1638,24,16), 16:(0x1730,48,16), 17:(0x1904,48,16),
 18:(0x766c,48,16), 19:(0x7864,48,16),
}
LABELS={
 4:"MoveRng", 5:"AtkRng", 6:"EstAbil",
 7:"Supt", 8:"Asst", 9:"Posn", 10:"Move",
 11:"Atk", 12:"Intc", 13:"Perf", 14:"Yes", 15:"No",
 16:"Options", 17:"Sortie",
 18:"Command", 19:"Abort",
}

FONT="/usr/share/fonts/opentype/terminus/ter-u12b_unicode.otb"
f=ImageFont.truetype(FONT,12)

def render_text(txt, w, h):
    bb=f.getbbox(txt)
    tw=bb[2]-bb[0]; th=bb[3]-bb[1]
    if tw > w:
        # render at natural width then condense horizontally to fit
        wide=Image.new('L',(tw,h),0)
        dr=ImageDraw.Draw(wide)
        dr.text((0,(h-th)//2),txt,fill=255,font=f)
        tmp=wide.resize((w,h),Image.LANCZOS).point(lambda v:255 if v>=128 else 0)
    else:
        tmp=Image.new('L',(w,h),0)
        dr=ImageDraw.Draw(tmp)
        x=(w-tw)//2
        y=(h-th)//2
        dr.text((x,y),txt,fill=255,font=f)
    px=tmp.load()
    out=bytearray(w*h)
    for yy in range(h):
        for xx in range(w):
            v=px[xx,yy]
            if v==0: out[yy*w+xx]=0
            elif v>=200: out[yy*w+xx]=255
            elif v>=100: out[yy*w+xx]=251
            elif v>=40: out[yy*w+xx]=249
            else: out[yy*w+xx]=247
    return bytes(out)

def main():
    d=bytearray(open('SYSO.BIN','rb').read())
    orig=bytes(d)
    for k in sorted(STREAMS):
        off,w,h=STREAMS[k]
        data,L,e=rle_decode(d,off)
        if L!=w*h:
            print("NOTE stream %d orig L=%d new w*h=%d (widened)"%(k,L,w*h))
        newdata=render_text(LABELS[k],w,h)
        enc=rle_encode_dp(newdata)
        # header: 00 00 LL LL (16-bit length)
        hdr=bytes([0,0,(len(newdata)>>8)&0xff,len(newdata)&0xff])
        payload=hdr+enc
        origlen=e-off
        if len(payload)>origlen:
            print("WARN stream %d payload %d > orig %d"%(k,len(payload),origlen))
        # write back, zero-pad to origlen
        d[off:off+origlen]=payload+b'\x00'*(origlen-len(payload))
        print("SYSO_%02d %dx%d '%s' enc=%d orig=%d"%(k,w,h,LABELS[k],len(payload),origlen))
    open('SYSO_en.BIN','wb').write(d)
    print("wrote SYSO_en.BIN",len(d))

if __name__=='__main__':
    main()
