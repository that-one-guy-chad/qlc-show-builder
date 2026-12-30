# rig.json schema (v1)

`rig.json` describes a lighting rig so an agent (or `tools/` scripts) can build the CSV header, the Show tracks, the channel filters and a starter scene library without anything hardcoded. A complete example is [`examples/garage-rig/rig.json`](../examples/garage-rig/rig.json).

> `tools/rig.py` reads this file (`scaffold`, `validate`, `init`), and `expand_csv.py` / `validate_qxw.py` use its lanes. Your own rig lives in `rig/rig.json`; see [SETUP_RIG.md](SETUP_RIG.md).

## Conventions

- **DMX addresses are 1-based** (`address: 17` = DMX channel 17). Writers convert to QLC's 0-based `Address`.
- **Lane channels are 1-based and relative to the fixture** (`channels: [17,18,19]` on a fixture at address 17 means DMX 33-35). Absolute DMX = `fixture.address + channel - 1`.
- DMX values are integers 0-255.
- Lane order in the file = CSV column order = Show track order (after the `Audio` track).

## Top level

| Key | Type | Required | Meaning |
|-----|------|:--------:|---------|
| `schema_version` | int | yes | Currently `1` |
| `name` | string | yes | Rig name |
| `qlc_version` | string | no | QLC+ version written into the `.qxw` Creator block |
| `time_signature` | string | no | Default `"4/4"` (only 4/4 is supported today) |
| `universes` | array | yes | See below |
| `fixtures` | array | yes | See below |
| `lanes` | array | yes | See below |
| `defaults` | object | no | Behavior notes and the stock color list |

### `universes[]`

| Key | Type | Meaning |
|-----|------|---------|
| `id` | int | QLC universe ID (0-based) |
| `name` | string | e.g. `"Universe 1"` |
| `output_plugin` | string | e.g. `"DMX USB"` |

### `fixtures[]`

| Key | Type | Meaning |
|-----|------|---------|
| `id` | int | QLC fixture ID, unique |
| `label` | string | Short label for docs and scene names |
| `name` | string | Fixture name in the `.qxw` |
| `manufacturer`, `model`, `mode` | string | Must match a QLC+ fixture definition (`.qxf`) and mode exactly |
| `universe` | int | A `universes[].id` |
| `address` | int | DMX start address, 1-512 |
| `channels` | int | Channel count of the chosen mode |

A wrong `mode` shifts every channel, so confirm it with the user.

### `lanes[]`

A lane is one independently-controlled part of the rig: one CSV column, one Show track, one channel filter.

| Key | Type | Required | Meaning |
|-----|------|:--------:|---------|
| `column` | string | yes | CSV header and Show track name |
| `short` | string | yes | Label used in scene names (`04 - <short> (<cell>)`) and preset names |
| `fixture` | int | yes | A `fixtures[].id`. Several lanes may share one fixture |
| `channels` | int[] | yes | Relative channels this lane may write. Scenes for the lane contain only these |
| `roles` | object | yes | Channel number (string) -> role |
| `on` | object | no | Channel -> value always set when the lane is "on" (e.g. dimmer 127, RGB mode 215) |
| `colors` | object | no | Color name -> {channel: value}. Merged with `on` to build color presets |
| `variants` | object | no | Modifier name -> {channel: value} (e.g. `rotate`, `slow`, `fast`) |
| `constraints` | string[] | no | Free-text rules the agent must respect |

Roles: `red`, `green`, `blue`, `uv`, `white`, `dimmer`, `white_dimmer`, `uv_dimmer`, `strobe`, `rotation`, `color_wheel`, `mode`, `pattern`, `speed`. Roles map onto QLC+ channel presets (e.g. `IntensityRed`), so a script can propose them from the `.qxf`.

Rules:

- Every channel in `channels` has a role, and every channel in `on`, `colors` and `variants` is in `channels`.
- Lanes sharing a fixture must not list the same channel.
- `off` is always "zero all of the lane's channels"; a blank CSV cell holds the lane's previous look.

### `defaults`

Informational: `off`, `blank_cell`, and `colors` (the stock color names a generated library should cover).

## Intended use

1. An agent interviews (docs/SETUP_RIG.md) the user for fixtures, modes and addresses, and reads each `.qxf` (installed with QLC+, e.g. `/Applications/QLC+.app/Contents/Resources/Fixtures/`) to propose lanes and roles.
2. The user approves lanes, colors and variants; the agent writes `rig.json`.
3. `tools/rig.py init` derives the CSV template, a starter `.qxw` with the fixtures patched, and a generic scene library (`<short> <Color>`, `<short> Off`, plus `<short> <Color> - <Variant>`).
4. Show building, `expand_csv.py` and `validate_qxw.py` read lanes from `rig.json` instead of fixed tables.

## Not covered (v1)

Pan/tilt, gobos, prisms, moving heads, multi-universe timing, non-4/4 time, fixtures where one lane needs values that depend on another channel (use `constraints` text for now).

## Notes on the garage example

`examples/garage-rig/rig.json` was written by hand to match the hand-built `Garage Starter.qxw`. The derby yellow/magenta/cyan/white values (112/137/162/187) are band midpoints from its DMX guide and were not compared against that starter's scenes.
