# Recreating the Intro and Ending Videos

The intro and ending movies were rebuilt from modern film sources and burned-in
English subtitles, then re-encoded to the Sega Saturn's FMV format so the
original game plays them unchanged. This file is the how-to for anyone who
wants to rebuild them in another language or for personal use.

Two things are needed: the **clip sources** (which film, which timestamp) and
the **tools** (which turn a modern source + subtitle file into a Saturn CPK, and
which render the credits roll).

> The original game's video is copyrighted. Nothing here redistributes film
> footage. You supply your own copies of the films and your own translation.

---

## 1. Tools

### `movie_tools_godzilla.py` — build a Saturn FMV (CPK) from a modern source

Language-agnostic. Point it at any upscaled source video plus a subtitle file
and it produces a Saturn-playable `LANG.CPK`.

```
python3 movie_tools_godzilla.py SOURCE.mp4 JP.CPK OUT.CPK SUBTITLES.srt
```

- `SOURCE` — upscaled source video (mp4/…), 304×160 output is downscaled from it.
- `JP.CPK` — the Japanese original CPK; its audio track is reused verbatim and
  its container layout is cloned (version 1.08, timebase 30, audio-first).
- `OUT.CPK` — the output CPK.
- `SUBTITLES.srt` — optional; omit if the source already has subtitles burned in.
- `--fps 30` / `--interpolate` — smoother output (source is natively 15 fps).
- `--bitrate` — nominal hint only; the ffmpeg Cinepak encoder is fixed-quality.

The module docstring documents the Saturn hardware constraints it respects
(2× CD-ROM read speed ~2.46 Mbit/s, 4-byte Cinepak chunk alignment, 2-strip
frames) — read it before changing anything.

### `credits_scroll.py` — render the ending credits roll

Renders the credits scroll at 1920×1080 (scales down to 304×160 like the film
clips): white text on black, scrolling up at 20 px/s in Saturn pixels, 15 fps.

```
python3 credits_scroll.py ending_credits_en.mp4
```

The credit names and layout are the `LINES` list at the top of the script —
edit it for your language. The y-positions are the original 304×160 block
coordinates.

---

## 2. Intro montage — clip sources

The story intro is a montage of 29 clips drawn from three Godzilla films. Each
clip is listed below in montage order with its source film, the point in the
film it comes from, and the speed the montage plays it at.

**Timestamps are sufficient to find the clip, not to pin down the exact frame.**
They were read out of a kdenlive project file: each clip's in-point on the
timeline multiplied by its playback speed gives the source time. They will
land you on the clip, but the exact frame may be a little before or after the
timestamp, and may or may not be the exact beginning or end of the source
clip. A different release of the same film will have the clip at a different
point.

The **Montage** column is where the clip sits in the intro video itself
(mm:ss.ff, 30 fps) — useful for checking a walkthrough against the table.

| # | Film | Timestamp | Montage | Speed | Release | Notes |
|---|------|-----------|---------|-------|---------|-------|
| 01 | Godzilla (1954) | 18:27 | 0:00.00 | 1x | Criterion Japanese cut | Fades in; ocean shot dissolves to island shot (both within the source clip); fades out |
| 02 | Godzilla (1954) | 2:54 | 0:10.03 | 1.41x | Criterion Japanese cut | pops in and then brightens a bit, a white wave across the screen |
| 03 | Godzilla (1954) | 14:43 | 0:12.73 | 1x | Criterion Japanese cut | Light to dark fade in to storm-ravaged village contains 3 shots |
| 04 | Godzilla (1954) | 34:31 | 0:23.57 | 1x | Criterion Japanese cut | jump to newspaper press clip 3 shots zooming in on the last press, dissolving out |
| 05 | Godzilla (1954) | 48:14 | 0:27.80 | 1x | Criterion Japanese cut | dissolving in on zooming out newspaper, crossfade/dissolve to next clip |
| 06 | Godzilla (1954) | 18:40 | 0:29.77 | 1.51x | Criterion Japanese cut | dissolve/cross fade in to walking through the devastated village cut to a different walking shot, Fades out |
| 07 | Ebirah, Horror of the Deep (1966) | 1:25:43 | 0:37.10 | 1x | Criterion Japanese cut | No fade in, a white wash effect that fades circularly is overlaid on the explosion to make it look more nuclear. crossfade to |
| 08 | Godzilla (1954) | 20:45 | 0:44.20 | 1x | Criterion Japanese cut | cross fade in to Trilobite cut to |
| 09 | Godzilla (1954) | 22:33 | 0:46.63 | 0.53x | Criterion Japanese cut | Godzilla looking over the hill dissolve to |
| 10 | Godzilla (1954) | 24:20 | 0:49.97 | 0.73x | Criterion Japanese cut | Godzilla on screen in the meeting hall cut to |
| 11 | Godzilla (1954) | 46:19 | 0:55.23 | 1.25x | Criterion Japanese cut | Nighttime shot of Godzilla coming ashore in the city |
| 12 | Godzilla (1954) | 47:07 | 1:02.93 | 1x | Criterion Japanese cut | Cut to Godzilla with train car in his mouth, this pops in but brightens up over a couple of frames |
| 13 | Godzilla (1954) | 46:53 | 1:06.50 | 1x | Criterion Japanese cut | Cut to train cars blowing up and crashing. Scene is darker and dissolves into another scene fading in |
| 14 | Godzilla (1954) | 50:03 | 1:09.46 | 1x | Criterion Japanese cut | Tanks rolling out of a base dissolves to |
| 15 | Godzilla (1954) | 50:27 | 1:11.80 | 1.11x | Criterion Japanese cut | Jeeps rolling out of the same base, dissolves to tanks crossing a bridge, dissolves to another moving tank shot, repeated (maybe a different tank but it's probably a repeated shot) , fades out and dissolves to |
| 16 | Godzilla (1954) | 55:45 | 1:22.83 | 1.06x | Criterion Japanese cut | dissolve and fade in to machine gun nest at night, several shots of wheel mounted artillery shooting at Godzilla in power lines, ending with a tail swipe |
| 17 | Godzilla (1954) | 59:28 | 1:42.46 | 1.26x | Criterion Japanese cut | cut to Godzilla marching into the city at night, buildings in flames, possibly along a railway, being shot at by artillery |
| 18 | Godzilla (1954) | 1:06:28 | 1:53.86 | 1.41x | Criterion Japanese cut | dissolve to shot looking under a bridge across the river at buildings in flames, which dissolves into a similar bridge shot, which dissolves into a shot looking over the bridge, which cuts to a wider shot of Godzilla between the trestle areas of a bridge or bridges and fades and dissolves to |
| 19 | Godzilla (1954) | 37:36 | 2:05.43 | 1x | Criterion Japanese cut | dissolving in fading in car driving to Serizawa's Scientific Research Institute, dissolves into the sign |
| 20 | Godzilla (1954) | 40:39 | 2:13.16 | 1x | Criterion Japanese cut | Dissolves from sign into the lab, panning across the lab, very quick dissolve to |
| 21 | Godzilla (1954) | 41:37 | 2:22.33 | 1x | Criterion Japanese cut | Dissolving in to fish in tank, we see a pellet drop quick dissolve to |
| 22 | Godzilla (1954) | 1:12:15 | 2:24.03 | 1.35x | Criterion Japanese cut | Tiny silver ball releasing a gas in the tank, fish swim around with bubbles and quickly turn to fish skeletons |
| 23 | Godzilla (1954) | 1:12:33 | 2:35.96 | 1.16x | Criterion Japanese cut | dissolve to more fish skeletons |
| 24 | Godzilla (1954) | 1:24:58 | 2:40.40 | 2.22x | Criterion Japanese cut | Dissolve to ships at sea |
| 25 | Godzilla (1954) | 1:26:59 | 2:41.50 | 1x | Criterion Japanese cut | Oxygen Destroyer on deck, opening trunk; wipe in over the ships |
| 26 | Godzilla (1954) | 1:31:43 | 2:43.10 | 1.07x | Criterion Japanese cut | Oxygen Destroyer resting at the bottom of the sea, oxygen destroyer activates |
| 27 | Godzilla (1954) | 1:32:01 | 2:55.20 | 1.27x | Criterion Japanese cut | clip transition is imperceptible, Godzilla flailing around in the bubbles |
| 28 | Godzilla (1954) | 1:34:04 | 3:06.40 | 1x | Criterion Japanese cut | More Godzilla flailing and falling to the bottom of the sea, fade out |
| 29 | Godzilla vs. King Ghidorah (1991) | 1:39:51 | 3:14.03 | 1.14x | Japanese Blu-ray | Fade in, Godzilla is reawakened. Fades out |

There is a short black gap in the montage about 0.9 s before clip 29 (~3:13),
where the montage fades to black and back in at the next clip. Clip 24 (ships)
runs 2:40.40–2:43.77. Clip 25 (Oxygen Destroyer on deck) comes in over it at the
wipe, 2:41.50, and runs to 2:44.13.

### Sourcing

All intro clips were found by hand. The Ebirah, Horror of the Deep clip was
found by AutisticActuary and the Godzilla vs. King Ghidorah clip was found by
Mark Fox.

---

## 3. Ending montage — clip sources

The ending sequence opens with a montage of 13 clips drawn from Godzilla films
spanning 1954 to 1993. Each clip is listed below in montage order with its
source film, the point in the film it comes from, and the speed the montage
plays it at.

**Timestamps are exact for the materials used but may vary.** Each clip's
timeline in-point multiplied by its playback speed gives the source time. The
Release column names the release each clip was taken from. A different release
of the same film will have the clip at a different point.

| # | Film | Timestamp | Montage | Speed | Release | Notes |
|---|------|-----------|---------|-------|---------|-------|
| 01 | Godzilla (1954) | 57:17 | 0:00.00 | 0.75 | Criterion Japanese cut | Starts a few frames into the clip and fades in — opens the montage |
| 02 | Return of Godzilla (1984) | 1:01:32 | 0:10.40 | 0.7807 | Kraken Releasing Blu-ray (2016), English dub | Godzilla punching a skyscraper |
| 03 | Return of Godzilla (1984) | 1:15:21 | 0:14.83 | 1.2925 | Kraken Releasing Blu-ray (2016), English dub | Godzilla passing out into a skyscraper |
| 04 | Return of Godzilla (1984) | 1:15:51 | 0:20.73 | 1.40 | Kraken Releasing Blu-ray (2016), English dub | Super X flying towards passed out Godzilla; fades out — closes the first act |
| 05 | Godzilla vs. Mechagodzilla II (1993) | 29:49 | 0:25.03 | 0.4166 | Sony DVD, English dub | Godzilla attacking a refinery; fades in — opens the next act. The montage uses an earlier take in which the cracking stack has not yet blown up. |
| 06 | Godzilla vs. King Ghidorah (1991) | 1:20:45 | 0:29.33 | 2.7969 | Japanese Blu-ray | People running in front of the Sapporo clock tower |
| 07 | Godzilla vs. King Ghidorah (1991) | 1:22:14 | 0:30.30 | 1.3043 | Japanese Blu-ray | Godzilla knocking over the Sapporo TV tower |
| 08 | Godzilla vs. Mechagodzilla II (1993) | 45:14 | 0:31.80 | 1.5293 | Sony DVD, English dub | Godzilla knocking over Kyoto tower |
| 09 | Godzilla vs. King Ghidorah (1991) | 49:30 | 0:36.70 | 0.7094 | Japanese Blu-ray | Ghidorah flying over town with a burnt out domed building in the foreground |
| 10 | Godzilla (1954) | 1:05:12 | 0:42.73 | 0.5116 | Criterion Japanese cut | Godzilla is attacking the Diet Building; starts a few frames into the clip and fades out — closes the act |
| 11 | Godzilla vs. Mechagodzilla II (1993) | 1:42:41 | 0:54.03 | 0.2410 | Sony DVD, English dub | Extreme close-up of Godzilla's face; fades in — opens the final act |
| 12 | Godzilla vs. Mechagodzilla II (1993) | 1:42:56 | 0:59.93 | 0.3983 | Sony DVD, English dub | Godzilla turning toward the sea |
| 13 | Godzilla vs. Mechagodzilla II (1993) | 1:43:41 | 1:15.30 | 0.4065 | Sony DVD, English dub | Godzilla walking off into the sea; fades out — closes the montage |

### Sourcing

Clips were identified by reverse image search, with help from Gemini and ChatGPT, and several were found by hand.

### Note for a high-resolution remake

A 1080p version for a decompilation port is conceivable: the Saturn video is
304×160, so any modern source is a downscale. Whoever picks that up should
locate clips by scene content rather than by these timestamps, since the
timestamps are release-dependent.

---

## 4. Putting it together

1. Assemble the montage from the clips in the tables above, in order, at the
   listed speeds. The tables describe what the original Saturn montage does
   with the source footage; reproduce it in your own editor.
2. Burn your language's subtitles in — `intro_script.md` and `ending_script.md`
   carry the timed narration. Ready-made English SRTs are `video/DM2.srt` and
   `video/ENDING.srt`, named for the CPK files they go with. Render an `.ass`
   at the frame height so the font lands pixel-exact (see the
   `movie_tools_godzilla.py` docstring).
3. Render the credits roll with `credits_scroll.py` (edit `LINES` for your
   language).
4. Encode to a Saturn CPK with `movie_tools_godzilla.py`, reusing the Japanese
   CPK's audio and container layout.
