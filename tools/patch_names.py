#!/usr/bin/env python3
r"""
patch_names.py - replace only the speaker-name slot in every SMAP box with English,
keeping each file's total size EXACTLY unchanged (pad/truncate the name slot to its
original byte length). Body text stays Japanese. For identifying who is speaking.

Usage: python3 patch_names.py --outdir out_names
"""
import sys, os, argparse
sys.path.insert(0, '.')
from patch_smap import split_boxes, tokenize, decode

# Japanese name -> English (chosen to fit the original byte budget)
NAME_MAP = {
    '将馬': 'Sho',
    '剛田': 'Goda',
    '宮田': 'Miya',
    '倉持': 'Kura',
    '浅見': 'Asam',
    '森': 'Mo',
    '西': 'Ni',
    '東郷長官': 'Togo',
    '将馬隊長': 'C.Shoma',
    '将馬隊長！': 'C.Shoma!',
    '辺見長官': 'Hemmi',
    '竹内博士': 'Takeuchi',
    '見好博士': 'Miyoshi',
    '大山総理': 'PM Oyama',
    '郷長官': 'Togo',
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--outdir', default='out_names')
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)
    total = 0; changed = 0; skipped = []
    for i in range(1, 23):
        fn = f'SMAP{i:02d}.BIN'
        if not os.path.exists(fn):
            continue
        data = open(fn, 'rb').read()
        boxes = split_boxes(data)
        new_boxes = []
        for box in boxes:
            toks = tokenize(box)
            opens_c = bool(toks) and toks[0][0] == 'CTRL' and toks[0][1][:2] == b'\\c'
            if not opens_c:
                new_boxes.append(box); continue
            # first TEXT token is the name
            name_idx = None
            for k, (kind, val) in enumerate(toks):
                if kind == 'TEXT':
                    name_idx = k; break
            if name_idx is None:
                new_boxes.append(box); continue
            jp_name = decode(toks[name_idx][1])
            en = NAME_MAP.get(jp_name)
            if en is None:
                new_boxes.append(box)
                if jp_name: skipped.append(jp_name)
                continue
            orig_len = len(toks[name_idx][1])
            b = en.encode('ascii')
            if len(b) > orig_len:
                b = b[:orig_len]  # truncate (shouldn't happen)
            b = b + b' ' * (orig_len - len(b))  # pad to exact length
            out = bytearray()
            for k, (kind, val) in enumerate(toks):
                out += b if k == name_idx else val
            new_boxes.append(bytes(out))
            changed += 1
        newdata = b''.join(new_boxes)
        assert len(newdata) == len(data), (fn, len(newdata), len(data))
        open(os.path.join(args.outdir, fn), 'wb').write(newdata)
        total += 1
    print(f"files: {total}  names changed: {changed}")
    if skipped:
        from collections import Counter
        print("unmapped name-like slots:", Counter(skipped).most_common(20))

if __name__ == '__main__':
    main()
