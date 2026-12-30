#!/usr/bin/env python3
"""Sanity-check a built QLC+ show file.

Usage: python3 tools/validate_qxw.py "shows/My Song/My Song.qxw"
Checks: XML parses, unique Function IDs, Show uses TimeDivision Type=Time,
Audio + six lane tracks present, every ShowFunction references a real
Function, audio Source is a bare filename that exists beside the .qxw,
cue times are non-negative ints.
"""
import sys, os
import xml.etree.ElementTree as ET

LANES = ["GB Pars", "GB Derby", "CS Ceiling", "CS Aux", "Laser", "GB Strobe"]

def main(p):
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
    if not shows: errs.append("no Show function")
    for sh in shows:
        td = sh.find(q("TimeDivision"))
        if td is None or td.get("Type") != "Time": errs.append(f"Show '{sh.get('Name')}': TimeDivision must be Type=\"Time\"")
        tracks = {t.get("Name"): t for t in sh.findall(q("Track"))}
        for need in ["Audio"] + LANES:
            if need not in tracks: errs.append(f"missing track '{need}'")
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

if __name__ == "__main__": sys.exit(main(sys.argv[1]))
