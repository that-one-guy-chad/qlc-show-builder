# Garage rig (worked example)

A complete rig written by hand: `rig.json`, a rich starter file (`Garage Starter.qxw`, 105 scenes), `SCENE_LIBRARY.md` and `DMX_GUIDE.md`. To use it for building, copy this folder to `rig/` at the repo root. Everything below is specific to this rig.

# Garage light shows — how the builder works

Timed Q Light Controller Plus (QLC+) song shows for the rig. Each song is a folder: audio, a CSV light map, and a `.qxw` built from a shared scene library (`Garage Starter.qxw`).

The builder does not edit the starter file. It copies it into a new song folder, strips the demo audio and show, keeps the fixture patch, library, and Virtual Console, then adds song-specific scenes and a Show timeline.

## What a build needs

1. **Show title** — song folder name, `.qxw` name, and Show name.
2. **Tempo (BPM)** — only to turn CSV measure numbers into milliseconds. Assume 4/4 unless told otherwise. The file that ships uses a **time** timeline (milliseconds), not a BPM grid.
3. **Audio file** — lives next to the `.qxw`. QLC+ 5.x links it by filename only (not an absolute path).
4. **CSV light map** — one row per change, six fixture lanes, plus notes. Repeats are rows inside the CSV.

Before anything is written, the map is expanded (repeats applied), unclear cell wording is checked, and the full table is confirmed. Then the song folder is created and the show is built.

Finished song folder:

```text
shows/<Show Title>/
  <Show Title>.qxw
  <audio filename>
  <csv filename>
```

Template (read-only): `Garage Starter.qxw`

## DMX patch (Universe 1)

Three fixtures. QLC stores addresses **0-based** (address `0` = DMX channel 1). Numbers below are **1-based DMX**.

| Label | Fixture in the show file | Mode | DMX start | Channels |
|-------|--------------------------|------|----------:|----------|
| CS1 | ColorStrip Mini 1 - Ceiling | 4-CH | 1 | 1–4 |
| Aux | ColorStrip Mini 2 - Aux | 4-CH | 5 | 5–8 |
| GB | GigBAR 2 - Ceiling | 23CH | 17 | 17–39 |

Channels **9–16** are unused. GigBAR relative channel *n* is absolute DMX **16 + n**.

| DMX | Fixture | Relative | What it drives |
|----:|---------|---------:|----------------|
| 1–4 | CS1 | 1–4 | Ceiling strip: mode, then R / G / B (or speed / strobe, depending on mode) |
| 5–8 | Aux | 1–4 | Aux strip, same 4-channel map as the ceiling strip |
| 17–21 | GigBAR | 1–5 | Par 1: R, G, B, UV, dimmer/strobe |
| 22–26 | GigBAR | 6–10 | Par 2: R, G, B, UV, dimmer/strobe |
| 27–29 | GigBAR | 11–13 | Derby 1: color, strobe, rotation |
| 30–32 | GigBAR | 14–16 | Derby 2: color, strobe, rotation |
| 33–35 | GigBAR | 17–19 | Laser: color, strobe, rotation |
| 36–39 | GigBAR | 20–23 | Strobe pod: pattern, white dim, UV dim, speed |

The GigBAR is patched in **23-channel** mode only. The fixture also has 11CH and 3CH modes; those are not used.

Pars, derbies, laser, and the strobe pod are one physical fixture and one QLC fixture (ID 1). The CSV still treats them as four separate lanes so each part can change on its own.

## CSV lanes

| Col | Header | What it controls | QLC fixture | Channels written |
|-----|--------|------------------|-------------|------------------|
| A | Measure | When the row happens, or a repeat / context row | — | — |
| B | Notes | Mood, section, intensity — context only | — | none |
| C | GB Pars | GigBAR pars | GigBAR (ID 1) | rel 1–10 (DMX 17–26) |
| D | GB Derby | GigBAR derbies | GigBAR (ID 1) | rel 11–16 (DMX 27–32) |
| E | CS Ceiling | Ceiling ColorStrip | CS1 (ID 0) | all 4 (DMX 1–4) |
| F | CS Aux | Aux ColorStrip | Aux (ID 2) | all 4 (DMX 5–8) |
| G | Laser | GigBAR laser | GigBAR (ID 1) | rel 17–19 (DMX 33–35) |
| H | GB Strobe | GigBAR strobe pod | GigBAR (ID 1) | rel 20–23 (DMX 36–39) |

Notes never become cues. A blank cell means **leave that lane as it was**. Only a filled cell changes that part. `off` on one lane zeros only that lane (laser off does not black out the pars).

A whole number in column A is the **downbeat** of that measure (`4` means `4.1`). Decimals are divisions inside the measure (`4.2`, `4.3`, `4.4` in 4/4). Finer hits use `measure.beat.subdivision` (for example `7.2.3`).

### Repeats

A repeat is its own row, with the instruction in column A and the other columns blank:

```text
3x repeat m4-8
```

That copies measures 4 through 7 (half-open range: start at 4, stop before 8) three extra times, beginning at measures 8, 12, and 16. `1x repeat m4-8` pastes once, starting at 8. Offsets inside the block are kept (`5.3` becomes `9.3` when the block is 4 measures long). Repeat rows are not cues.

## From a cell to a look

Each filled lane cell becomes **one scene** (or a chaser, for a ramp) that writes **only that lane’s channels**, then sits on that lane’s Show track.

- **`SC…`** (optional space or colon) looks up a preset in the scene library and copies its values, then drops any GigBAR channels outside this lane. Library presets often zero the rest of the bar; filtering stops one lane from wiping the others.
- **Plain words that match a preset** (`red`, `off`, `both slow`, `strobe fast`) use the same library.
- **Anything else** (a dim level, a mixed color, a chase, a specific strobe rate) is built from the DMX channel tables for that lane only.

Stock colors are Red, Green, Blue, Yellow, Magenta, Cyan, White. Typical preset names:

| Lane | Examples |
|------|----------|
| CS Ceiling | `CS Red`, `CS White Dim`, `CS1 Off` |
| CS Aux | `Aux Red`, `Aux Off` |
| GB Pars | `GB Pars Red` |
| GB Derby | `GB Derby Red`, `GB Derby Red - Rotate` |
| Laser | `Laser - Red`, `Laser - Both - Slow`, `Laser - Green - Fast` |
| GB Strobe | `Strobe`, `Strobe Fast`, `Strobe Slow`, `StrobePickup` |

Whole-bar presets (`GB Full Red`, full `GB Off`, `Blackout`) are not used for a single lane. An “off” on one column zeros only that column’s channels.

ColorStrips default to RGB mix (mode channel around 215, then red / green / blue). Pars use color channels plus a dimmer of 127 for full level with no strobe. Derby and laser colors use the middle of each color band.

Scenes are named so they sort in Function Manager:

```text
04 - GB Pars (red)
05 - GB Derby (red - rotate)
07.2.3 - Laser (both slow)
```

The measure number is zero-padded. The cell text in the name is capped at 30 characters.

A continuous change (“morph red to blue over these measures”) is a **chaser**: a start scene, an end scene, and a single-shot crossfade that spans that time. A normal scene is a snapshot; its fade only ramps into the look, then holds.

## Timing and the Show

BPM converts measures to milliseconds. At 150 BPM a beat is 400 ms and a 4/4 measure is 1600 ms, so measure 3 starts at 3200 ms and `3.2` starts at 3600 ms.

```text
beat_ms    = 60000 / BPM
measure_ms = 4 * beat_ms
start_ms   = (measure - 1) * measure_ms + (division - 1) * (measure_ms / 4)
```

The Show is stored as `TimeDivision Type="Time"`. Cue start and length are milliseconds. Each cue on a track lasts until the next cue **on that same track**. The last cue on a track holds a few measures past the end of the audio.

Show Manager always has these tracks, even if a column is empty in the CSV:

| Track | Contents |
|------:|----------|
| 0 | Audio, from time 0 |
| 1 | GB Pars |
| 2 | GB Derby |
| 3 | CS Ceiling |
| 4 | CS Aux |
| 5 | Laser |
| 6 | GB Strobe |

Two lanes can change at the same moment; they are separate tracks, not one combined cue.
