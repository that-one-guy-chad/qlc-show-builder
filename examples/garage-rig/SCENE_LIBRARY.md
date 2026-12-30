# Scene / cue library (presets)

Maps CSV cell text → existing Functions in `Garage Starter.qxw`.

- Cell starts with **`SC`** → resolve with this file, copy that Function’s `FixtureVal` for the lane’s fixture ID, then **filter to the lane’s channel group** (see below).
- Cell is free text that clearly means a library look → same mapping (no `SC` required).
- Cell needs a look that is **not** in this library → [DMX_GUIDE.md](DMX_GUIDE.md).

Confirm Function names still exist in the template if unsure.

Colors: Red, Green, Blue, Yellow, Magenta, Cyan, White.

Color looks live under **`Basic Presets/Colors/<Color>`**. Other folders:

- `Basic Presets/FX` — strobes, Pulse White, GB Blacklight, …
- `Basic Presets/FX/Lasers` — `Laser - …` (+ legacy `GB Laser`)
- `Basic Presets/Utility` — offs / blackout
- `Basic Presets/Wash` — wash chasers + steps

## CSV lanes → channel filter (required)

Library GigBAR presets often zero **other** GB channel groups. When building SHOW scenes from a single CSV lane, keep only that lane’s channels so persistence works across columns.

| CSV lane | Fixture ID | Keep 0-based channel indices | Rel CH |
|----------|------------|------------------------------|--------|
| GB Pars | 1 | **0–9** | 1–10 |
| GB Derby | 1 | **10–15** | 11–16 |
| Laser | 1 | **16–18** | 17–19 |
| GB Strobe | 1 | **19–22** | 20–23 |
| CS Ceiling | 0 | all (0–3) | 1–4 |
| CS Aux | 2 | all (0–3) | 1–4 |

Notes column is never mapped to a preset.

## Resolving `SC…` per lane

Strip leading `SC` (optional space/colon). Then:

| Lane | Remainder examples | Prefer Function |
|------|--------------------|-----------------|
| CS Ceiling | `Red`, `White Dim`, `Off` | `CS Red`, `CS White Dim`, `CS1 Off` |
| CS Aux | `Red`, `Off` | `Aux Red`, `Aux Off` |
| GB Pars | `Red`, `Pars Red`, `Off` | `GB Pars Red` (not `GB Full …`); pars-only off → zeros on CH0–9 only |
| GB Derby | `Red`, `Derby Red`, `Red - Rotate` | `GB Derby Red`, `GB Derby Red - Rotate` |
| Laser | `Red`, `Both Slow`, `Laser Red` | `Laser - Red`, `Laser - Both - Slow` |
| GB Strobe | `Strobe`, `Fast`, `Slow`, `StrobePickup` | `Strobe`, `Strobe Fast`, `Strobe Slow`, `StrobePickup` |

If the remainder is already an exact Function name (`CS Red`, `Laser - Green - Fast`, …), use that Function and take only the `FixtureVal` for the lane’s fixture ID (then filter channels for GB lanes).

Avoid `GB Full <Color>` / whole-fixture `GB Off` / `Blackout` for single-lane CSV cells — those span multiple GigBAR parts and break per-lane persistence. Prefer part presets above; for “off” on one lane, zero **only that lane’s channels**.

## Fixture-scoped presets (quick list)

**CS Ceiling:** `CS <Color>`, `CS White Dim`, `CS1 Off`

**CS Aux:** `Aux <Color>`, `Aux Off`

**GB Pars:** `GB Pars <Color>`

**GB Derby:** `GB Derby <Color>` (+ `- Rotate`)

**FX — lasers** (Laser lane only; no/slow/fast rotation):

| | No rotation | Slow | Fast |
|--|-------------|------|------|
| Red | `Laser - Red` | `Laser - Red - Slow` | `Laser - Red - Fast` |
| Green | `Laser - Green` | `Laser - Green - Slow` | `Laser - Green - Fast` |
| Both | `Laser - Both` | `Laser - Both - Slow` | `Laser - Both - Fast` |

**FX — strobe pod (GB Strobe lane):** `Strobe`, `Strobe Fast`, `Strobe Slow`, `StrobePickup`

**FX — other:** `GB Blacklight` (pars UV look — map only if the cell is on **GB Pars** and clearly means blacklight/UV; still filter to pars channels), `Pulse White` (usually CS / multi — ask if lane is unclear), legacy `GB Laser` → prefer `Laser - Both - Slow` on the Laser lane

**Wash:** prefer chasers `Wash Cool|Warm - All|GB|CS Slow|Fast` only when the cell clearly calls for a wash chase (often better as its own ShowFunction than merged into a static SHOW scene). Washes that span multiple fixtures need explicit user intent.

## Free-text → library (no `SC`)

When the cell does **not** start with `SC` but still matches a preset, map it here and copy that fixture’s `FixtureVal` (then filter channels for GB lanes):

| Cell language | Lane | Map to |
|---------------|------|--------|
| Color word alone (`red`, `blue`, …) | CS Ceiling / CS Aux | `CS <Color>` / `Aux <Color>` |
| Color word alone | GB Pars / GB Derby | `GB Pars <Color>` / `GB Derby <Color>` |
| `off` / `blackout` | any single lane | zeros for **that lane’s channels only** (not whole-fixture Off) |
| `… rotate` / `… - Rotate` | GB Derby | matching `GB Derby <Color> - Rotate` |
| Laser + optional `slow`/`fast` | Laser | matching `Laser - …` |
| `UV` / `blacklight` | GB Pars | `GB Blacklight` (pars channels only) |
| Named strobe / pulse | GB Strobe | matching FX preset (`Strobe Fast`, …) |

**Not library looks** (custom intensity, chase programs, fade/sound modes, odd color mixes, timed FX phrasing that isn’t a preset): build with [DMX_GUIDE.md](DMX_GUIDE.md) for **that lane’s channels only**.

**`ramp` / `morph` / continuous crossfade:** do **not** use a static Scene — see [BUILD_SHOW.md](../../docs/BUILD_SHOW.md) “Ramps and morphs” (SingleShot Chaser). Ask once if start/end/duration is unclear.

If intent is ambiguous, ask once before inventing channels.
