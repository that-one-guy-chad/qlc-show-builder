# QLC+ Light Show Builder

Builds timed QLC+ shows from audio + a CSV light map, for any fixture rig.

1. **No `rig/rig.json` yet?** Follow [`docs/SETUP_RIG.md`](docs/SETUP_RIG.md): interview the user about their fixtures, then generate `rig/`.
2. **Building a show?** Follow [`docs/BUILD_SHOW.md`](docs/BUILD_SHOW.md). CSV format: [`docs/CSV_FORMAT.md`](docs/CSV_FORMAT.md).

Key rules:

- Lanes (CSV columns, Show tracks, channel filters) come from `rig/rig.json` (schema: `docs/RIG_SCHEMA.md`). Don't assume any particular fixtures.
- Get channel facts from `python3 tools/rig.py inspect`, not the web or memory. Confirm each fixture's mode with the user.
- `examples/garage-rig/` is a sample for someone else's gear; don't copy it for a different rig.
- Never edit the starter `.qxw` in place; shows go in `shows/<Show Title>/`.
- Shows use `TimeDivision Type="Time"` (ms cues) and one track per lane, even if empty.
- Helpers: `tools/rig.py`, `tools/expand_csv.py`, `tools/validate_qxw.py`.
- Don't commit, push, or touch live DMX unless asked.
