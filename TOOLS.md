# Godzilla: Archipelago Shock — Translation Toolchain

This is the map of every tool, file format, and hard constraint in the
translation kit. It is written so that someone with their own copy of the
game disc can extract the Japanese source text, translate it into any
language the ROM font can draw, and write it back — **without this project
ever redistributing copyrighted Japanese text.** You generate the source
strings from your own disc; we ship only the tools and the formats.

---

## 1. The files you are patching

The game is a Sega Saturn title. Its data lives in a set of `*.BIN` files on
the disc. The translatable content is spread across these:

| File | What's in it | How text is stored |
|---|---|---|
| `GAM.BIN` | mission names, banners, menu labels, unit types, dialogue, the two sprite tables | 00 FF-delimited Shift-JIS records **and** sprite tables |
| `OPO.BIN` | mission-name sprites + 2 banner headers (RLE images) | 8bpp indexed RLE images + RGB555 palettes |
| `STSO.BIN` | main-menu label sprites (Sound, Load, Story Mode, …) | RLE images, table in `GAM.BIN` |
| `SYSO.BIN` | system text sprites (Yes/No, etc.) | RLE images |
| `GVRO.BIN` | "Operation completed" / survival-rate screens | RLE images |
| `KANJI.BIN` | the 12×12 1bpp font atlas (4468 glyphs) | raw glyph bitmaps |
| `SMAPxx.BIN` | speaker-name slots | Shift-JIS records |
| `MPxx_DAT.BIN` | monster/unit card text | Shift-JIS records |
| `WUxx_DAT.BIN` | unit-list names | Shift-JIS records |
| `MUxx_DAT.BIN` | monster names | Shift-JIS records |

`MANIFEST.md` is the install map (which built file replaces which disc file).

---

## 2. The two text formats

### 2.1 GAM.BIN text records (Shift-JIS)

Text records are separated by the two-byte terminator **`00 FF`**.

- The bytes between terminators are **Shift-JIS (cp932)**.
- Many records begin with a cp932 private-use control prefix (`F8 F3`,
  i.e. U+E0F3) that the renderer strips before drawing. Preserve it.
- A record's **footprint** is: text bytes, then one `00`, then `FF` fill up to
  the next record. **The footprint is fixed; the file size never changes.**
- **Pitch:** fullwidth fields render at 2-cell pitch (each fullwidth char is
  2 bytes → budget = `(footprint − 1) // 2` chars). Halfwidth-katakana fields
  render at 1-cell pitch (each char is 1 byte → budget = `footprint − 1`).

This is the format `extract_text.py` / `inject_text.py` handle.

### 2.2 Sprite RLE (OPO / STSO / SYSO / GVRO)

Image sprites are RLE-compressed 8bpp indexed bitmaps. Stream header:

```
00 00 LL LL        # 16-bit big-endian decoded length
                   # (if high bit of first word set, a 32-bit length follows)
```

Tokens:

```
C < 0x80   -> run of (C + 2) copies of the next byte
C >= 0x80  -> literal run of (256 − C) bytes
```

The decoded length must equal `width × height` from the sprite table. The
sprite tables live in `GAM.BIN`:

- **OPO table** at `0x301b8`: records of `u32 offset, u32 0x01000000, u32 (w<<16)|h, u32 0`.
- **STSO table** at `0x32388`: 121 records × 16 bytes = `u32 offset, u32 0x00000001, u16 width, u16 height, u32 pad`.

---

## 3. The tools

### 3.1 Text kit (language-agnostic — use this to translate into any language)

| Tool | What it does |
|---|---|
| `extract_text.py GAM.BIN source_text.tsv` | Scans your `GAM.BIN`, finds every clean 00 FF-delimited Japanese record, writes `offset, footprint, budget_chars, pitch, japanese`. **Run this on your own disc; the output is yours.** |
| `inject_text.py GAM.BIN source_text.tsv OUT.BIN` | Reads a `translation` column you added to the TSV, encodes each string pitch-matched (fullwidth Latin / Greek / Cyrillic / CJK, or halfwidth ASCII), fits it to budget, writes `00` + `FF` fill to the exact footprint. File size unchanged. `--strict` aborts on overrun instead of truncating. |

Workflow:

```
python3 extract_text.py GAM.BIN source_text.tsv
# open source_text.tsv, add a `translation` column, fill it in
python3 inject_text.py GAM.BIN source_text.tsv GAM_translated.BIN
```

### 3.2 Image kit (for the sprite-based text)

| Tool | What it does |
|---|---|
| `bg_tool.py extract OP.BIN OP.png` | Decode a 320×224 tilemap background (OP.BIN and the BG/STBK family) to a PNG. |
| `bg_tool.py insert OP.BIN edited.png OP_new.BIN` | Re-tile an edited PNG back into the background (dedupes tiles exact + mirror, refuses on pool overflow). |
| `opo_tool.py list OPO.BIN` | Enumerate the 55 RLE image streams. |
| `opo_tool.py extract OPO.BIN outdir` | Dump every stream to an indexed PNG + `manifest.json` (pixel value == palette index, so edits are byte-exact). |
| `opo_tool.py insert OPO.BIN edited.png out.BIN --offset 0x103f0` | Re-encode with a DP-optimal RLE encoder and splice back at the stream's original offset. Refuses if the image overflows its span. |
| `translate_opo.py` | Renders the English mission names into `opo_en/` (condensed to fit the fixed width, tallest height that fits the span). |
| `build_opo_widen.py` | Widens the OPO mission-name sprites that the fixed-width render couldn't fit: re-renders the name at a wider sprite width, grows the RLE stream, shifts the sprite table, and repacks the container. |
| `repack_titles.py` | Re-renders the OPO place-name title sprites (Harumi, Osaka, … Tokyo) into the container at their original offsets. |
| `build_stso_inplace.py` | Rebuilds `STSO.BIN` with the menu streams replaced in place (no offset changes). Reads `menu_en2/`, `titles_en/`, `misc_en/`. |
| `translate_syso.py` | Translates `SYSO.BIN` text sprites (streams 04–17). |
| `translate_gvro12.py` | Translates `GVRO.BIN` stream 12. |
| `patch_gam_fit.py` / `patch_gam_fit2.py` / `patch_gam_rest.py` | The English build's GAM text patcher (pitch-matched fullwidth Latin). Superseded for new languages by `extract_text.py` + `inject_text.py`. |
| `patch_names.py` | SMAP speaker-name slots. |

### 3.2b The one text-bearing background: OP.BIN

`OP.BIN` is the 320×224 "Strategy Meeting" screen and is the one background
that carries text (the kanji title). It is a **tilemap** background, not an
RLE sprite: 256-entry RGB555 palette at `0x0`, a 14×20 tilemap at `0x200`
(row stride 64 bytes, entry = `2*(tile_index+1)`), and a local pool of 256-byte
16×16 tiles at `0xB00`. Tile index `>= 512` means pool tile `ti-512`
horizontally flipped. `bg_tool.py` handles extract/insert; `STBG_decode.py` is
an older knob-based decoder that produces the same pixels.

Status: OP.BIN **is translated** and shipped as `disc_patch/OP.BIN` (the
Strategy Meeting kanji replaced with English; md5 `0d9c8a2cc409af57a32eaee1fbff4893`,
identical to `OP_edited.BIN`). The tool is verified: extract matches
`STBG_decode.py` pixel-for-pixel, and an extract→insert→extract round-trip is
0 pixels different.

### 3.2c Hand-test walkthrough (sprite + background kit)

```
# background
python3 bg_tool.py extract OP.BIN /tmp/op.png
python3 bg_tool.py insert  OP.BIN /tmp/op.png /tmp/op_rt.BIN
python3 bg_tool.py extract /tmp/op_rt.BIN /tmp/op_rt.png   # compare to /tmp/op.png

# OPO sprites
python3 opo_tool.py list OPO.BIN
python3 opo_tool.py extract OPO.BIN /tmp/opo
python3 opo_tool.py insert OPO.BIN /tmp/opo/Harumi_0103f0.png /tmp/opo_rt.BIN --offset 0x103f0

# OPO banners
python3 banner_tool.py extract OPO.BIN /tmp/ban
python3 banner_tool.py insert  OPO.BIN /tmp/ban/banner1.png /tmp/ban/banner2.png /tmp/opo_ban.BIN
```

Note on round-trips: `opo_tool.py` and `banner_tool.py` re-encode with a
DP-optimal RLE encoder, so the **bytes** differ from the original encoder even
when the **pixels** are identical. Compare decoded pixels, not raw bytes.

### 3.3 Font / atlas tools

| Tool | What it does |
|---|---|
| `fontmap.py KANJI.BIN` | Density map of the whole 4468-glyph atlas — reveals the block structure (kana, kanji, symbols, Greek, Cyrillic, gaps). |
| `glyphrender.py KANJI.BIN <start> <count>` | Render glyphs as ASCII art to read what character lives at each index. |
| `jismap.py KANJI.BIN --dump map.tsv` | Build the glyph-index → JIS X 0208 character map (the atlas is JIS kuten order, blank slots skipped). `--test 晴海埠頭` renders predicted glyphs. |

---

## 4. The font atlas and what languages it can draw

`KANJI.BIN` = 80424 bytes = **4468 glyphs**, each **12×12 1bpp**, 18 bytes,
MSB-first row-major. The atlas is **JIS X 0208 kuten order**, with blank slots
where the game reserved unused cells. The game looks glyphs up **by Shift-JIS
code**, so any character that has a JIS X 0208 code (cp932) and a non-blank
glyph in the atlas renders for free.

Verified non-blank counts (via `jismap.py`): **3571 glyphs** mapped.

### 4.1 Greek and Cyrillic are already in the ROM

JIS X 0208 rows 6 and 7 hold Greek and Cyrillic, and the atlas has them:

- **48 Greek glyphs** (JIS row 6, atlas indices ~483+): Α Β Γ Δ … α β γ …
- **66 Cyrillic glyphs** (JIS row 7): А Б В … а б в …

So a **Greek or Russian translation is nearly free**: write the text in
Shift-JIS (cp932) Greek/Cyrillic bytes and the existing font draws it. No new
glyphs needed. `inject_text.py` already passes Greek/Cyrillic through cp932.

**Caveat:** Greek and Cyrillic are 2-byte fullwidth in cp932, so they cost the
same 2-cell budget as kanji. They do not save space in tight slots — short
place names still truncate the same way English does.

### 4.2 Languages that need new glyphs

- **Accented Latin** (German ä/ö/ü/ß, French é/è/ç, Scandinavian å/ø/æ, etc.):
  these are **not** in the atlas. You must draw new 12×12 glyphs and place
  them in blank atlas slots (or a relocated block), then map them to a code
  the renderer will look up. See `CONTRIBUTING.md`.
- **Thai, other scripts, CJK beyond JIS X 0208:** need a whole new font
  block — same mechanism, more glyphs to draw.

---

## 5. Hard constraints (the things that will bite you)

- **String slots are fixed.** A GAM text record's footprint never grows. The
  budget is `(footprint − 1) // 2` fullwidth chars (or `footprint − 1`
  halfwidth). Overrun truncates at a word boundary, or aborts under `--strict`.
- **The `00 FF` terminator must survive.** Writing text that fills the slot
  and clobbers the `00` is the "Attack bo" bug class — the next record bleeds
  into this one. `inject_text.py` always writes `text + 00 + FF…` to the exact
  footprint and never overruns.
- **Sprite widths are fixed.** A 40px mission-name sprite holds ~2 kanji;
  English is condensed horizontally to fit. Bigger text means relocating
  streams (not done in the English build).
- **RLE spans are fixed.** English compresses worse than kanji, so some names
  only fit at reduced height. The translator picks the tallest height that
  fits the span.
- **Palettes are shared per region.** Editing a color sprite's palette affects
  every sprite in that region.
- **VDP1 texture width is locked** for the sprite-based text; you cannot just
  widen a sprite without shifting every later stream in the container.

---

## 6. Where the English build stands

`MANIFEST.md` is the authoritative install map and sync status. In short:
GAM, STSO, OPO, GVRO, SYSO, plus MPxx / SMAPxx / WUxx / MUxx are translated
and in `disc_patch/`. The remaining known rough edges are the tight menu and
unit-card slots (Session 5 territory) and a playtest pass (Session 2).
