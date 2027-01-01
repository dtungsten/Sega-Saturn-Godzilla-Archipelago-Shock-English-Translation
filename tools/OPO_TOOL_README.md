# OPO.BIN image tool — Godzilla: Archipelago Shock (Sega Saturn)

`opo_tool.py` decodes every RLE-compressed image in `OPO.BIN` to an editable
PNG and splices an edited PNG back in. Use it to redo the mission-name
sprites, the two banner headers, or any other picture in the file.

## Why this exists
`OPO.BIN` is a container of 8bpp indexed images (RLE-compressed) plus
256-entry RGB555 palettes. The mission-name sprites (the place names shown
on the mission screen) and the two 304x32 banners are the translatable text.
The rest are color graphics (map tiles, portraits).

## Layout (as decoded)
- `0x0000` palette (RGB555)
- `0x0200` banner 1 — 304x32, grayscale ramp ("作戦エリア" / Operation Area)
- `0x0b40` banner 2 — 304x32, grayscale ramp ("作戦目標" / Operation Objective)
- `0x12b4` palette
- `0x14b4`..`0x4408` 32x32 color tiles (palette 0x12b4)
- `0x46ec` palette
- `0x48ec`..`0x6644` 80x80 color portraits (palette 0x46ec)
- `0x74f0`..`0xe8e0` color strips/backgrounds
- `0x100f8`, `0x10274` 32x24 placeholders
- `0x103f0`..`0x118c8` mission names (group 1, height-24 text)
- `0x11a98`..`0x14bfc` wide strips
- `0x1622c` color strip
- `0x17810`..`0x19054` mission names (group 2, height-24 text)

## Stream format
Header `00 00 LL LL` (16-bit big-endian decoded length; if the high bit of the
first word is set an extra 32-bit length follows). Tokens:
`C < 0x80` -> run of `C+2` copies of the next byte;
`C >= 0x80` -> literal run of `256-C` bytes.

## Usage
    python3 opo_tool.py list    OPO.BIN
    python3 opo_tool.py extract OPO.BIN outdir
    python3 opo_tool.py insert  OPO.BIN edited.png out.BIN --offset 0x103f0

`extract` writes indexed PNGs (pixel value == raw palette index, so edits are
byte-exact) plus a `manifest.json`. Text sprites use the grayscale ramp;
color sprites use their region's RGB555 palette.

`insert` re-encodes with a DP-optimal RLE encoder and writes back only at the
stream's original offset, zero-filling the gap to the next structure. If the
edited image does not fit the stream's original byte span it refuses (the
container has no slack — widening a sprite would shift every later stream).

## Constraints worth knowing
- **Width is fixed.** A 40px sprite holds 2 kanji; English place names are
  longer, so the English is condensed horizontally to fit. Long names get
  small. If you want bigger English you must relocate streams (not done here).
- **RLE span is fixed.** English text compresses worse than kanji, so a few
  names only fit at a reduced height. The translator picks the tallest height
  that still fits each sprite's span.
- **Palettes are shared per region.** Editing a color sprite's palette affects
  every sprite in that region.

## Files
- `opo_tool.py` — the tool (list / extract / insert)
- `translate_opo.py` — renders the English mission names into `opo_en/`
- `OPO_en.BIN` — patched file with all 20 mission names + 2 banners in English
- `opo_out/` — all 55 extracted original images + manifest
- `opo_en/` — the 20 rendered English mission-name sprites
- `opo_text_montage.png`, `opo_color_montage.png`, `opo_en_montage.png` — previews
