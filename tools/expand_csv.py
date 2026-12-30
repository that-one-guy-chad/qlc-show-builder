#!/usr/bin/env python3
"""Expand a QLC light-map CSV: apply repeat rows, convert measures to ms.

Usage: python3 tools/expand_csv.py light_map.csv --bpm 150 [--divisions 4] [--json] [--rig rig/rig.json]

With a rig (default: rig/rig.json in the repo, if present) the CSV header must be
Measure, Notes, then the rig's lane columns in order; mismatches are reported.

Measure forms: `M`, `M.D` (division D of M), `M.beat.sub` (sub = 8th within beat).
Repeat rows (column A): `Nx repeat mA-B` or `repeat mA-B Nx`. Copies measures
[A, B) N more times starting at B. `context` rows are reported, not placed.
Blank lane cells mean "leave lane as is". Notes never create cues.
"""
import argparse, csv, json, os, re, sys

REP = re.compile(r"^\s*(?:(\d+)\s*x\s+repeat\s+m(\d+)\s*-\s*(\d+)|repeat\s+m(\d+)\s*-\s*(\d+)\s+(\d+)\s*x)\s*$", re.I)

def parse_pos(s):
    p = s.strip().split(".")
    m = int(p[0]); d = int(p[1]) if len(p) > 1 else 1
    sub = int(p[2]) if len(p) > 2 else None
    return m, d, sub

def to_ms(pos, bpm, divisions):
    m, d, sub = pos
    beat = 60000 / bpm; meas = 4 * beat
    if sub is not None:
        return round((m - 1) * meas + (d - 1) * beat + (sub - 1) * beat / 2)
    return round((m - 1) * meas + (d - 1) * meas / divisions)

def main():
    a = argparse.ArgumentParser()
    a.add_argument("csv"); a.add_argument("--bpm", type=float, required=True)
    a.add_argument("--divisions", type=int, default=4); a.add_argument("--json", action="store_true")
    a.add_argument("--rig")
    a = a.parse_args()
    rows = list(csv.reader(open(a.csv, newline="", encoding="utf-8-sig")))
    head, body = rows[0], rows[1:]
    rp = a.rig or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rig", "rig.json")
    if os.path.exists(rp):
        lanes = [l["column"] for l in json.load(open(rp))["lanes"]]
        want = ["Measure", "Notes"] + lanes
        if [h.strip() for h in head] != want:
            print(f"WARNING: CSV header {head} != rig columns {want}; confirm column mapping with the user", file=sys.stderr)
    context, events = [], []   # event: (measure, div, sub, row)
    for r in body:
        r = (r + [""] * len(head))[:len(head)]
        key = r[0].strip()
        if not key: continue
        if key.lower() == "context":
            context.append(r[1]); continue
        mt = REP.match(key)
        if mt:
            g = mt.groups()
            n, s, e = (int(g[0]), int(g[1]), int(g[2])) if g[0] else (int(g[5]), int(g[3]), int(g[4]))
            L = e - s
            src = [ev for ev in events if s <= ev[0] < e and not ev[4]]
            for i in range(1, n + 1):
                for m, d, sub, row, _ in src:
                    nm = m + i * L
                    clash = [ev for ev in events if ev[0] == nm and ev[1] == d and ev[2] == sub and not ev[4]]
                    if clash:
                        print(f"WARNING: repeat lands on existing row at {nm}.{d}; ask before overwriting", file=sys.stderr)
                    events.append((nm, d, sub, row, True))
            continue
        try: m, d, sub = parse_pos(key)
        except ValueError:
            print(f"WARNING: unparseable measure {key!r}; skipped", file=sys.stderr); continue
        events.append((m, d, sub, r, False))
    events.sort(key=lambda e: (e[0], e[1], e[2] or 0))
    out = [{"measure": f"{m}.{d}" + (f".{s}" if s else ""), "ms": to_ms((m, d, s), a.bpm, a.divisions),
            "cells": dict(zip(head[1:], row[1:]))} for m, d, s, row, _ in events]
    if a.json:
        print(json.dumps({"context": context, "bpm": a.bpm, "events": out}, indent=1)); return
    print(f"BPM {a.bpm}  beat_ms {60000/a.bpm:g}  measure_ms {240000/a.bpm:g}")
    for c in context: print("context:", c)
    print("| Measure | ms | " + " | ".join(head[1:]) + " |")
    print("|" + "---|" * (len(head) + 1))
    for e in out:
        print(f"| {e['measure']} | {e['ms']} | " + " | ".join(e["cells"].values()) + " |")

if __name__ == "__main__": main()
