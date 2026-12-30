# Rig setup (agent interview)

Do this once per user, **before building any show**. The result is a `rig/` folder:

```text
rig/
  rig.json                  the rig description (schema: docs/RIG_SCHEMA.md)
  <Name> Starter.qxw        fixtures patched + generic scene library
  light_map_template.csv    CSV header and sample rows for this rig
  SCENE_LIBRARY.md          the presets that exist, per lane
```

If `rig/rig.json` already exists, skip this and use [BUILD_SHOW.md](BUILD_SHOW.md). To redo the rig, move the old `rig/` aside first.

The worked example is [`examples/garage-rig/`](../examples/garage-rig/); read its `rig.json` to see the finished shape. Do **not** copy it for a user who has different gear.

## Rules for the agent

- Ask in small batches (fixtures first, then lanes). Wait for answers.
- Take channel facts from the fixture definition (`tools/rig.py inspect`), not from memory or the web. If QLC+ has no definition, ask for the manual's channel table or the user's own `.qxf`.
- A wrong **mode** shifts every channel. Always confirm the mode the user selected on the physical fixture.
- Never edit files outside `rig/`. Don't touch live DMX.

## 1. Check the environment

```bash
python3 --version                       # 3.8+
python3 tools/rig.py find "<model>"     # proves fixture definitions are visible
```

If `find` reports no fixture folders, install QLC+ (https://qlcplus.org/) or set `QLC_FIXTURE_DIRS` to a folder of `.qxf` files.

## 2. Interview: the basics

Ask:

1. Rig name (used in file names, e.g. `Garage`).
2. DMX interface (a QLC+ output plugin such as `DMX USB`, `Art-Net`, `E1.31`), or "none yet".
3. Universes in use (usually one). Note: each universe is 512 channels.

## 3. Interview: fixtures

For **each physical fixture** ask:

- Manufacturer and model. Look it up: `python3 tools/rig.py find "<text>"`.
- Which **mode** is it set to (channel-count mode on the unit's display or DIP switches)? List the choices with `python3 tools/rig.py inspect "<Manufacturer>" "<Model>"`.
- DMX start address (1-512) and universe.
- A short label (`Left Par`, `Ceiling`, `Wash 1`) used in CSV column names and scene names.

Identical fixtures are separate entries with different addresses. Check that address ranges don't overlap (the validator does this).

Write the draft with fixtures only:

```json
{
  "schema_version": 1,
  "name": "My Rig",
  "universes": [{ "id": 0, "name": "Universe 1", "output_plugin": "DMX USB" }],
  "fixtures": [
    { "id": 0, "label": "Left Par", "name": "Left Par", "manufacturer": "Chauvet", "model": "SlimPAR 56", "mode": "3-Ch", "universe": 0, "address": 1 },
    { "id": 1, "label": "Spot", "name": "Spot", "manufacturer": "Chauvet", "model": "Intimidator Spot 110", "mode": "6 Channel", "universe": 0, "address": 20 }
  ]
}
```

Save it as `rig/rig.json` and run:

```bash
python3 tools/rig.py scaffold rig/rig.json
```

This fills each fixture's `channels` from the definition and proposes **one lane per fixture** with channel roles, an "on" level and colors. It prints a `review:` line for every guess it is unsure of. A mode error is reported here too.

## 4. Interview: lanes

A **lane** is a part of the rig the user wants to control separately in the CSV. Each lane becomes a CSV column and a Show track. Show the user the proposed lanes and ask:

- **Split?** A fixture with independent parts (two pars, a derby, a laser, a strobe pod) should be several lanes. Give each its own channel list, e.g. split a 23-channel bar into `Pars`, `Derby`, `Laser`, `Strobe`. A channel belongs to at most one lane. Use the helper, which re-derives each part's roles, colors and variants from the fixture definition:

  ```bash
  python3 tools/rig.py split rig/rig.json Bar Pars=1-10 Derby=11-16 Laser=17-19 Strobe=20-23
  ```
- **Merge?** Several identical fixtures that always do the same thing can share a lane: put them in one lane only if they are the same fixture (a lane references one fixture). Otherwise keep one lane each, and write the same cell in each column.
- **Names.** The `column` (CSV header and track name) must be unique, with no commas, and not `Measure` or `Notes`. Keep names short.
- **Channels left out of every lane** (reset, lamp control, macros) are never written, so the fixture keeps its default. Say so if any look important.

Then review each lane's values with the user (use `python3 tools/rig.py inspect ... --caps` for value ranges):

- `on`: values written whenever the lane is on (dimmer level, an RGB "color mix" mode channel, pan/tilt centered at 127).
- `colors`: red/green/blue/yellow/magenta/cyan/white. Colors from a color-wheel channel use the middle of the matching range; check them against the fixture's ranges.
- `variants`: optional modifiers such as `rotate`, `slow`, `fast` ("Red - Rotate"). Add them for rotation, strobe, or speed channels the user wants available by name.
- `constraints`: free-text hardware rules (for example "at most 3 of 4 color channels at once").

Edit `rig/rig.json` accordingly. Roles come from this vocabulary: `red green blue white amber uv dimmer white_dimmer uv_dimmer strobe rotation color_wheel mode pattern speed pan tilt fine gobo prism focus zoom other`.

Out of scope for now: moving heads that need real pan/tilt positions per cue, gobo/prism programming, and non-4/4 timing. If the user has them, put them in a lane for color/dimmer only, and say that position is held at the `on` value.

## 5. Validate and generate

```bash
python3 tools/rig.py validate rig/rig.json     # fix every ERROR
python3 tools/rig.py init rig/rig.json         # writes the starter .qxw, CSV template, SCENE_LIBRARY.md into rig/
python3 tools/validate_qxw.py "rig/<Name> Starter.qxw" --starter
```

Open `rig/<Name> Starter.qxw` in QLC+ once if the user can: check the fixtures appear at the right addresses and the scenes are in Function Manager under `Basic Presets/<lane>`.

## 6. Hand over

Tell the user:

- The lane names (the CSV columns) and a one-line example of each preset (`Left Par Red`).
- That `rig/light_map_template.csv` is the blank map to fill in.
- To build a song, give you the title, BPM, an audio file and a CSV (see [BUILD_SHOW.md](BUILD_SHOW.md)).

Do not build a show in the same breath unless the user supplied audio and a CSV.
