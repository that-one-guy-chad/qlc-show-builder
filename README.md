# QLC+ Garage Light Shows

Build timed [Q Light Controller Plus](https://qlcplus.org/) (QLC+) light shows from **an audio file + a CSV light map**, using any AI coding agent. The agent reads the instructions in this repo, expands your CSV, confirms the map with you, and writes a ready-to-open `.qxw` workspace.

## Quick start

1. Install [QLC+](https://qlcplus.org/) 5.x (its fixture library is how the agent learns your fixtures) and Python 3. Clone this repo.
2. Open the repo in your agent (Claude Code, Codex, Cursor, Copilot, Gemini CLI, Aider, ...).
3. **Describe your rig once.** Say: *"Set up my rig. Follow `docs/SETUP_RIG.md`."* The agent interviews you about your fixtures (model, mode, DMX address), proposes lanes (the CSV columns), and writes `rig/`: `rig.json`, a starter `.qxw` with a preset library, and a blank CSV light map for your rig.
4. Fill in the CSV: one row per change, one column per lane (`rig/light_map_template.csv`; format in [docs/CSV_FORMAT.md](docs/CSV_FORMAT.md)).
5. **Build a show.** Say: *"Build a QLC show. Follow `docs/BUILD_SHOW.md`. Title: My Song, BPM 128, audio `~/Music/my-song.mp3`, CSV `~/lights/my-song.csv`."* The agent asks about vague cells, shows you the expanded map to approve, then writes `shows/My Song/` with the `.qxw`, audio and CSV.
6. Open the `.qxw` in QLC+ and check Show Manager.

## Repo layout

| Path | Purpose |
|------|---------|
| `docs/SETUP_RIG.md` | Agent interview that produces `rig/` |
| `docs/BUILD_SHOW.md` | Agent instructions for building a show from audio + CSV |
| `docs/CSV_FORMAT.md` | CSV light map format: measures, repeats, timing |
| `docs/RIG_SCHEMA.md` | `rig.json` schema |
| `tools/rig.py` | Find/inspect fixtures, scaffold and validate `rig.json`, generate starter files |
| `tools/expand_csv.py` | Applies repeats and converts measures to ms |
| `tools/validate_qxw.py` | Checks a finished `.qxw` |
| `examples/garage-rig/` | A complete hand-built rig (ColorStrips + GigBAR 2) with its docs |
| `examples/lane-routing-test/` | A small finished show for that rig (no audio) |
| `rig/` | **Your** rig (created by setup; not in the repo until you make it) |
| `shows/` | Your output; contents are git-ignored |

`AGENTS.md`, `CLAUDE.md`, `.cursor/rules/` and `.github/copilot-instructions.md` are thin pointers for agents.

## Helper scripts (stdlib only)

```bash
python3 tools/rig.py find "slimpar"                     # is my fixture in QLC+'s library?
python3 tools/rig.py inspect Chauvet "SlimPAR 56"       # modes and channels
python3 tools/rig.py scaffold rig/rig.json              # propose lanes from fixtures
python3 tools/rig.py split rig/rig.json Bar Pars=1-10 Derby=11-16   # one fixture -> several lanes
python3 tools/rig.py validate rig/rig.json
python3 tools/rig.py init rig/rig.json                  # write starter .qxw, CSV, library
python3 tools/expand_csv.py light_map.csv --bpm 150
python3 tools/validate_qxw.py "shows/My Song/My Song.qxw"
```

## Notes

- Shows use a millisecond time base (`TimeDivision Type="Time"`); BPM is only used to convert measures to ms. 4/4 is assumed.
- The agent never touches live DMX output.
- Bring your own audio; it is not distributed here. The DMX tables in `examples/garage-rig/DMX_GUIDE.md` are summarized from the COLORstrip Mini and GigBAR 2 user manuals; check the manufacturers' manuals for authoritative values.
- **QLC+ version:** built shows are tested on QLC+ 5.x (5.2.2). Generated starter files also loaded on 4.10, and shows likely work on older versions, but that isn't verified.
- **Why milliseconds, not BPM:** shows use a millisecond time base rather than QLC+'s BPM grid. In practice that has given better results in the show file (cues land where the CSV says, independent of any tempo setting), so BPM is only used to convert measures to ms.
- Open an issue if a generated file fails to load.

## License

MIT, see [LICENSE](LICENSE).
