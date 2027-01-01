# Godzilla: Archipelago Shock — English Translation

Translation note: This patch was produced with the assistance of AI, including Rhodes (askrhodes.com), ChatGPT, Gemini for reverse image search and Google Lens, and possibly Claude for additional research. AI was used for translation drafts and technical work; the Japanese-to-English translation was drafted by the AI and reviewed by a non-fluent human for sense, consistency, and English quality. It has not been independently verified by a fluent Japanese speaker - corrections are welcome. Only the intro video in VIDEO_SCRIPT.md has been reviewed by a Japanese speaker.

## How to apply

Use Sega Saturn Patcher to apply this patch to a clean copy of the original Godzilla: Archipelago Shock disc image. Do not apply it to an already-patched image.

## Verify

SHA256 — `aba281f7037a3aada002f6b649774e3b523b14d7bd4f6a09e760caa74b00efc0`. This is the release asset `GODZILLA_1.0.0.ssp` (release `v1.1.0`), which is byte-identical to `GODZILLA_0.11.2.ssp` in the repo tree. See `manifest.txt` to verify the patched files.

## Source

Requires the original Japanese Saturn disc (GS-9050). Patches only; no copyrighted game files are included.

## Repo contents

- `GODZILLA_0.11.2.ssp` — current patch (Sega Saturn Patcher format), same bytes as the `v1.1.0` release asset `GODZILLA_1.0.0.ssp`.
- Releases: `v1.1.0` (`GODZILLA_1.0.0.ssp`, plus `Godzilla_Manual_English.txt`, `intro_script.txt`, `ending_script.txt` included in the zip), `v1.0.0` (`GODZILLA_1.0.0.ssp`, plus `Godzilla_Manual_English.txt`, `VIDEO_SCRIPT.md`, `ENDING_SCRIPT.md` attached as separate files), `v0.11.1`, `v0.11.0`, `v0.10.0`, `v0.8.0`.
- `GODZILLA_0.11.1.ssp`, `GODZILLA_0.11.0.ssp`, `GODZILLA_0.10.0.ssp`, `GODZILLA.ssp` — earlier versions, kept for reference.
- `manifest.txt` — MD5 of every patched file in the disc image.
- `MANIFEST.md` — the full translation ledger: every file touched, what was changed, and the current sync status.
- `TOOLS.md` — the toolchain map: file formats, every script, and how to use them.
- `CONTRIBUTING.md` — how to add a new language (Greek/Russian render with no new glyphs; accented Latin and CJK need glyph work).
- `intro_script.txt`, `ending_script.txt` — the intro and ending video scripts.
- `Godzilla manual English.txt` — the translated manual text.
- `KNOWN_ISSUES.md` — the known-rough list (truncated text, descenders, sprites).
- `PLAYTEST.md` — the playtest call, if you want to help test.
- `tools/` — the scripts that build the patch.
- `video/` — the subtitle and script info for the videos.

## Building from source

`tools/` holds the pipeline. The current English build was produced by these scripts; new languages should use `extract_text.py` + `inject_text.py` for GAM text instead of the older `patch_gam_*.py` patchers.

- GAM text: `extract_text.py` (dump every 00 FF-delimited record to a TSV), `inject_text.py` (encode a translation column back in, pitch-matched, footprint-fixed).
- OPO sprites: `opo_tool.py` (list/extract/insert the 55 RLE image streams), `translate_opo.py`, `build_opo_widen.py`, `repack_titles.py`.
- STSO menu: `build_stso_inplace.py`.
- SYSO / GVRO: `translate_syso.py`, `translate_gvro12.py`.
- Backgrounds: `bg_tool.py` (tilemap extract/insert for OP.BIN and the BG/STBK family).
- SMAP speaker names: `patch_names.py`.

See `TOOLS.md` for the full walkthrough and the hard constraints (fixed footprints, fixed sprite widths, the 12×12 1bpp font atlas).

## Thanks to

VideoGameEsoterica for suggesting the idea. Mark Fox, AutisticActuary, ChatGPT, and Gemini reverse image search for source material research assistance. Another unnamed individual for translation help, and anything else I forgot.
