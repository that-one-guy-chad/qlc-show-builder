# Garage DMX Guide

Channel maps and value tables for inventing looks that are **not** in the scene library.

- Stock colors / offs / lasers / strobes / washes → [SCENE_LIBRARY.md](SCENE_LIBRARY.md) (copy preset `FixtureVal`).
- Custom levels, mixes, chase/fade/sound modes, strobe rates, rotation speeds, odd combos → use this guide.

Sources: COLORstrip / COLORstrip Mini UM Rev. 1; GigBAR 2 UM Rev. 5.

---

## Garage patch (Universe 1)

QLC **Address** is **0-based** (Address `0` = DMX start **1**). This guide uses **1-based** DMX starts.

| Label | Fixture name (Garage Starter) | Mode | Start | Range |
|-------|------------------------------|------|------:|-------|
| **CS1** | ColorStrip Mini 1 - Ceiling | 4-CH | **1** | 1–4 |
| **Aux** | ColorStrip Mini 2 - Aux | 4-CH | **5** | 5–8 |
| **GB** | GigBAR 2 - Ceiling | **23CH** | **17** | 17–39 |

Channels **9–16** unused. Absolute DMX for GigBAR relative CH *n* = **16 + n**.

### Absolute channel roles

| DMX # | Fixture | Rel | Role |
|------:|---------|----:|------|
| 1–4 | CS1 | 1–4 | Mode · Speed/R/fade · Strobe/G · Blue |
| 5–8 | Aux | 1–4 | same as CS1 |
| 17–21 | GB | 1–5 | Par 1 R/G/B/UV + dimmer/strobe |
| 22–26 | GB | 6–10 | Par 2 R/G/B/UV + dimmer/strobe |
| 27–29 | GB | 11–13 | Derby 1 color / strobe / rotation |
| 30–32 | GB | 14–16 | Derby 2 color / strobe / rotation |
| 33–35 | GB | 17–19 | Laser color / strobe / rotation |
| 36–39 | GB | 20–23 | Strobe patterns / white dim / UV dim / speed |

---

## When to synthesize (vs presets)

Synthesize only when the library has no match, for example:

- Dim / partial intensity (`50% red`, `down but not off`)
- Non-library colors or RGB mixes (e.g. warm orange, low blue + UV)
- ColorStrip chase / fade / sound-active modes
- Specific strobe Hz, derby/laser spin rates, sound-strobe bands
- Effect combos that aren’t a single preset (after merging what you can from library parts)

**Conventions that match Garage Starter encoding** (use these when inventing so looks stay consistent):

| Fixture | Convention |
|---------|------------|
| ColorStrip | Prefer **RGB mix**: CH1=`215`, then CH2/3/4 = R/G/B 0–255. Avoid static-color CH1 bands unless you explicitly want that mode. |
| GigBAR pars | Color on CH1–4 / CH6–9; dimmer CH5/CH10 = **127** for full level no strobe; **0** = off that par group. Max **3 of 4** of R/G/B/UV at once. |
| GigBAR derby | Color = midpoint of the band (red≈37, green≈62, blue≈87, …). Strobe/rot = 0 unless requested. |
| GigBAR laser | Color = midpoint of band (red≈60, green≈100, both≈140). Rot: slow≈40–60 CW, fast≈100–120. |
| Off | All zeros for that fixture’s channel count. |

QLC `FixtureVal`: **0-based** index,value pairs (CS CH1 → `0,<v>`). Example RGB red strip: `0,215,1,255,2,0,3,0`.

---

## COLORstrip Mini — 4-CH

Both CS1 and Aux. Highest start address: **509**.

### Channel 1 — Mode

| Value | Setting |
|------:|---------|
| 000–009 | No function |
| 010–019 | Static Red |
| 020–029 | Static Green |
| 030–039 | Static Blue |
| 040–049 | Static Yellow |
| 050–059 | Static Magenta |
| 060–069 | Static Cyan |
| 070–079 | Static White |
| 080–089 … 200–209 | Color Chase 1 … 13 (bands of 10) |
| 210–219 | **RGB color mixing** → CH2–4 = R/G/B |
| 220–229 | Color Fade |
| 230–255 | Sound-Active |

### Channels 2–4 (depend on CH1)

| When CH1 is… | CH2 | CH3 | CH4 |
|--------------|-----|-----|-----|
| 080–209 (chases) | Run speed: 000–127 slow→fast; 128–255 sound-active | Strobe if CH1 in 010–119: 000–249 slow→fast; 250–255 sound | — |
| 210–219 (RGB mix) | **Red** 000–255 | **Green** 000–255 | **Blue** 000–255 |
| 220–229 (fade) | Fade speed 000–255 | — | — |
| 010–119 (static / early chase) | — | Strobe 000–249 / 250–255 sound | — |

Manual OCR lists Blue as “when Ch. 1 is 210–119”; typo — RGB mix is **210–219**.

Unused channels in a mode: send **0** unless you want side effects (e.g. raising CH3 strobes static colors).

---

## GigBAR 2 — 23CH (primary)

Garage Starter / shows use **23CH** only. (11CH / 3CH exist on the fixture but are not patched here.)

### Pars — CH1–10

| Rel CH | Function | Values |
|-------:|----------|--------|
| 1–4 | Par 1 R / G / B / UV | 000–255 each |
| 5 | Par 1 dimmer / strobe | 000–127 level from CH1–3; 128–239 strobe slow→fast; 240–249 sound strobe; 250–255 RGB 100% |
| 6–9 | Par 2 R / G / B / UV | 000–255 each |
| 10 | Par 2 dimmer / strobe | same map as CH5 (level from CH6–8) |

### Derbies — CH11–16

| Rel CH | Function | Values |
|-------:|----------|--------|
| 11 / 14 | Derby 1 / 2 color | 000–024 blackout; 025–049 R; 050–074 G; 075–099 B; 100–124 R+G; 125–149 R+B; 150–174 G+B; 175–199 R+G+B; 200–224 auto single; 225–255 auto dual |
| 12 / 15 | Derby 1 / 2 strobe | 000–009 off; 010–239 0–30 Hz; 240–255 sound |
| 13 / 16 | Derby 1 / 2 rotation | 000–004 stop; 005–127 CW slow→fast; 128–133 stop; 134–255 CCW slow→fast |

### Laser — CH17–19

| Rel CH | Function | Values |
|-------:|----------|--------|
| 17 | Laser color | 000–039 blackout; 040–079 red; 080–119 green; 120–159 R+G; 160–199 red + green strobe; 200–239 green + red strobe; 240–255 R+G alternate strobe |
| 18 | Laser strobe | 000–009 off; 010–239 slow→fast; 240–255 sound |
| 19 | Laser rotation | 000–004 stop; 005–127 CW; 128–133 stop; 134–255 CCW |

### Strobe pod — CH20–23

| Rel CH | Function | Values |
|-------:|----------|--------|
| 20 | Strobe patterns | 000–009 blackout; 010–099 white auto 1–9 (bands of 10); 100–109 white manual slow→fast; 110–199 UV auto 1–9; 200–209 UV manual; 210–229 UV sound; 230–255 white sound |
| 21 | White strobe dimmer | 000–255 |
| 22 | UV strobe dimmer | 000–255 |
| 23 | Strobe speed | 000–255 (for CH21 **or** CH22) |

**CH21 and CH22 cannot be used at the same time.**

When composing a custom multi-part look, set only the channel groups you need; leave others at 0 unless persistence already holds them from a prior cue.
