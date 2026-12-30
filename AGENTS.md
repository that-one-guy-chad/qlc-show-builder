# QLC+ Garage Light Shows

Builds timed QLC+ shows from audio + a CSV light map.

**To build a show, read and follow [`docs/BUILD_SHOW.md`](docs/BUILD_SHOW.md).** It is the single source of truth.

Key points:

- Inputs: show title, BPM, audio file, CSV light map (six lanes: GB Pars, GB Derby, CS Ceiling, CS Aux, Laser, GB Strobe).
- Preset mapping: `docs/SCENE_LIBRARY.md`. Custom looks: `docs/DMX_GUIDE.md` (do not search the web for DMX charts).
- Never edit `templates/Scene Starter.qxw`; copy it to `shows/<Show Title>/<Show Title>.qxw`.
- Shows use `TimeDivision Type="Time"` (ms cues); always create all six lane tracks.
- Helpers: `python3 tools/expand_csv.py <csv> --bpm <BPM>`, `python3 tools/validate_qxw.py <qxw>`.
- Don't commit, push, or touch live DMX unless asked.
