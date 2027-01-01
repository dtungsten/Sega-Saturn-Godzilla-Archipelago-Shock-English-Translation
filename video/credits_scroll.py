#!/usr/bin/env python3
"""Render the English ending-credits scroll for Godzilla: Archipelago Shock.

Rendered at 1920x1080 (the remaster resolution) so it scales down to the
Saturn's 304x160 like the film clips do. The layout is the original 304x160
credits roll scaled by 6.75 (1080/160): white text on black, scrolling up at
20 px/s in Saturn pixels (135 px/s at 1080p), 15 fps.
"""
from PIL import Image, ImageDraw, ImageFont
import sys, os

W, H = 1920, 1080
SCALE = H / 160.0     # 6.75
FPS = 15
RATE = 20.0 * SCALE   # px/s at 1080p
START_Y = 158 * SCALE
DURATION = 58.73      # seconds
FONT_PATH = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
HEADER_SIZE = int(round(16 * SCALE))
NAME_SIZE = int(round(20 * SCALE))

# (text, y_top) in 304x160 block coordinates, from the original scroll
LINES = [
    ("- Producer -", 0), ("Hiroshi Aso", 21), ("Tsutomu Fujisawa", 45),
    ("- Director -", 105), ("Katsuhiro Hasegawa", 126), ("Norio Yamazaki", 150),
    ("- Planning -", 209), ("Tatsunobu Hamada", 231), ("Nobuhiko Ikeuchi", 255),
    ("- Programmer -", 314), ("Toshio Arai", 336), ("Noboru Yanagisawa", 361),
    ("- Designer -", 419), ("Masanao Kita", 441), ("Yoshiyuki Miyazawa", 465),
    ("Ryuichi Noguchi", 489), ("Taichi Shigemura", 513),
    ("- Sound -", 573), ("Kenji Nishi", 595),
    ("- Package Design -", 653), ("Naohiko Iida", 675), ("Mitsuaki Chono", 699),
    ("- Cooperation -", 757), ("Toho: Yosuke Kasahara", 785), ("Toho: Ai Ito", 809),
    ("Scarab Inc.", 904),
    ("Naxat Inc.", 1004),
]
BLOCK_H = int(round(1030 * SCALE))

def render_block():
    img = Image.new("L", (W, BLOCK_H), 0)
    d = ImageDraw.Draw(img)
    for text, y in LINES:
        size = HEADER_SIZE if text.startswith("-") else NAME_SIZE
        font = ImageFont.truetype(FONT_PATH, size)
        bbox = d.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        x = (W - tw) // 2 - bbox[0]
        d.text((x, int(round(y * SCALE)) - bbox[1]), text, fill=255, font=font)
    return img

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "ending_credits_en.mp4"
    block = render_block()
    block.save("ending_credits_en_block.png")
    nframes = int(round(DURATION * FPS))
    import subprocess
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(nframes):
        y = int(round(START_Y - RATE * (i / FPS)))
        frame = Image.new("L", (W, H), 0)
        src_top = max(0, -y)
        src_bot = min(BLOCK_H, H - y)
        if src_bot > src_top:
            frame.paste(block.crop((0, src_top, W, src_bot)), (0, y + src_top))
        p.stdin.write(frame.tobytes())
    p.stdin.close()
    p.wait()
    print("wrote", out, nframes, "frames")

if __name__ == "__main__":
    main()
