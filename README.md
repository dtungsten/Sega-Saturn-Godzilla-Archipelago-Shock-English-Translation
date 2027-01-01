# Godzilla: Archipelago Shock — English Translation

Translation note: This patch was produced with the assistance of AI, including Rhodes (askrhodes.com), ChatGPT, Gemini for reverse image search and Google Lens, and possibly Claude for additional research. AI was used for translation drafts and technical work; the Japanese-to-English translation was drafted by the AI and reviewed by a non-fluent human for sense, consistency, and English quality. It has not been independently verified by a fluent Japanese speaker - corrections are welcome. Only the intro video in `video/intro_script.md` has been reviewed by a Japanese speaker.

## How to apply

Use Sega Saturn Patcher to apply this patch to a clean copy of the original Godzilla: Archipelago Shock disc image. Do not apply it to an already-patched image.

## Verify

SHA256 — `aba281f7037a3aada002f6b649774e3b523b14d7bd4f6a09e760caa74b00efc0`. This is the `GODZILLA_1.0.0.ssp` inside the `v1.1.0` release zip, which is byte-identical to `current_release/GODZILLA_1.0.0.ssp` in the repo tree. See `tools/manifest.txt` to verify the patched files.

## Source

Requires the original Japanese Saturn disc (GS-9050). Patches only; no copyrighted game files are included.

## Repo contents

- `current_release/` — the four files that ship in the release bundle: `GODZILLA_1.0.0.ssp` (the patch), `Godzilla manual English.txt`, `intro_script.txt`, `ending_script.txt`.
- `old_releases/` — earlier patch versions, kept for reference: `GODZILLA_0.8.0.ssp`, `GODZILLA_0.10.0.ssp`, `GODZILLA_0.11.0.ssp`, `GODZILLA_0.11.1.ssp`.
- `tools/` — the scripts that build the patch, plus `tools/TOOLS.md` (the toolchain map), `tools/MANIFEST.md` (the full translation ledger), `tools/manifest.txt` (MD5 of every patched file), and `tools/OPO_TOOL_README.md`.
- `video/` — the video side: `intro_script.md` / `ending_script.md` (timed narration), `DM2.srt` / `ENDING.srt` (ready-made English subtitles), `RECREATING_VIDEOS.md` (how to rebuild the intro and ending from source footage), and the rebuild scripts `movie_tools_godzilla.py` and `credits_scroll.py`.
- `CONTRIBUTING.md` — how to add a new language (Greek/Russian render with no new glyphs; accented Latin and CJK need glyph work).
- `KNOWN_ISSUES.md` — the known-rough list (truncated text, descenders, sprites).
- `PLAYTEST.md` — the playtest call, if you want to help test.

Releases: `v1.1.0` (zip with `GODZILLA_1.0.0.ssp`, `Godzilla manual English.txt`, `intro_script.txt`, `ending_script.txt`), `v1.0.0` (`GODZILLA_1.0.0.ssp`, plus `Godzilla_Manual_English.txt`, `VIDEO_SCRIPT.md`, `ENDING_SCRIPT.md` attached as separate files), `v0.11.1`, `v0.11.0`, `v0.10.0`, `v0.8.0`.

## Building from source

`tools/` holds the pipeline. The current English build was produced by these scripts; new languages should use `extract_text.py` + `inject_text.py` for GAM text instead of the older `patch_gam_*.py` patchers.

- GAM text: `extract_text.py` (dump every 00 FF-delimited record to a TSV), `inject_text.py` (encode a translation column back in, pitch-matched, footprint-fixed).
- OPO sprites: `opo_tool.py` (list/extract/insert the 55 RLE image streams), `translate_opo.py`, `build_opo_widen.py`, `repack_titles.py`.
- STSO menu: `build_stso_inplace.py`.
- SYSO / GVRO: `translate_syso.py`, `translate_gvro12.py`.
- Backgrounds: `bg_tool.py` (tilemap extract/insert for OP.BIN and the BG/STBK family).
- SMAP speaker names: `patch_names.py`.

See `tools/TOOLS.md` for the full walkthrough and the hard constraints (fixed footprints, fixed sprite widths, the 12×12 1bpp font atlas).

## Rebuilding the videos

The intro and ending movies are documented in `video/RECREATING_VIDEOS.md`: the clip tables (film, timestamp, speed, release), the timed narration (`video/intro_script.md`, `video/ending_script.md`), and the ready-made English subtitles (`video/DM2.srt`, `video/ENDING.srt`). The rebuild scripts are `video/movie_tools_godzilla.py` (build a Saturn CPK from a modern source) and `video/credits_scroll.py` (render the ending credits roll).

## Thanks to

VideoGameEsoterica for suggesting the idea. Mark Fox, AutisticActuary, ChatGPT, and Gemini reverse image search for source material research assistance. Another unnamed individual for translation help, and anything else I forgot.
