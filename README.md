# QLC+ Garage Light Shows

Build timed [Q Light Controller Plus](https://qlcplus.org/) (QLC+) light shows from **an audio file + a CSV light map**, using any AI coding agent. The agent reads the instructions in this repo, expands your CSV, confirms the map with you, and writes a ready-to-open `.qxw` workspace.

## Quick start

1. Install QLC+ 5.x and clone this repo.
2. Copy `templates/light_map_template.csv`, fill in one row per change (see [docs/SETUP.md](docs/SETUP.md) for the lane and timing rules).
3. Open the repo in your agent (Claude Code, Codex, Cursor, Copilot, Gemini CLI, Aider, …) and say, for example:

   > Build a QLC show. Follow `docs/BUILD_SHOW.md`. Title: "My Song", BPM: 128, audio: `~/Music/my-song.mp3`, CSV: `~/lights/my-song.csv`.

4. The agent asks about any vague cells, shows you the expanded map to approve, then creates `shows/My Song/` containing the `.qxw`, audio and CSV.
5. Open `shows/My Song/My Song.qxw` in QLC+ and check Show Manager.

## Repo layout

| Path | Purpose |
|------|---------|
| `docs/BUILD_SHOW.md` | The agent instructions (the workflow, tool-neutral) |
| `docs/SETUP.md` | Human overview: patch, CSV lanes, timing |
| `docs/SCENE_LIBRARY.md` | Maps CSV cell text to presets in the template |
| `docs/DMX_GUIDE.md` | DMX channel tables for looks not in the library |
| `docs/RIG_SCHEMA.md` | Draft `rig.json` schema for describing your own rig (not used by tools yet) |
| `examples/garage-rig/rig.json` | The garage rig written in that schema |
| `templates/Scene Starter.qxw` | Read-only starter: fixtures, scene library, Virtual Console |
| `templates/light_map_template.csv` | Blank CSV light map |
| `tools/expand_csv.py` | Applies repeats and converts measures to ms (stdlib only) |
| `tools/validate_qxw.py` | Checks a finished `.qxw` (IDs, Time division, tracks, cue refs) |
| `examples/lane-routing-test/` | Small finished show + CSV (no audio) |
| `shows/` | Your output; contents are git-ignored |

`AGENTS.md`, `CLAUDE.md`, `.cursor/rules/` and `.github/copilot-instructions.md` are thin pointers to `docs/BUILD_SHOW.md`.

## Helper scripts

```bash
python3 tools/expand_csv.py light_map.csv --bpm 150
python3 tools/validate_qxw.py "shows/My Song/My Song.qxw"
```

## Is this for my rig?

The template and docs assume this patch (Universe 1): two ColorStrip Mini 4-CH strips (DMX 1 and 5) and one GigBAR 2 in 23CH mode (DMX 17). The six CSV lanes (GB Pars, GB Derby, CS Ceiling, CS Aux, Laser, GB Strobe) map to channel groups of those fixtures.

To adapt to different fixtures: patch yours in QLC+, rebuild the scene library to match, then update the fixture IDs and channel ranges in `docs/BUILD_SHOW.md`, `docs/SCENE_LIBRARY.md` and `docs/DMX_GUIDE.md`. Do not edit the template in place for a song; the builder copies it.

## Notes

- Shows use a millisecond time base (`TimeDivision Type="Time"`); BPM is only used to convert measures to ms. 4/4 is assumed.
- The agent never touches live DMX output.
- Bring your own audio; it is not distributed here. The DMX tables in `docs/DMX_GUIDE.md` are summarized from the COLORstrip Mini and GigBAR 2 user manuals; check the manufacturers' manuals for authoritative values.
- Tested against QLC+ 5.2.2 files.

## License

MIT, see [LICENSE](LICENSE).
