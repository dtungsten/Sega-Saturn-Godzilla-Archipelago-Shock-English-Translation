# Known Issues — v1.0.0

Things already known to be rough. Please don't report these as new bugs; report anything *not* on this list.

## Truncated in-game text

The game's text fields have fixed character budgets, and the English runs longer than the Japanese it replaced. The tightest slots are abbreviated to fit. These are known:

- **Status screen abbreviations:** `Att` / `Ran` / `Gro` / `Ant` / `Def` / `Acc` / `Spe` / `Durab` / `Ammo`. The manual's key explains them; the game strings themselves are cramped.
- **Main command words:** `Asst` / `Supt` / `Perf`.
- **Place-name slots:** the mission-name sprites are fixed-width, so long names are condensed or cut. A 4-character slot truncates `Sapporo` to `Sapp` and `Kyoto` to `Kyot` the same way the Japanese did.

Some of the text sprites aren't very pretty. They're legible; they could use work.

## Font descenders

The game's font is a 12×12 1bpp atlas (`KANJI.BIN`, 4468 glyphs). Latin lowercase sits on a baseline at row 10, leaving exactly one pixel row below it, so the descenders on `g`, `j`, `p`, `q`, `y` (and the tail of `Q`) are one-pixel stubs. This is the original font's design, not a translation artifact — the cell has no room for a real descender. Fixing it would mean redrawing the whole Latin glyph set smaller (moving the baseline up so descenders fit inside the 12 px) and changing how the game lays out text to match. A whole-character-set job, not a patch.

## Video subtitles

- The **intro** is timed (SRT).
- The **ending** is untimed narration only — no SRT timings yet. See `ENDING_SCRIPT.md`.

## Not a bug

- The patch applies only to a clean copy of the original Japanese disc (GS-9050). Applying it to an already-patched image will fail.
- The SHA256 in the README is for the `v1.0.0` release asset `GODZILLA_1.0.0.ssp`, which is byte-identical to `GODZILLA_0.11.2.ssp` in the tree.
