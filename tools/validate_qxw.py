#!/usr/bin/env python3
"""Sanity-check a built QLC+ show file.

Usage: python3 tools/validate_qxw.py "shows/My Song/My Song.qxw" [--rig rig/rig.json] [--starter]
Lane tracks come from the rig (default: rig/rig.json in the repo; without a
rig only Audio + at least one lane track are required). --starter skips the
Show checks (for generated starter files).
Checks: XML parses, unique Function IDs, Show uses TimeDivision Type=Time,
Audio + one track per rig lane (in order) present, every ShowFunction references a real
Function, audio Source is a bare filename that exists beside the .qxw,
cue times are non-negative ints.
"""
import sys, os, json, argparse
import xml.etree.ElementTree as ET

def main(p, rig_path=None, starter=False):
    LANES = None
    if rig_path is None:
        d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rig", "rig.json")
        rig_path = d if os.path.exists(d) else None
    if rig_path:
        LANES = [l["column"] for l in json.load(open(rig_path))["lanes"]]
    errs, warns = [], []
    root = ET.parse(p).getroot()
    ns = {"q": root.tag.split("}")[0].strip("{")} if "}" in root.tag else {}
    q = (lambda t: f"{{{ns['q']}}}{t}") if ns else (lambda t: t)
    eng = root.find(q("Engine"))
    funcs = [f for f in (eng if eng is not None else root).findall(q("Function"))]
    ids = [f.get("ID") for f in funcs]
    if len(ids) != len(set(ids)): errs.append("duplicate Function IDs")
    idset = set(ids)
    shows = [f for f in funcs if f.get("Type") == "Show"]
    if not shows and not starter: errs.append("no Show function")
    for sh in shows:
        td = sh.find(q("TimeDivision"))
        if td is None or td.get("Type") != "Time": errs.append(f"Show '{sh.get('Name')}': TimeDivision must be Type=\"Time\"")
        tracks = {t.get("Name"): t for t in sh.findall(q("Track"))}
        if LANES is None:
            if "Audio" not in tracks or len(tracks) < 2: errs.append("need an Audio track and at least one lane track (pass --rig to check lanes)")
        else:
            for need in ["Audio"] + LANES:
                if need not in tracks: errs.append(f"missing track '{need}'")
            order = [t.get("Name") for t in sh.findall(q("Track"))]
            if [n for n in order if n in LANES] != [l for l in LANES if l in order]: warns.append("lane tracks are not in rig lane order")
        n = 0
        for t in tracks.values():
            for sf in t.findall(q("ShowFunction")):
                n += 1
                if sf.get("ID") not in idset: errs.append(f"ShowFunction {sf.get('ID')} on '{t.get('Name')}' has no Function")
                for k in ("StartTime", "Duration"):
                    v = sf.get(k, "")
                    if not v.isdigit(): errs.append(f"bad {k}={v!r} on '{t.get('Name')}'")
        print(f"Show '{sh.get('Name')}': {len(tracks)} tracks, {n} cues")
    for f in funcs:
        if f.get("Type") == "Audio":
            src = (f.findtext(q("Source")) or "").strip()
            if "/" in src or "\\" in src: errs.append(f"audio Source not a bare filename: {src}")
            elif not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(p)), src)):
                warns.append(f"audio file '{src}' not found beside the .qxw")
    for w in warns: print("WARN:", w)
    for e in errs: print("ERROR:", e)
    print("OK" if not errs else f"{len(errs)} error(s)")
    return 1 if errs else 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("qxw"); ap.add_argument("--rig"); ap.add_argument("--starter", action="store_true")
    a = ap.parse_args(); sys.exit(main(a.qxw, a.rig, a.starter))
