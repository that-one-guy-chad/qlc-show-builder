#!/usr/bin/env python3
"""Rig tooling: find fixtures, inspect channels, scaffold/validate rig.json, generate starter files.

Subcommands (stdlib only):

  rig.py find <text>                       search installed QLC+ fixture definitions
  rig.py inspect <Manufacturer> <Model>    list modes, channels, guessed roles
  rig.py scaffold rig/rig.json             fill `channels` and propose `lanes` for a rig.json
                                           that only has name + universes + fixtures
  rig.py split rig/rig.json <lane> Name=1-10 Name2=11-16
                                           split one lane into several (re-derives colors/on)
  rig.py validate rig/rig.json             check a rig.json (and its .qxf modes if found)
  rig.py init rig/rig.json [--out DIR]     write starter .qxw, light_map_template.csv,
                                           SCENE_LIBRARY.md next to rig.json (or --out)

See docs/RIG_SCHEMA.md. Fixture definitions are searched in $QLC_FIXTURE_DIRS
(os.pathsep separated), ./fixtures, and the usual QLC+ install/user folders.
"""
import argparse, csv, glob, io, json, os, re, sys
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

QXF_NS = "{http://www.qlcplus.org/FixtureDefinition}"
STOCK_COLORS = ["red", "green", "blue", "yellow", "magenta", "cyan", "white"]
ROLES = ["red", "green", "blue", "white", "amber", "uv", "dimmer", "white_dimmer", "uv_dimmer",
         "strobe", "rotation", "color_wheel", "mode", "pattern", "speed", "pan", "tilt", "fine",
         "gobo", "prism", "focus", "zoom", "other"]
MIX = {"red": ["red"], "green": ["green"], "blue": ["blue"], "yellow": ["red", "green"],
       "magenta": ["red", "blue"], "cyan": ["green", "blue"], "white": ["red", "green", "blue"]}


# ---------------------------------------------------------------- fixture definitions

def fixture_dirs():
    d = [p for p in os.environ.get("QLC_FIXTURE_DIRS", "").split(os.pathsep) if p]
    d.append(os.path.join(os.getcwd(), "fixtures"))
    home = os.path.expanduser("~")
    d += [
        "/Applications/QLC+.app/Contents/Resources/Fixtures",
        os.path.join(home, "Library/Application Support/QLC+/fixtures"),
        "/usr/share/qlcplus/fixtures", "/usr/local/share/qlcplus/fixtures",
        os.path.join(home, ".qlcplus/fixtures"),
        r"C:\QLC+\Fixtures", os.path.join(home, "QLC+", "Fixtures"),
        os.path.join(os.environ.get("USERPROFILE", home), "QLC+", "Fixtures"),
    ]
    return [p for p in d if os.path.isdir(p)]


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def all_qxf():
    seen, out = set(), []
    for d in fixture_dirs():
        for p in glob.glob(os.path.join(d, "**", "*.qxf"), recursive=True):
            if p not in seen:
                seen.add(p); out.append(p)
    return out


def find_qxf(manufacturer, model):
    want = norm(manufacturer + model)
    cands = [p for p in all_qxf() if norm(os.path.splitext(os.path.basename(p))[0]) == want]
    if cands:
        return cands[0]
    # fallback: read Manufacturer/Model from file headers
    for p in all_qxf():
        try:
            head = open(p, encoding="utf-8", errors="replace").read(4000)
        except OSError:
            continue
        m1 = re.search(r"<Manufacturer>(.*?)</Manufacturer>", head)
        m2 = re.search(r"<Model>(.*?)</Model>", head)
        if m1 and m2 and norm(m1.group(1)) == norm(manufacturer) and norm(m2.group(1)) == norm(model):
            return p
    return None


def header(path):
    """(manufacturer, model) from a .qxf without a full parse."""
    head = open(path, encoding="utf-8", errors="replace").read(4000)
    m1 = re.search(r"<Manufacturer>(.*?)</Manufacturer>", head)
    m2 = re.search(r"<Model>(.*?)</Model>", head)
    return (m1.group(1) if m1 else "?", m2.group(1) if m2 else "?")


def search_qxf(text):
    """All definitions whose manufacturer+model (or file name) contains every word of text."""
    words = [norm(w) for w in text.split() if norm(w)]
    out = []
    for p in sorted(all_qxf()):
        mfr, model = header(p)
        hay = norm(mfr + model + os.path.basename(p))
        if all(w in hay for w in words):
            out.append((p, mfr, model))
    return out


def load_qxf(path):
    root = ET.parse(path).getroot()
    q = lambda t: QXF_NS + t
    chans = {}
    for c in root.findall(q("Channel")):
        caps = []
        for cap in c.findall(q("Capability")):
            caps.append({"min": int(cap.get("Min")), "max": int(cap.get("Max")),
                         "preset": cap.get("Preset"), "label": (cap.text or "").strip()})
        chans[c.get("Name")] = {
            "name": c.get("Name"), "preset": c.get("Preset"),
            "group": (c.findtext(q("Group")) or "").strip(),
            "colour": (c.findtext(q("Colour")) or "").strip(), "caps": caps}
    modes = {}
    for m in root.findall(q("Mode")):
        order = sorted(m.findall(q("Channel")), key=lambda e: int(e.get("Number")))
        modes[m.get("Name")] = [chans[e.text] for e in order if e.text in chans]
    return {"manufacturer": root.findtext(q("Manufacturer")), "model": root.findtext(q("Model")),
            "type": root.findtext(q("Type")), "modes": modes}


# ---------------------------------------------------------------- role guessing

PRESET_ROLE = {
    "IntensityRed": "red", "IntensityGreen": "green", "IntensityBlue": "blue",
    "IntensityWhite": "white", "IntensityAmber": "amber", "IntensityUV": "uv",
    "IntensityDimmer": "dimmer", "IntensityMasterDimmer": "dimmer",
    "ShutterStrobeSlowFast": "strobe", "ShutterStrobeFastSlow": "strobe",
    "PositionPan": "pan", "PositionTilt": "tilt",
    "PositionPanFine": "fine", "PositionTiltFine": "fine",
    "SpeedPanTiltSlowFast": "speed", "SpeedPanTiltFastSlow": "speed",
    "ColorWheel": "color_wheel", "ColorMacro": "color_wheel", "GoboWheel": "gobo",
    "BeamFocusNearFar": "focus", "BeamFocusFarNear": "focus", "BeamZoomSmallBig": "zoom",
    "BeamZoomBigSmall": "zoom", "PrismRotationSlowFast": "prism", "PrismRotationFastSlow": "prism",
}


def mid(a, b):
    return (a + b) // 2


def guess_role(ch):
    """Return (role, confidence) with confidence 'high' | 'low'."""
    name = ch["name"].lower()
    words = set(re.findall(r"[a-z]+", name))
    if "dimmer" in words and "white" in words:
        return "white_dimmer", "high"
    if "dimmer" in words and "uv" in words:
        return "uv_dimmer", "high"
    if ch["preset"] in PRESET_ROLE:
        return PRESET_ROLE[ch["preset"]], "high"
    if any(re.search(r"rgb\s*colou?r|colou?r\s*mix", c["label"], re.I) for c in ch["caps"]):
        return "mode", "high"
    if "speed" in words and "strobe" in words:
        return "speed", "low"
    for col in ("red", "green", "blue", "white", "amber", "uv"):
        if col in words or (col == "uv" and "ultraviolet" in words):
            return col, "high"
    g = ch["group"].lower()
    if "fine" in words:
        return "fine", "low"
    if g == "pan" or "pan" in words:
        return "pan", "high"
    if g == "tilt" or "tilt" in words:
        return "tilt", "high"
    if g == "intensity" and ch["colour"].lower() in ("red", "green", "blue", "white", "amber", "uv"):
        return ch["colour"].lower(), "high"
    if g == "intensity" or "dimmer" in words or "master" in words:
        return "dimmer", "high" if g == "intensity" else "low"
    if g == "shutter" and ch["caps"] and re.search(r"dimm|intens", ch["caps"][0]["label"], re.I):
        return "dimmer", "high"
    if g == "shutter" or "strobe" in words or "shutter" in words:
        return "strobe", "high" if g == "shutter" else "low"
    if g == "colour" or "color" in words or "colour" in words:
        return "color_wheel", "low"
    if g == "gobo" or "gobo" in words:
        return "gobo", "high"
    if g == "prism" or "prism" in words:
        return "prism", "high"
    if "focus" in words:
        return "focus", "low"
    if "zoom" in words:
        return "zoom", "low"
    if "rotation" in words or "rotate" in words or "rot" in words:
        return "rotation", "low"
    if g == "speed" or "speed" in words:
        return "speed", "low"
    if "pattern" in words or "program" in words:
        return "pattern", "low"
    return "other", "low"


def on_value(ch, role):
    """Sensible 'lane is on' value for a channel with this role, or None."""
    if role in ("pan", "tilt"):
        return 127
    if role == "mode":
        for c in ch["caps"]:
            if re.search(r"rgb\s*colou?r|colou?r\s*mix", c["label"], re.I):
                return mid(c["min"], c["max"])
    if role in ("dimmer", "white_dimmer", "uv_dimmer"):
        for c in ch["caps"]:
            if re.search(r"dimm|intens|brightness|level", c["label"], re.I):
                return c["max"]
        return 255
    return None


def wheel_value(ch, color):
    for c in ch["caps"]:
        if re.search(r"\b" + color + r"\b", c["label"], re.I):
            return mid(c["min"], c["max"])
    return None


def propose_lane(fx, chans, rels=None, column=None):
    """A lane over channels of one fixture. chans = qxf channel dicts (mode order, whole
    fixture); rels = 1-based relative channel numbers the lane covers (default all)."""
    rels = rels or list(range(1, len(chans) + 1))
    roles, on, conf = {}, {}, []
    by_role = {}
    for i in rels:
        ch = chans[i - 1]
        role, c = guess_role(ch)
        roles[str(i)] = role
        by_role.setdefault(role, []).append(i)
        if c == "low":
            conf.append(f"channel {i} '{ch['name']}' -> {role}?")
        v = on_value(ch, role)
        if v is not None:
            on[str(i)] = v
    colors = {}
    has_rgb = all(r in by_role for r in ("red", "green", "blue"))
    wheel = by_role.get("color_wheel")
    for color in STOCK_COLORS:
        vals = {}
        if has_rgb:
            for r in MIX[color]:
                for i in by_role[r]:
                    vals[str(i)] = 255
        elif wheel:
            for i in wheel:
                v = wheel_value(chans[i - 1], color)
                if v is not None:
                    vals[str(i)] = v
        if vals:
            colors[color] = vals
    variants = {}
    for role, rx, names in (("rotation", r"\bcw\b|clockwise|rotat|spin", ("slow", "fast")),
                            ("strobe", r"strobe|flash", ("strobe",))):
        for i in by_role.get(role, []):
            rng = next(((c["min"], c["max"]) for c in chans[i - 1]["caps"]
                        if re.search(rx, c["label"], re.I) and not re.search(r"ccw|counter|stop|sound|off|no ", c["label"], re.I)
                        and c["max"] > c["min"]), None)
            if not rng:
                continue
            lo, hi = rng
            vals = {"slow": lo + (hi - lo) // 6, "fast": lo + 5 * (hi - lo) // 6, "strobe": lo + 3 * (hi - lo) // 4}
            for n in names:
                variants.setdefault(n, {})[str(i)] = vals[n]
    column = column or fx["label"]
    lane = {"column": column, "short": column, "fixture": fx["id"],
            "channels": list(rels), "roles": roles}
    if on:
        lane["on"] = on
    if colors:
        lane["colors"] = colors
    if variants:
        lane["variants"] = variants
    return lane, conf


# ---------------------------------------------------------------- rig.json

def load_rig(path):
    return json.load(open(path, encoding="utf-8"))


def abs_dmx(fx, rel):
    return fx["address"] + rel - 1


def lane_abs_channels(rig, lane):
    fx = {f["id"]: f for f in rig["fixtures"]}[lane["fixture"]]
    return [abs_dmx(fx, c) for c in lane["channels"]]


def validate(rig, quiet=False):
    errs, warns = [], []
    e, w = errs.append, warns.append
    for k in ("schema_version", "name", "universes", "fixtures", "lanes"):
        if k not in rig:
            e(f"missing top-level key '{k}'")
    if errs:
        return errs, warns
    uids = {u["id"] for u in rig["universes"]}
    fixtures = {}
    for f in rig["fixtures"]:
        if f["id"] in fixtures:
            e(f"duplicate fixture id {f['id']}")
        fixtures[f["id"]] = f
        for k in ("label", "name", "manufacturer", "model", "mode", "universe", "address", "channels"):
            if k not in f:
                e(f"fixture {f.get('id')}: missing '{k}'")
        if f.get("universe") not in uids:
            e(f"fixture {f['id']}: universe {f.get('universe')} not in universes")
        if "address" in f and "channels" in f and not (1 <= f["address"] and f["address"] + f["channels"] - 1 <= 512):
            e(f"fixture {f['id']} '{f.get('name')}': address {f['address']} + {f['channels']} channels exceeds 512")
        qp = find_qxf(f.get("manufacturer", ""), f.get("model", ""))
        if qp:
            try:
                d = load_qxf(qp)
                if f["mode"] not in d["modes"]:
                    e(f"fixture {f['id']}: mode '{f['mode']}' not in definition; has {list(d['modes'])}")
                elif len(d["modes"][f["mode"]]) != f["channels"]:
                    e(f"fixture {f['id']}: mode '{f['mode']}' has {len(d['modes'][f['mode']])} channels, rig says {f['channels']}")
            except Exception as ex:  # noqa: BLE001
                w(f"fixture {f['id']}: could not read {qp}: {ex}")
        else:
            w(f"fixture {f['id']} '{f.get('manufacturer')} {f.get('model')}': no .qxf found, channel count/mode not checked")
    # overlap per universe
    spans = []
    for f in fixtures.values():
        if "address" in f and "channels" in f:
            spans.append((f["universe"], f["address"], f["address"] + f["channels"] - 1, f["name"]))
    for i, a in enumerate(spans):
        for b in spans[i + 1:]:
            if a[0] == b[0] and a[1] <= b[2] and b[1] <= a[2]:
                e(f"DMX overlap in universe {a[0]}: '{a[3]}' ({a[1]}-{a[2]}) and '{b[3]}' ({b[1]}-{b[2]})")
    cols, owner = set(), {}
    for ln in rig["lanes"]:
        col = ln.get("column")
        if not col:
            e("lane without 'column'"); continue
        if col in cols:
            e(f"duplicate lane column '{col}'")
        cols.add(col)
        if col.lower() in ("measure", "notes"):
            e(f"lane column '{col}' collides with a reserved CSV column")
        if "," in col or '"' in col:
            e(f"lane '{col}': avoid commas/quotes in column names")
        for k in ("short", "fixture", "channels", "roles"):
            if k not in ln:
                e(f"lane '{col}': missing '{k}'")
        fx = fixtures.get(ln.get("fixture"))
        if not fx:
            e(f"lane '{col}': unknown fixture {ln.get('fixture')}"); continue
        chs = ln.get("channels", [])
        for c in chs:
            if not (1 <= c <= fx["channels"]):
                e(f"lane '{col}': channel {c} outside fixture's 1-{fx['channels']}")
            if (fx["id"], c) in owner:
                e(f"lane '{col}': channel {c} of fixture {fx['id']} already used by lane '{owner[(fx['id'], c)]}'")
            owner[(fx["id"], c)] = col
        roles = ln.get("roles", {})
        for c in chs:
            r = roles.get(str(c))
            if r is None:
                e(f"lane '{col}': channel {c} has no role")
            elif r not in ROLES:
                w(f"lane '{col}': channel {c} role '{r}' not in vocabulary")
        for key in ("on", "colors", "variants"):
            blocks = ln.get(key, {})
            items = [blocks] if key == "on" else list(blocks.values())
            for blk in items:
                for c, v in blk.items():
                    if int(c) not in chs:
                        e(f"lane '{col}': {key} uses channel {c} not in lane channels")
                    if not (0 <= v <= 255):
                        e(f"lane '{col}': {key} value {v} out of 0-255")
    return errs, warns


# ---------------------------------------------------------------- scene library

def lane_scene_values(lane, *layers):
    vals = {c: 0 for c in lane["channels"]}
    for layer in layers:
        for c, v in layer.items():
            vals[int(c)] = v
    return vals


def build_library(rig):
    """Return list of dicts: lane, name, path, values{rel:val}."""
    lib = []
    for ln in rig["lanes"]:
        short, path = ln["short"], f"Basic Presets/{ln['column']}"
        on = ln.get("on", {})
        colors, variants = ln.get("colors", {}), ln.get("variants", {})
        lib.append({"lane": ln, "name": f"{short} Off", "path": path, "values": lane_scene_values(ln)})
        if not colors:
            lib.append({"lane": ln, "name": f"{short} On", "path": path, "values": lane_scene_values(ln, on)})
        for cname, cv in colors.items():
            title = cname.capitalize()
            lib.append({"lane": ln, "name": f"{short} {title}", "path": path,
                        "values": lane_scene_values(ln, on, cv)})
            for vname, vv in variants.items():
                lib.append({"lane": ln, "name": f"{short} {title} - {vname.capitalize()}", "path": path,
                            "values": lane_scene_values(ln, on, cv, vv)})
        if not colors:
            for vname, vv in variants.items():
                lib.append({"lane": ln, "name": f"{short} {vname.capitalize()}", "path": path,
                            "values": lane_scene_values(ln, on, vv)})
    return lib


def fixture_val_text(values):
    return ",".join(f"{c - 1},{values[c]}" for c in sorted(values))


def write_starter_qxw(rig, lib):
    ver = rig.get("qlc_version", "5.2.2")
    o = io.StringIO()
    w = o.write
    w('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE Workspace>\n')
    w('<Workspace xmlns="http://www.qlcplus.org/Workspace" CurrentWindow="FIXANDFUNC">\n')
    w(f' <Creator>\n  <Name>Q Light Controller Plus</Name>\n  <Version>{escape(str(ver))}</Version>\n  <Author></Author>\n </Creator>\n')
    w(' <Engine>\n  <InputOutputMap>\n   <BeatGenerator BeatType="Disabled" BPM="120"/>\n')
    for u in rig["universes"]:
        if u.get("output_plugin"):
            w(f'   <Universe Name="{escape(u["name"])}" ID="{u["id"]}">\n')
            w(f'    <Output Plugin="{escape(u["output_plugin"])}" Name="None" UID="None" Line="0"/>\n   </Universe>\n')
        else:
            w(f'   <Universe Name="{escape(u["name"])}" ID="{u["id"]}"/>\n')
    w('  </InputOutputMap>\n')
    for f in rig["fixtures"]:
        w('  <Fixture>\n')
        w(f'   <Manufacturer>{escape(f["manufacturer"])}</Manufacturer>\n   <Model>{escape(f["model"])}</Model>\n')
        w(f'   <Mode>{escape(f["mode"])}</Mode>\n   <ID>{f["id"]}</ID>\n   <Name>{escape(f["name"])}</Name>\n')
        w(f'   <Universe>{f["universe"]}</Universe>\n   <Address>{f["address"] - 1}</Address>\n   <Channels>{f["channels"]}</Channels>\n')
        w('  </Fixture>\n')
    for i, s in enumerate(lib):
        w(f'  <Function ID="{i}" Type="Scene" Name="{escape(s["name"], {chr(34): "&quot;"})}" Path="{escape(s["path"], {chr(34): "&quot;"})}">\n')
        w('   <Speed FadeIn="0" FadeOut="100" Duration="0"/>\n')
        w(f'   <FixtureVal ID="{s["lane"]["fixture"]}">{fixture_val_text(s["values"])}</FixtureVal>\n')
        w('  </Function>\n')
    w('  <Monitor DisplayMode="0" ShowLabels="0">\n   <Font>Arial,12,-1,5,400,0,0,0,0,0,0,0,0,0,0,1</Font>\n')
    w('   <ChannelStyle>0</ChannelStyle>\n   <ValueStyle>0</ValueStyle>\n')
    w('   <Grid Width="5" Height="3" Depth="5" Units="0" POV="2"/>\n   <StageItem>0</StageItem>\n  </Monitor>\n </Engine>\n')
    w(' <VirtualConsole>\n  <Frame Caption="Page 1" ID="1">\n')
    w('   <Appearance>\n    <BackgroundColor>4280032284</BackgroundColor>\n   </Appearance>\n')
    w('   <WindowState Visible="True" X="0" Y="0" Width="1400" Height="690"/>\n')
    w('   <AllowResize>False</AllowResize>\n   <ShowHeader>False</ShowHeader>\n   <ShowEnableButton>True</ShowEnableButton>\n')
    w('   <Collapsed>False</Collapsed>\n   <Disabled>False</Disabled>\n')
    w('   <Button Caption="Stop All" ID="2">\n    <WindowState Visible="True" X="20" Y="20" Width="120" Height="36"/>\n')
    w('    <Appearance>\n     <BackgroundColor>4282795590</BackgroundColor>\n    </Appearance>\n')
    w('    <Function ID="4294967295"/>\n    <Action>StopAll</Action>\n   </Button>\n')
    w('  </Frame>\n </VirtualConsole>\n</Workspace>\n')
    return o.getvalue()


def write_csv_template(rig, lib):
    cols = [ln["column"] for ln in rig["lanes"]]
    first_color, second_color = {}, {}
    for ln in rig["lanes"]:
        cs = [c.capitalize() for c in ln.get("colors", {})]
        first_color[ln["column"]] = cs[0].lower() if cs else "on"
        second_color[ln["column"]] = (cs[1] if len(cs) > 1 else cs[0]).lower() if cs else "off"
    o = io.StringIO()
    wr = csv.writer(o, lineterminator="\n")
    wr.writerow(["Measure", "Notes"] + cols)
    wr.writerow(["context", "Assume full brightness unless stated otherwise."] + [""] * len(cols))
    wr.writerow(["1", "intro hold"] + ["off"] * len(cols))
    wr.writerow(["4", "verse in"] + [first_color[c] for c in cols])
    wr.writerow(["5", "change"] + [second_color[c] if i % 2 == 0 else "" for i, c in enumerate(cols)])
    wr.writerow(["5.3", "half-measure hit"] + [""] * (len(cols) - 1) + [first_color[cols[-1]]])
    wr.writerow(["3x repeat m4-8", ""] + [""] * len(cols))
    return o.getvalue()


def write_library_md(rig, lib):
    o = io.StringIO()
    w = o.write
    w(f"# Scene library: {rig['name']}\n\n")
    w("Generated by `tools/rig.py init` from `rig.json`. Each preset writes **only its own lane's channels**, so lanes never wipe each other.\n\n")
    w("Cell text such as `red`, `Red - Rotate` or `SC Red` resolves to `<lane short> <Color>[ - <Variant>]`. `off` zeros only that lane. Anything else is built from `rig.json` values or the fixture's channel table (`tools/rig.py inspect`).\n\n")
    w("## Lanes\n\n| CSV column | Fixture | Channels (relative) | DMX |\n|---|---|---|---|\n")
    fx = {f["id"]: f for f in rig["fixtures"]}
    for ln in rig["lanes"]:
        d = lane_abs_channels(rig, ln)
        rng = f"{d[0]}-{d[-1]}" if d == list(range(d[0], d[-1] + 1)) else ",".join(map(str, d))
        chs = ln["channels"]
        crng = f"{chs[0]}-{chs[-1]}" if chs == list(range(chs[0], chs[-1] + 1)) else ",".join(map(str, chs))
        w(f"| {ln['column']} | {fx[ln['fixture']]['name']} (ID {ln['fixture']}) | {crng} | {rng} |\n")
    w("\n## Presets\n\n")
    for ln in rig["lanes"]:
        names = [s["name"] for s in lib if s["lane"] is ln]
        w(f"**{ln['column']}** (`Basic Presets/{ln['column']}`): " + ", ".join(f"`{n}`" for n in names) + "\n\n")
        for c in ln.get("constraints", []):
            w(f"- Constraint: {c}\n")
        if ln.get("constraints"):
            w("\n")
    return o.getvalue()


# ---------------------------------------------------------------- commands

def cmd_find(a):
    hits = search_qxf(a.text)
    for p, mfr, model in hits[:40]:
        print(f"{mfr} | {model}")
    if len(hits) > 40:
        print(f"... {len(hits) - 40} more (refine the search)")
    if hits:
        print("Use the exact Manufacturer and Model above in rig.json and `rig.py inspect`.")
    else:
        dirs = fixture_dirs()
        print("no matches." + ("" if dirs else " No QLC+ fixture folders found; set QLC_FIXTURE_DIRS."))


def cmd_inspect(a):
    p = find_qxf(a.manufacturer, a.model)
    if not p:
        hits = search_qxf(a.manufacturer + " " + a.model)
        if len(hits) == 1:
            p = hits[0][0]
        else:
            msg = "closest matches:\n  " + "\n  ".join(f"{m} | {mo}" for _, m, mo in hits[:15]) if hits else "no similar definitions."
            sys.exit(f"no exact definition for '{a.manufacturer}' '{a.model}'. Run `rig.py find`; {msg}\nIf QLC+ has no definition, ask the user for the channel list.")
    d = load_qxf(p)
    print(f"{d['manufacturer']} {d['model']} ({d['type']})  [{p}]")
    for mname, chans in d["modes"].items():
        if a.mode and a.mode != mname:
            continue
        print(f"\nMode '{mname}': {len(chans)} channels")
        for i, ch in enumerate(chans, 1):
            role, conf = guess_role(ch)
            print(f"  {i:>3}  {ch['name']}  [{ch['group'] or '-'}]  role~{role}{'?' if conf == 'low' else ''}")
            if a.caps:
                for c in ch["caps"]:
                    print(f"         {c['min']}-{c['max']}  {c['label']}")


def cmd_scaffold(a):
    rig = load_rig(a.rig)
    rig.setdefault("schema_version", 1)
    rig.setdefault("universes", [{"id": 0, "name": "Universe 1"}])
    lanes, notes = [], []
    for f in rig["fixtures"]:
        f.setdefault("name", f.get("label") or f"{f['manufacturer']} {f['model']}")
        f.setdefault("label", f["name"])
        p = find_qxf(f["manufacturer"], f["model"])
        if not p:
            notes.append(f"fixture {f['id']}: no definition for {f['manufacturer']} {f['model']}; fill channels/lanes by hand")
            continue
        d = load_qxf(p)
        if f["mode"] not in d["modes"]:
            notes.append(f"fixture {f['id']}: mode '{f['mode']}' not found; choose one of {list(d['modes'])}")
            continue
        chans = d["modes"][f["mode"]]
        f["channels"] = len(chans)
        if rig.get("lanes") and not a.force:
            continue
        lane, conf = propose_lane(f, chans)
        lanes.append(lane)
        notes += [f"fixture {f['id']} ({f['label']}): {c}" for c in conf]
    if not rig.get("lanes") or a.force:
        rig["lanes"] = lanes
    out = a.out or a.rig
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(rig, fh, indent=2, ensure_ascii=False); fh.write("\n")
    print(f"wrote {out} with {len(rig['lanes'])} lane(s) (one per fixture). Split or merge lanes, then run validate.")
    for n in notes:
        print("  review:", n)


def parse_ranges(text):
    out = []
    for part in text.split(","):
        part = part.strip()
        if "-" in part:
            x, y = part.split("-"); out += list(range(int(x), int(y) + 1))
        elif part:
            out.append(int(part))
    return out


def cmd_split(a):
    rig = load_rig(a.rig)
    idx = next((i for i, l in enumerate(rig["lanes"]) if l["column"] == a.lane), None)
    if idx is None:
        sys.exit(f"no lane '{a.lane}'; lanes: {[l['column'] for l in rig['lanes']]}")
    old = rig["lanes"][idx]
    fx = {f["id"]: f for f in rig["fixtures"]}[old["fixture"]]
    p = find_qxf(fx["manufacturer"], fx["model"])
    chans = load_qxf(p)["modes"][fx["mode"]] if p else None
    new = []
    for spec in a.parts:
        name, _, rng = spec.partition("=")
        rels = parse_ranges(rng)
        bad = [c for c in rels if c not in old["channels"]]
        if not name or not rels or bad:
            sys.exit(f"bad part '{spec}': use Name=1-10,12 with channels from the lane {old['channels']}")
        if chans:
            lane, conf = propose_lane(fx, chans, rels, name)
            for c in conf:
                print(f"  review: {name}: {c}")
        else:
            lane = {"column": name, "short": name, "fixture": fx["id"], "channels": rels,
                    "roles": {str(c): old["roles"][str(c)] for c in rels}}
        if old.get("constraints"):
            lane["constraints"] = old["constraints"]
        new.append(lane)
    rig["lanes"][idx:idx + 1] = new
    with open(a.rig, "w", encoding="utf-8") as fh:
        json.dump(rig, fh, indent=2, ensure_ascii=False); fh.write("\n")
    print(f"split '{a.lane}' into {[l['column'] for l in new]}; channels not listed are no longer written by any lane")


def cmd_validate(a):
    rig = load_rig(a.rig)
    errs, warns = validate(rig)
    for x in warns:
        print("WARN:", x)
    for x in errs:
        print("ERROR:", x)
    print("OK" if not errs else f"{len(errs)} error(s)")
    sys.exit(1 if errs else 0)


def cmd_init(a):
    rig = load_rig(a.rig)
    errs, warns = validate(rig)
    for x in warns:
        print("WARN:", x)
    if errs:
        for x in errs:
            print("ERROR:", x)
        sys.exit("fix rig.json first")
    out = a.out or os.path.dirname(os.path.abspath(a.rig))
    os.makedirs(out, exist_ok=True)
    lib = build_library(rig)
    files = {
        f"{rig['name']} Starter.qxw": write_starter_qxw(rig, lib),
        "light_map_template.csv": write_csv_template(rig, lib),
        "SCENE_LIBRARY.md": write_library_md(rig, lib),
    }
    for name, text in files.items():
        with open(os.path.join(out, name), "w", encoding="utf-8") as fh:
            fh.write(text)
        print("wrote", os.path.join(out, name))
    print(f"{len(lib)} scenes, {len(rig['lanes'])} lanes")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("find"); s.add_argument("text"); s.set_defaults(f=cmd_find)
    s = sp.add_parser("inspect"); s.add_argument("manufacturer"); s.add_argument("model")
    s.add_argument("--mode"); s.add_argument("--caps", action="store_true", help="show value ranges"); s.set_defaults(f=cmd_inspect)
    s = sp.add_parser("scaffold"); s.add_argument("rig"); s.add_argument("--out")
    s.add_argument("--force", action="store_true", help="replace existing lanes"); s.set_defaults(f=cmd_scaffold)
    s = sp.add_parser("split"); s.add_argument("rig"); s.add_argument("lane")
    s.add_argument("parts", nargs="+", metavar="Name=1-10"); s.set_defaults(f=cmd_split)
    s = sp.add_parser("validate"); s.add_argument("rig"); s.set_defaults(f=cmd_validate)
    s = sp.add_parser("init"); s.add_argument("rig"); s.add_argument("--out"); s.set_defaults(f=cmd_init)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
