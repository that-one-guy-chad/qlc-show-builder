# CSV light map format

One row per change. Columns are `Measure`, `Notes`, then **one column per lane in `rig/rig.json`**, in that order (the blank template in `rig/light_map_template.csv` has the right header). Other columns are fine only if the user confirms how they map.

| Column | Meaning |
|--------|---------|
| Measure | When the row happens, or a repeat / `context` row |
| Notes | Mood, section, intensity: context for the person and the agent. Never becomes a cue |
| each lane | The look for that lane at that time |

**Blank = hold.** A blank lane cell leaves that lane as it was. Only a filled cell changes that lane. `off` zeros only that lane's channels.

## Measures

A whole number is the **downbeat** of that measure (`4` means `4.1`). `M.D` is division D of the measure (`4.2`, `4.3`, `4.4` in 4/4). Finer hits use `measure.beat.subdivision` (`7.2.3` = measure 7, beat 2, 3rd eighth). 4/4 is assumed.

## Repeats

A repeat is its own row, instruction in column A, all other columns blank:

```text
3x repeat m4-8
```

Copies measures `[4, 8)` three more times starting at measures 8, 12 and 16. `1x repeat m4-8` pastes once, starting at 8. Offsets inside the block are kept (`5.3` becomes `9.3`). Repeat rows are not cues. Also accepted: `repeat m4-8 3x`.

## Context row

A row whose column A is `context` carries a global note (for example "assume full brightness unless stated"). It never becomes a cue.

## Cell values

- `SC <name>` or a plain preset word (`red`, `Red - Rotate`, `off`): looked up in `rig/SCENE_LIBRARY.md`, as `<lane short> <Color>[ - <Variant>]`.
- Free text (`dim`, `pulse`, `50% blue`, `ramp up`): the agent asks what is meant, then builds it from the lane's channels.
- A continuous change (`morph`, `ramp`, `fade over measures`) becomes a Chaser, not a static scene.

## Timing

BPM only converts measures to milliseconds:

```text
beat_ms    = 60000 / BPM
measure_ms = 4 * beat_ms
start_ms   = (measure - 1) * measure_ms + (division - 1) * (measure_ms / 4)
```

150 BPM: a beat is 400 ms, a measure 1600 ms, measure 3 starts at 3200 ms and `3.2` at 3600 ms. `python3 tools/expand_csv.py <csv> --bpm <BPM>` does all of this, including repeats.
