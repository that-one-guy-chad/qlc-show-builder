# Build a QLC+ show

Agent-neutral instructions. Any coding agent can follow them. Paths are relative to the repo root.

**Prerequisite:** `rig/rig.json` must exist. If it doesn't, do [SETUP_RIG.md](SETUP_RIG.md) first. The rig defines the lanes (CSV columns, Show tracks, channel filters) and the preset library; nothing here is tied to particular fixtures. (A finished sample rig is in `examples/garage-rig/`.)

Build one song show from **audio + CSV** using the rig's starter file.

## Inputs (collect once, then build)

1. **Show title**: song folder, `.qxw` and Show name.
2. **BPM**: used only to convert measures to milliseconds (4/4 unless told otherwise).
3. **Audio file**: a path (or attachment).
4. **CSV light map**: a path (or attachment). Format: [CSV_FORMAT.md](CSV_FORMAT.md). Repeats are rows inside the CSV; never ask for them separately.

If something is missing, ask once.

## Files

| Item | Path |
|------|------|
| Rig | `rig/rig.json` |
| Starter (read-only) | the one `rig/*Starter.qxw` |
| Preset catalog | `rig/SCENE_LIBRARY.md` |
| Song folder | `shows/<Show Title>/` holding `<Show Title>.qxw`, the audio and the CSV |

Never edit the starter in place. Never overwrite an existing song folder without asking.

## Workflow

```
- [ ] Read rig/rig.json; confirm the CSV header matches (Measure, Notes, then lanes in order); ask if not
- [ ] Expand the CSV: python3 tools/expand_csv.py <csv> --bpm <BPM>
- [ ] Ask about unclear cell values (batched, one message) and WAIT
- [ ] Show the expanded table for confirmation and WAIT for the user's OK
- [ ] Create shows/<Show Title>/, copy audio + CSV in
- [ ] Copy the starter to <Show Title>.qxw; add Audio, SHOW scenes, the Show
- [ ] python3 tools/validate_qxw.py "shows/<Show Title>/<Show Title>.qxw"
- [ ] Report paths, measure_ms, column->lane map, repeats applied, cue sheet
```

**Do not create the song folder or write the `.qxw` until the clarifications are answered and the user approved the table.**

## Clarify cell values

After expanding (and before the confirmation table), review every distinct non-blank **lane** cell and ask where intent is unclear, using that row's Notes. Ask about:

- free-text looks, especially timing/FX words (`pulses`, `flash`, `fade`, `strobe`, `chase`, `ramp`, `morph`)
- intensity words (`bright`, `dim`, `down but not off`) without levels
- colors or effects with no matching preset in that lane's library
- anything with more than one reasonable reading

A cell that resolves exactly to a library preset needs no question. Continuous changes become Chasers (below); ask once if start, end or duration is unclear.

## Confirm the map

Render the **expanded** map as a table (Measure, ms, Notes, each lane), plus any `context` line and a one-line list of applied repeats (`repeat m4-8 3x -> 8, 12, 16`). Notes are shown for review only. Then ask the user to confirm or correct.

## Building each lane cell

Process rows in time order. Each non-blank lane cell becomes **one Scene** (or a Chaser for a ramp/morph) that writes **only that lane's channels** (`rig.json` `channels` for the lane, 1-based relative, written as 0-based `FixtureVal` indices).

1. **Resolve:** a cell naming a library preset (`red`, `SC Red - Rotate`) copies that preset's values for the lane. `off` is all of the lane's channels at 0. Anything else is built from the lane's `roles`, `on`, `colors`, `variants` and, for custom values, the fixture's channel table (`python3 tools/rig.py inspect "<Mfr>" "<Model>" --caps`). Do not search the web for DMX charts.
2. **Filter:** write only the lane's channels, so a change on one lane never zeros another. Respect the lane's `constraints`.
3. **Name** it in folder `SHOW` (`Path="SHOW"`): `MM - <short> (<cell>)`, measure zero-padded to 2 digits (`04`, `07.2.3`), cell text cut at 30 characters plus `...`. Never include blank lanes or Notes in the name.
4. **ID:** next free Function ID above the starter's maximum.
5. **Place** it on that lane's Show track at `StartTime` (ms). `Duration` runs to the next cue **on the same track**; the last cue on a track holds a few measures past the end of the audio (not minutes).

Same `StartTime` on different tracks is normal.

### Ramps and morphs

A Scene's `FadeIn` only ramps into the look, then holds, so it can't morph. For a continuous change over a known time, build a **Chaser**:

- `Direction=Forward`, `RunOrder=SingleShot`, `SpeedModes` Common
- two Scenes (start look, end look; SHOW folder, lane-filtered)
- steps: start scene, then end scene with the morph length (ms) as the step `FadeIn`/`Hold`
- place the **Chaser** on the lane's track (ms times)

```xml
<Function ID="N" Type="Chaser" Name="22 - GB Pars (cyan to red)" Path="SHOW">
 <Speed FadeIn="0" FadeOut="0" Duration="0"/>
 <Direction>Forward</Direction>
 <RunOrder>SingleShot</RunOrder>
 <SpeedModes FadeIn="Common" FadeOut="Common" Duration="Common"/>
 <Step Number="0" FadeIn="0" Hold="1" FadeOut="0">START_SCENE_ID</Step>
 <Step Number="1" FadeIn="3200" Hold="0" FadeOut="0">END_SCENE_ID</Step>
</Function>
```

Don't write only the end Scene and expect interpolation.

## Audio, tracks and timing

```
beat_ms    = 60000 / BPM
measure_ms = 4 * beat_ms
start_ms   = (measure - 1) * measure_ms + (division - 1) * (measure_ms / 4)
```

`tools/expand_csv.py` computes this. Measure forms and repeats: [CSV_FORMAT.md](CSV_FORMAT.md).

**Audio function** (get the duration in ms with `afinfo` or `ffprobe`):

```xml
<Function ID="A" Type="Audio" Name="my-song.mp3">
 <TempoType>Time</TempoType>
 <Speed FadeIn="0" FadeOut="0" Duration="DURATION_MS"/>
 <RunOrder>SingleShot</RunOrder>
 <Source>my-song.mp3</Source>
</Function>
```

`Source` is the **bare filename** of a file in the same folder as the `.qxw` (QLC+ 5.x linking). Never an absolute path or Desktop/Downloads.

**Show function**:

```xml
<Function ID="S" Type="Show" Name="My Song">
 <TimeDivision Type="Time"/>
 <Track ID="0" Name="Audio" isMute="0">
  <ShowFunction ID="A" StartTime="0" Duration="DURATION_MS" Color="#608053"/>
 </Track>
 <Track ID="1" Name="LANE 1 COLUMN" isMute="0">
  <ShowFunction ID="..." StartTime="4800" Duration="1600" Color="#c0c000"/>
 </Track>
 ...one Track per rig lane, in rig order, even if the lane is empty...
</Function>
```

- Always `TimeDivision Type="Time"` and millisecond times. Never `BPM_4_4` or beat units.
- Track 0 = Audio; tracks 1..N = the rig's lanes in `lanes[]` order, named by `column`. **Never omit an empty lane.**
- Keep the starter's Function IDs; keep fixtures, universes and Virtual Console.
- Set `<Creator><Version>` to the installed QLC+ version if known, and `CurrentWindow="ShowManager"`.
- Pretty-print the XML. Prefer a short script over hand-editing.

## Done means

Clarifications answered; table confirmed; the song folder holds audio, CSV and `.qxw`; `validate_qxw.py` prints OK; the report lists paths, `measure_ms`, the column-to-lane map, repeats applied and the cue sheet.

Don't commit, push, or touch live DMX unless asked.
