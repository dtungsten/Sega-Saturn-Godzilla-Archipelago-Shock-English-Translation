# Contributing — translating Godzilla: Archipelago Shock into a new language

This project ships **tools and formats**, not the original Japanese text. If
you want to translate the game, you extract the source strings from **your
own disc** with the tools here, translate them, and write them back. Nothing
you extract needs to be shared, and nothing copyrighted is redistributed by
this repo.

Read `tools/TOOLS.md` first for the file formats and the full tool list. This file
is the practical how-to.

---

## 0. The one rule about source text

`extract_text.py` writes the Japanese source to a TSV **on your machine, from
your copy of `GAM.BIN`**. Do not commit that TSV or the extracted Japanese
back to the repo. Commit only your *translations* (the `translation` column)
and the build scripts. That keeps the repo clean of copyrighted content and
lets anyone regenerate the source from their own disc.

---

## 1. Pick your language's difficulty tier

### Tier A — the ROM font already draws it (Greek, Russian, other Cyrillic)

JIS X 0208 rows 6–7 (Greek + Cyrillic) are in `KANJI.BIN` already — 48 Greek
and 66 Cyrillic glyphs, verified. You do **nothing** to the font.

1. `python3 extract_text.py GAM.BIN source_text.tsv`
2. Add a `translation` column. Write your Greek/Cyrillic text normally
   (UTF-8 in the TSV).
3. `python3 inject_text.py GAM.BIN source_text.tsv GAM_<lang>.BIN`
   — `inject_text.py` encodes Greek/Cyrillic through cp932 automatically.
4. For the sprite-based text (OPO mission names, STSO menu, SYSO), edit the
   PNGs and rebuild with the image kit (section 3).

**Budget note:** Greek/Cyrillic are 2-byte fullwidth, same as kanji, so they
cost the same 2-cell budget. Short slots still truncate. That is a slot-size
problem (section 4), not a font problem.

### Tier B — accented Latin (German, French, Scandinavian, Polish, …)

The atlas has **no** accented Latin glyphs. You must draw them.

1. Do everything in Tier A for the text that only needs ASCII.
2. For each accented character you need (ä ö ü ß é è ç å ø æ …), draw a
   12×12 1bpp glyph and place it in a **blank slot** of `KANJI.BIN` (use
   `fontmap.py` to find blank slots — density ` `). 
3. Map that slot to a code the renderer will look up. The renderer looks up
   **by Shift-JIS code**, so the cleanest route is to claim a cp932
   private-use code (U+E000–U+F8FF, which the game already uses for control
   prefixes) or an unused JIS row cell, and teach `inject_text.py` to emit
   that code for your accented characters. Add the mapping to a small table
   in your build script.
4. Rebuild and test in an emulator.

### Tier C — a script with many glyphs (Thai, Devanagari, more CJK)

Same as Tier B but you are drawing a whole block. `KANJI.BIN` is 4468 glyphs
of 18 bytes; there is room to relocate or extend the atlas, but the game's
lookup is by code, so you also need a code range the renderer will index.
This is the most work and the least tested path — expect to relocate the
atlas and patch the lookup.

---

## 2. The text workflow (GAM.BIN and the Shift-JIS files)

```
# 1. extract source from YOUR disc
python3 extract_text.py GAM.BIN source_text.tsv

# 2. edit source_text.tsv: add a `translation` column, fill it in.
#    (leave rows you don't translate empty; they are skipped)

# 3. inject back
python3 inject_text.py GAM.BIN source_text.tsv GAM_translated.BIN
#    add --strict to abort instead of truncating on an over-budget string
```

What `inject_text.py` does per row:

- **fullwidth field** (`pitch=full`): ASCII → fullwidth Latin (U+FF21…),
  space → U+3000, Greek/Cyrillic/CJK pass through cp932. Budget =
  `(footprint − 1) // 2` chars.
- **halfwidth field** (`pitch=half`): ASCII stays ASCII. Budget =
  `footprint − 1` chars.
- Writes `text + 00 + FF…` to the **exact original footprint**. File size
  never changes. The `00 FF` terminator is always restored — this is what
  prevents the "Attack bo" clobber bug.

The same `extract_text.py` / `inject_text.py` pair works on the other
Shift-JIS files (`SMAPxx`, `MPxx_DAT`, `WUxx_DAT`, `MUxx_DAT`) — point it at
the file instead of `GAM.BIN`.

---

## 3. The image workflow (OPO / STSO / SYSO / GVRO sprites)

These are RLE images, not text records. Use the image kit:

```
python3 opo_tool.py list    OPO.BIN
python3 opo_tool.py extract OPO.BIN opo_out
# edit the PNGs (indexed; pixel value == palette index)
python3 opo_tool.py insert  OPO.BIN edited.png OPO_translated.BIN --offset 0x103f0
```

- `translate_opo.py` is the reference renderer for the mission names — copy
  its approach (condense horizontally to the fixed width, pick the tallest
  height that fits the RLE span) for your language.
- `build_stso_inplace.py` rebuilds the STSO menu sprites in place.
- `translate_syso.py` / `translate_gvro12.py` handle the system and
  victory-screen text sprites.

The sprite tables (which offset/width/height belongs to which sprite) are in
`GAM.BIN` — OPO at `0x301b8`, STSO at `0x32388`. See `tools/TOOLS.md` §2.2.

---

## 4. If your text doesn't fit (the tight-slot problem)

The English build already truncates on the tightest menu labels and unit
cards. The options, in increasing effort:

1. **Condense.** Render narrower glyphs (the English build condenses
   horizontally). Costs legibility.
2. **Abbreviate.** Shorter translation. Free.
3. **Widen the slot** where the table allows — for sprite text this means
   relocating streams and shifting every later stream in the container (the
   `build_opo_widen.py` / `repack_titles.py` path in the English build).
4. **Redo the font** with narrower glyphs so more characters fit the same
   pixel width.

This is the Session 5 design-note territory; the constraints are in
`tools/TOOLS.md` §5.

---

## 5. Checklist before you call it done

- [ ] `inject_text.py` reports `bad=0` and `size unchanged=True`.
- [ ] Spot-check a few patched offsets: text decodes, `00 FF` terminator
      intact, `FF` fill to the footprint (see the byte-dump check).
- [ ] Sprite streams: decoded length == `width × height` from the table.
- [ ] Boot in an emulator, reach the mission screen, a menu, and a dialogue
      box, and read your text in-game.
- [ ] You did **not** commit any extracted Japanese source.
