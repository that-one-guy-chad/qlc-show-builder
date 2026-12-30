# QLC+ Show Builder

> Agent-neutral build instructions. Any coding agent (Claude Code, Codex, Cursor, Copilot, Gemini CLI, …) can follow this. Helper scripts: `tools/expand_csv.py` (repeats + ms times) and `tools/validate_qxw.py` (final check). Paths are relative to the repo root.

Build one song show from the Scene Starter library using **audio + CSV**.

## Inputs (collect once, then build)

Need all of:

1. **Show title** — song/dir/`.qxw`/Show name (e.g. `King and Crown`)
2. **Tempo (BPM)** — used only to convert CSV measure numbers → milliseconds (assume **4/4** unless told otherwise). The shipped Show uses **Time / ms**, not a BPM grid.
3. **Audio file** — a file path (or attachment, if your agent supports it)
4. **CSV file** — a file path (or attachment); light map (includes any repeats — see below)

If something is missing, ask once. **Do not ask for repeat directives** — they live in the CSV.

## Paths

| Item | Path |
|------|------|
| Template (read-only) | `templates/Scene Starter.qxw` |
| Song dir | `shows/<Show Title>/` |
| Show file | `shows/<Show Title>/<Show Title>.qxw` |
| Audio | `shows/<Show Title>/<audio filename>` |
| CSV | `shows/<Show Title>/<csv filename>` |
| DMX channel guide | `docs/DMX_GUIDE.md` |

Never edit `Scene Starter.qxw` in place. Keep each show's audio, CSV and `.qxw` together in its own folder under `shows/`.

## Workflow checklist

```
Progress:
- [ ] Resolve audio + CSV paths; confirm columns match expected layout (ask if headers differ)
- [ ] Ingest CSV (optionally `python3 tools/expand_csv.py <csv> --bpm <BPM>`; read Notes + optional global context); parse in-CSV repeat rows; expand map for review
- [ ] Ask clarifying questions about ambiguous / free-text cell values (use Notes) — WAIT
- [ ] Show confirmation table (Notes + full map including repeats) — WAIT for user OK
- [ ] Create song directory; move audio + CSV in
- [ ] Copy starter → <Show Title>.qxw; strip demo Audio/Show; keep library/fixtures/VC
- [ ] Build SHOW scenes from confirmed map (one scene per non-blank lane cell)
- [ ] Wire audio (Track 0) + always create Tracks 1–6 for columns C–H; place cues on those lanes (+ Combined if needed)
- [ ] Run `python3 tools/validate_qxw.py <show.qxw>`; check XML / unique IDs / cue count; TimeDivision=Time; times in ms
- [ ] Report paths + cue sheet
```

**Do not create the song directory, move files, or write the `.qxw` until:**
1. Cell-value clarifications are answered (or confirmed as fine), and
2. The user approves the confirmation table (or sends corrections).

## Clarify cell values before the plan

After ingesting the CSV (and applying repeats), **before** showing the confirmation table, review every unique non-blank **lane** cell value (not Notes) and ask clarifying questions where intent is unclear. Batch questions in one message. Use that row’s **Notes** (and any global context) when interpreting.

Ask when any of these apply:

- Free-text looks (not `SC…` presets), especially timing/FX language (`pulses`, `flash`, `fade`, `strobe`, `chase`, `ramp`, `morph`)
- Intensity language (`bright`, `dim`, `down but not off`) without levels
- Colors or FX that don’t map cleanly to a template preset for that lane
- Values that could mean more than one library look
- Anything you would otherwise have to guess

For clear `SC…` presets that resolve unambiguously for that lane, no need to ask.

**Ramps / morphs:** if the cell means a *continuous* change over time (e.g. “morph red→blue”, “ramp up”, “slow fade across these measures”), do **not** implement that as a static Scene — see [Ramps and morphs](#ramps-and-morphs) (use a Chaser). Ask once if the start look, end look, or duration is unclear.

Wait for answers (or “looks good / use your judgment”) before rendering the confirmation table.

## Confirm map before building

After clarifications, render a markdown table of the **expanded** light map, for example:

| Measure | Notes | GB Pars | GB Derby | CS Ceiling | CS Aux | Laser | GB Strobe |
|--------:|-------|---------|----------|------------|--------|-------|-----------|
| 4 | verse in | red | | blue | | | |
| 5 | | blue | red | off | | | |
| … | | | | | | | |

Include:

- Any **global Context** line (if a `context` row exists)
- Every measure that has a cue after expansion (original + repeated)
- Notes shown for human review (they do **not** create cues)
- Blank lane cells left blank (per-lane persistence still applies at build time)
- A short note listing applied repeats (e.g. `repeat m4-8 3x → also at 8, 12, 16`)

Then ask the user to confirm or correct. Only after approval continue with directory + show file creation.

## Repeat directives (in the CSV)

Repeats are **rows in the mapping CSV**, not a separate user prompt. Do not ask for them.

They appear in **column A** (Measure), with other columns blank, for example:

```text
3x repeat m4-8
1x repeat m20-24
```

Also accept the swapped form `repeat m4-8 3x` if present.

Meaning:

- Pattern **starts** at measure `A`
- Pattern **length** `L = B - A` (half-open range `[A, B)` → measures A … B−1)
- **`Nx`** = paste the pattern **N additional times**, starting at `A + L`, `A + 2L`, …, `A + N·L`

So:

| CSV cell (col A) | Extra paste starts |
|------------------|--------------------|
| `1x repeat m4-8` | `8` |
| `2x repeat m4-8` | `8`, `12` |
| `3x repeat m4-8` | `8`, `12`, `16` |
| `1x repeat m20-24` | `24` |

Copy all **lane** cells (and Notes if present) from each source measure `S` to destination `S + i·L` for `i = 1..N`. Preserve `x.y` offsets within the block (e.g. source `5.3` → dest `9.3` when `L=4`). If a destination measure already has a non-blank lane cell, ask before overwriting.

- Do **not** create a SHOW scene from a repeat row.
- Apply repeat rows in document order when expanding the map.
- List applied repeats in the confirmation step.

## Audio + CSV into song dir (after confirmation)

1. Create song dir if needed.
2. **Copy or move** audio and CSV into the song dir.
3. Audio duration via `afinfo` or `ffprobe` (ms).
4. Audio function:
   - `Name` = audio filename
   - `Source` = **relative filename only** (same folder as the `.qxw`) — required for QLC+ 5.x linking (e.g. `my-song.mp3`, not an absolute Desktop path)
   - `Duration` = ms, `RunOrder` = `SingleShot`
   - Prefer `<TempoType>Time</TempoType>` with `Speed` values in **ms**
5. Show Track 0: that audio at `StartTime="0"` with duration in **milliseconds**. Always create Tracks 1–6 for columns C–H (`GB Pars`, `GB Derby`, `CS Ceiling`, `CS Aux`, `Laser`, `GB Strobe`) even if unused (see Show XML).
6. Set `<Creator><Version>` to the installed QLC+ version when known (e.g. `5.2.2`).
7. Show timing: `TimeDivision Type="Time"` and ShowFunction times in **ms**. `BeatGenerator` may stay `Disabled` (Time shows do not need Internal BPM).
8. Write pretty-printed XML (QLC-style). After editing, confirm Audio + Show exist, `TimeDivision Type="Time"`, and cue `StartTime`/`Duration` are milliseconds (not beat units).

Do not leave `Source` on Desktop/Downloads.

## CSV light map

### Shape (canonical columns)

| Col | Header (typical) | Role |
|-----|------------------|------|
| **A** | Measure | Measure / `x.y` / repeat rows / optional `context` label |
| **B** | Notes | Per-measure context for interpreting that row — **not** a fixture lane |
| **C** | GB Pars | GigBAR pars only (rel CH1–10) |
| **D** | GB Derby | GigBAR derbies only (rel CH11–16) |
| **E** | CS Ceiling | ColorStrip Mini 1 - Ceiling (CS1) |
| **F** | CS Aux | ColorStrip Mini 2 - Aux |
| **G** | Laser | GigBAR laser only (rel CH17–19) |
| **H** | GB Strobe | GigBAR strobe pod only (rel CH20–23) |

- **Whole measure numbers are `x.1`:** a cell value like `4` means measure **4**, division **1** (start of the measure). Do not invent mid-measure hits unless the CSV uses `x.y`.
- **Measure divisions only when `x.y` is present:** `y` is the division within the measure (e.g. `4.1`, `4.2`, `4.3`, `4.4`). If only `x` is written, treat it as `x.1`.
- If headers differ from the table above, **ask once** to map columns before building.

Typical layout:

| | A | B | C | D | E | F | G | H |
|--|---|---|---|---|---|---|---|---|
| 1 | Measure | Notes | GB Pars | GB Derby | CS Ceiling | CS Aux | Laser | GB Strobe |
| 2 | 1 | intro hold | … | … | … | … | … | … |

### Notes vs context

- **Column B (Notes)** on a measure row is context for **that measure only** — mood, section, intensity feel, timing hints. Use it when clarifying and when synthesizing looks.
- Notes **never** create SHOW scenes or ShowFunctions.
- Optional: if a row has `A = context` (legacy global row), treat its Notes / B cell as **global** map context and surface it above the confirmation table. Do not place it on the timeline.
- Do **not** treat A on a `context` row as a measure number.

### Known fixtures / lanes

| CSV lane | Template fixture | Fixture ID | Channels written |
|----------|------------------|------------:|------------------|
| GB Pars | `GigBAR 2 - Ceiling` | 1 | rel **1–10** (0-based 0–9) |
| GB Derby | `GigBAR 2 - Ceiling` | 1 | rel **11–16** (0-based 10–15) |
| Laser | `GigBAR 2 - Ceiling` | 1 | rel **17–19** (0-based 16–18) |
| GB Strobe | `GigBAR 2 - Ceiling` | 1 | rel **20–23** (0-based 19–22) |
| CS Ceiling / CS1 | `ColorStrip Mini 1 - Ceiling` | 0 | all 4 CH |
| CS Aux | `ColorStrip Mini 2 - Aux` | 2 | all 4 CH |

Multiple lanes share GigBAR fixture ID **1**. Each lane still gets its **own** Show track and SHOW scenes so parts stay independently editable and persistent.

DMX channel maps (for looks **not** in the library): [DMX_GUIDE.md](DMX_GUIDE.md) (repo root). Do not search the web for these fixtures’ DMX charts.

### Persistence

**Per-lane** state persists through blank cells. A blank means “leave this lane as it was.” Only a non-blank cell in that lane changes that part at that measure.

Examples:

- GB Pars = `red`, GB Derby blank → change pars only; derbies / laser / strobe keep prior looks.
- Laser = `off` → zero laser channels only; do not black out pars/derbies/strobe.

Process rows in measure order. For each **non-blank lane cell**, create **one** SHOW Scene for that lane only and place it on that lane’s Show track (see Show XML).

### Cell values (lanes only)

- **Starts with `SC`** (case-insensitive; optional space/`:` after `SC`) → resolve via [SCENE_LIBRARY.md](SCENE_LIBRARY.md) for **that lane**; copy `FixtureVal` for the lane’s fixture ID, then **filter to that lane’s channel group** (critical for GigBAR parts — library presets often zero other GB groups).
- **Anything else** → map to a library look when the wording clearly matches ([SCENE_LIBRARY.md](SCENE_LIBRARY.md) free-text table) for that lane. If it does not exist in the library, synthesize **only that lane’s channels** with [DMX_GUIDE.md](DMX_GUIDE.md).

Never write channel groups belonging to a different lane in the same Scene.

### SHOW scene naming

Put every created scene in folder **`SHOW`** (`Path="SHOW"`).

Default (one lane per scene):

```text
Measure - LaneLabel (cell value)
```

**Measure zero-padding (required):** pad the leading measure number to **2 digits** so Function Manager sorts correctly (`01`…`09` before `10`). Examples: `01 - …`, `02 - …`, `07.2.3 - …`, `10 - …`. CSV may still use unpadded `1` / `7.2.3`; only the **scene Name** is padded.

**Cell value in the name:** use at most the **first 30 characters** of the cell. If longer, truncate and append `...` (e.g. 30 chars + `...`). The full cell text is still used when interpreting/building DMX.

Use short lane labels: `GB Pars`, `GB Derby`, `CS Ceiling`, `CS Aux`, `Laser`, `GB Strobe`.

Examples:

```text
04 - GB Pars (red)
04 - CS Ceiling (blue)
05 - GB Derby (red - rotate)
05 - Laser (both slow)
06 - GB Strobe (Strobe Fast)
```

If a rare multi-lane scene is kept (Combined track), name with comma-separated lanes. Do **not** include blank/persisted lanes or Notes in the scene name.

### Building each SHOW scene

1. For each non-blank **lane** cell on the row: resolve preset (`SC…`) or synthesize from free text **for that lane only**.
2. When copying a library GigBAR preset, keep fixture ID 1 values but **drop channel indices outside that lane’s group** so other parts are not zeroed.
3. If the cell is a ramp/morph (see below), build a **Chaser** (plus endpoint Scenes as needed) instead of a lone static Scene.
4. Otherwise create one `Function Type="Scene"` with only that lane’s `FixtureVal` channels.
5. `Path="SHOW"`, `Name` = format above. Allocate a new Function ID (next free int).
6. Place the Scene or Chaser on that lane’s Show track: `StartTime` from measure/`x.y` timing rules (**ms**); `Duration` = until the **next cue on the same track**, or a short hold after audio end for the last cue on that track.

Same `StartTime` on different tracks is normal (e.g. GB Pars + CS Ceiling both change at measure 4).

### Ramps and morphs

Static **Scenes** are snapshots. A Scene `FadeIn` only ramps *into* that look when the cue starts, then holds — it is a poor fit for “morph/ramp steadily from A→B over this span.”

For continuous DMX change over time, prefer a **Chaser** (not a Sequence, not a lone Scene):

| Need | Use |
|------|-----|
| Morph / ramp / crossfade look A → look B over a known duration | **Chaser**, `RunOrder=SingleShot`, two (or more) Scene steps, fades on the steps |
| Looping color wash / chase | **Chaser**, `RunOrder=Loop` (library wash chasers are fine when they fit) |
| Many fine intermediate channel steps on one lane “clip” | **Sequence** (bound to one Scene) — only when a Chaser’s few steps aren’t enough |

**Default Chaser morph recipe**

1. Build (or reuse) two lane-scoped Scenes: start look and end look (SHOW folder, same naming rules; same channel-group filter).
2. Create a Chaser in `SHOW` (or reuse a library wash chaser if it already matches):
   - `Direction=Forward`, `RunOrder=SingleShot`
   - `SpeedModes`: FadeIn/FadeOut/Duration as needed (`Common` is fine for even morphs)
   - Steps: start Scene → end Scene; put the morph length in step **FadeIn** / **Hold** so the crossfade spans the intended measures (**ms**)
3. Place the **Chaser** on that lane’s Show track (ms StartTime/Duration), not only the endpoint Scene.
4. Tempo: `<TempoType>Time</TempoType>` and speeds in ms (match the Show).

Do **not** fake a morph by writing only the end Scene and hoping Show duration interpolates — QLC won’t.

## Timing (4/4) — author in ms, store as Time

Use BPM **only** to convert CSV measure positions into milliseconds. Write the Show with **`TimeDivision Type="Time"`** and **millisecond** `StartTime` / `Duration` values. Do **not** convert to beat units and do **not** ship `BPM_4_4` timelines.

```
beat_ms    = 60000 / BPM
measure_ms = 4 * beat_ms
```

Measure column values:

- Integer `M` → treat as `M.1`
- `M.D` → measure `M`, division `D` (only when `.D` is present in the CSV)

Default: **4 divisions per measure** (= quarter-note beats in 4/4), unless Notes / global context or the user says otherwise (e.g. 8th-note divisions → 8 per measure).

```
StartTime_ms(M.D) = (M - 1) * measure_ms + (D - 1) * (measure_ms / divisions_per_measure)
```

For `M.beat.sub` (e.g. `7.2.3` = beat 2, 3rd 8th):  
`StartTime_ms = (M-1)*measure_ms + (beat-1)*beat_ms + (sub-1)*eighth_ms`.

Examples @ 150 BPM (`beat_ms=400`, `measure_ms=1600`):

| CSV | StartTime (ms written) |
|-----|------------------------|
| `3` / `3.1` | 3200 |
| `3.2` | 3600 |
| `3.3` | 4000 |
| 1 beat | 400 |
| 1/8 note | 200 |

Duration on each track = until the **next cue on that same track**, or a short hold after audio end for the last cue (a few measures — do **not** use multi-minute holds). Store Duration in **ms**.

### Show `TimeDivision` + tempo (required)

**Always write Time-based shows like this:**

```xml
<TimeDivision Type="Time"/>
```

```xml
<BeatGenerator BeatType="Disabled" BPM="120"/>
```

(BPM attribute on BeatGenerator is unused when Disabled; leave a harmless default or omit changing it.)

- ShowFunction `StartTime` / `Duration` = **milliseconds**
- On Audio + SHOW scenes used on the timeline: `<TempoType>Time</TempoType>` before `<Speed …/>`, with FadeIn/FadeOut/Duration in **ms**
- Do **not** write `TimeDivision Type="BPM_4_4"` or beat-unit ShowFunction times for new shows

## Show XML

- `Function Type="Show"`: `Name` = title, `TimeDivision Type="Time"` (ms timeline — see Timing)
- **Required tracks (always create all of these):**
  - Track 0 = `Audio` (audio ShowFunction only)
  - Tracks 1–6 = one lane per CSV column **C–H**, in order, even if a column is entirely blank in the map:
    1. `GB Pars`
    2. `GB Derby`
    3. `CS Ceiling`
    4. `CS Aux`
    5. `Laser`
    6. `GB Strobe`
  - Do **not** omit an empty C–H lane. Optional final track `Combined` only if any ShowFunction’s scene still contains multiple fixtures’ `FixtureVal` entries
- Place each SHOW scene’s `ShowFunction` on the track matching its lane; never pile all lanes onto a single light track
- ShowFunction `StartTime` / `Duration` = **ms**
- Keep starter library Function IDs; new Audio/Show/SHOW-scene IDs = next free ints above max
- Preserve fixtures, universes, Virtual Console
- Prefer surgical XML edits or a short Python script
- Set `CurrentWindow` to `ShowManager` when practical

Preset catalog (CSV → library Functions): [SCENE_LIBRARY.md](SCENE_LIBRARY.md)  
DMX synthesis (non-library looks): [DMX_GUIDE.md](DMX_GUIDE.md)

## Done means

Cell values clarified; user confirmed the expanded map table; song dir contains audio, CSV, and `.qxw`; SHOW scenes follow naming rules; Show Manager has Audio + **all six** C–H lanes (`GB Pars`, `GB Derby`, `CS Ceiling`, `CS Aux`, `Laser`, `GB Strobe`); timeline is **Time/ms** matching confirmed map + BPM-derived measure times; report paths, `measure_ms`, column→lane map, repeats applied, and cue sheet.

Do not commit, push, or touch live DMX unless asked. Never overwrite the template.
