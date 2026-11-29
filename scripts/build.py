"""Builds the org profile panels in profile/ as self-contained SVG.

Each panel carries its own subset of Archivo, its images and its animation,
because GitHub renders a README's SVG images but strips CSS from the README.

    uv run --with fonttools --with brotli --with pillow --with numpy python -I scripts/build.py \
        ~/Developer/seaberg-landing ~/Developer/seaberg-branding
"""

import base64
import io
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont
import numpy as np
from PIL import Image

LANDING = Path(sys.argv[1]).expanduser()
BRANDING = Path(sys.argv[2]).expanduser()
OUT = Path(__file__).resolve().parent.parent / "profile"

PAPER, ABYSS, COBALT, SIGNAL, INK = "#ECEAE5", "#06080D", "#1A33E0", "#FF5A1F", "#0B0D12"
W = 1000

FONT = LANDING / "node_modules/@fontsource-variable/archivo/files/archivo-latin-wdth-normal.woff2"
GEO = json.loads((LANDING / "src/data/geo/offices-map.json").read_text())
LOCKUP = (BRANDING / "deliverables/logo/svg/seaberg-lockup-ink.svg").read_text()
HOOK = BRANDING / "deliverables/posters/01-hook.png"
IMG = LANDING / "public/img"

# ---------------------------------------------------------------- content

ASSETS = [
    {
        "name": "Normand Jarstein",
        "type": "DP2 subsea construction and IMR vessel",
        "access": "Flagship, chartered from Reach Subsea",
        "image": IMG / "jarstein-hero.jpg",
        "focus": (0.58, 0.5),
        "figures": [("250", "t", "Active heave-compensated crane"), ("1,230", "m²", "Free deck"), ("110", "POB", "Accommodation")],
    },
    {
        "name": "Normand Mermaid",
        "type": "DP3 subsea vessel",
        "access": "Availability secured for Q1 2027",
        "image": IMG / "fleet/normand-mermaid.jpg",
        "focus": (0.52, 0.66),
        "figures": [("100", "t", "Active heave-compensated crane"), ("765", "m²", "Cargo deck"), ("2", "×", "Work-class ROVs")],
    },
    {
        "name": "150Te OCV",
        "type": "Offshore construction vessel",
        "access": "Available for short-term scopes",
        "image": IMG / "news/ocv-150te.jpg",
        "focus": (0.68, 0.46),
        "caption": "Representative render",
        "figures": [("150", "t", "Offshore crane"), ("900", "m²", "Deck, approx."), ("2", "×", "ROVs on board")],
    },
    {
        "name": "DRIX",
        "type": "Uncrewed survey vehicle",
        "access": "Use rights in the Black Sea and Eastern Mediterranean",
        "image": IMG / "fleet/drix.jpg",
        "focus": (0.32, 0.6),
        "figures": [("7.7", "m", "Length"), ("2", "m", "Sensor depth"), ("EM2040", "", "Kongsberg multibeam")],
    },
]

VALUES = [
    ("Safety", "Every operation is planned, briefed and held to the utmost standard. No shortcuts, above or below the surface."),
    ("Efficiency", "One team owns the scope, so decisions do not wait on handovers and vessel days are not lost to them."),
    ("Agile", "A lean organisation with short lines to the people who decide, so the plan can change as fast as conditions do."),
    ("Bold", "We take on demanding scopes and new markets, and back them with engineering done before the vessel leaves the quay."),
    ("Excellence", "Surgical accuracy from concept to execution, backed by modern tonnage and disciplined planning."),
    ("Reactive", "When something fails offshore, clients need a crew and a plan quickly. We answer the call and mobilise fast."),
    ("Grit", "Long campaigns, hard weather, three thousand metres of water. We see the work through to the end."),
]

PLACES = {
    "amsterdam": ("Amsterdam", "Headquarters", "52.37°N 4.90°E"),
    "stavanger": ("Haugesund / Stavanger", "Partners and business development", "58.97°N 5.73°E"),
    "filyos": ("Filyos", "Operational base", "41.57°N 32.03°E"),
}

# ---------------------------------------------------------------- font

ALL_TEXT = json.dumps([ASSETS, VALUES, PLACES], ensure_ascii=False, default=str) + (
    "One contract. Every depth. Offshore project integrator Black Sea and Eastern Mediterranean "
    "FLEET VALUES LOCATIONS The vessel that fits the scope Two offices and an operational base in three countries "
    "Head office Flagship Working depth at Sakarya Sakarya gas field 2,163 m Depth 50 200 1,000 3,000 "
    "NOAA ETOPO1 Natural Earth 0123456789 /°.,·×²–:()"
)


def font_face():
    font = TTFont(FONT)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "tnum"]
    sub = subset.Subsetter(opts)
    sub.populate(text=ALL_TEXT)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (
        "@font-face{font-family:A;font-weight:100 900;font-stretch:62% 125%;"
        f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
        "text{font-family:A,Arial,sans-serif;font-kerning:normal;font-variant-numeric:tabular-nums}"
    )


FACE = font_face()
_metrics = TTFont(FONT)
_cmap, _hmtx, _upm = _metrics.getBestCmap(), _metrics["hmtx"], _metrics["head"].unitsPerEm


def width(s, size):
    return sum(_hmtx[_cmap.get(ord(c), _cmap[ord("n")])][0] for c in s) * size / _upm


def wrap(s, size, max_w):
    lines, line = [], ""
    for word in s.split():
        trial = f"{line} {word}".strip()
        if line and width(trial, size) > max_w:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


# ---------------------------------------------------------------- svg helpers


def text(x, y, s, size, fill, weight=400, opacity=1, track=0, anchor="start", extra=""):
    attrs = f'x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" font-weight="{weight}"'
    if opacity != 1:
        attrs += f' fill-opacity="{opacity}"'
    if track:
        attrs += f' letter-spacing="{track:g}"'
    if anchor != "start":
        attrs += f' text-anchor="{anchor}"'
    return f"<text {attrs}{extra}>{escape(s)}</text>"


def kicker(x, y, s, fill, opacity=0.62):
    return text(x, y, s.upper(), 12, fill, 600, opacity, track=2.4)


def svg(h, body, style=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}">'
        f"<style>{FACE}{style}</style>{body}</svg>"
    )


def image_b64(img, fmt="WEBP", quality=78):
    buf = io.BytesIO()
    img.save(buf, fmt, quality=quality, method=6)
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(buf.getvalue()).decode()


def cover(path, w, h, focus):
    """Crops an image to w×h around a focus point, like object-fit: cover."""
    im = Image.open(path).convert("RGB")
    scale = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    x = round((im.width - w) * focus[0])
    y = round((im.height - h) * focus[1])
    return im.crop((x, y, x + w, y + h))


def cutout(im, split):
    """Makes the poster's paper and abyss grounds transparent, keeping the object."""
    a = np.asarray(im).astype(np.float32)
    ground = np.empty_like(a)
    ground[:split] = (236, 234, 229)
    ground[split:] = (6, 8, 13)
    diff = np.abs(a - ground).max(axis=2)
    alpha = np.clip((diff - 6) * 4, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([a.astype(np.uint8), alpha]), "RGBA")


def lockup(x, y, w, fill):
    vb = re.search(r'viewBox="([^"]+)"', LOCKUP).group(1)
    inner = re.search(r"<g[^>]*>(.*)</g>", LOCKUP, re.S).group(1)
    vw, vh = (float(v) for v in vb.split()[2:])
    return f'<svg x="{x}" y="{y}" width="{w}" height="{w * vh / vw:.1f}" viewBox="{vb}"><g fill="{fill}">{inner}</g></svg>'


def write(name, content):
    (OUT / name).write_text(content)
    print(f"profile/{name}  {len(content.encode()) // 1024} KB")


# ---------------------------------------------------------------- hero
# The poster layout in landscape: the brand line above the waterline on paper,
# the dithered crane hook hanging through it, the facts below it on abyss.


def hero():
    h = 600
    poster = Image.open(HOOK).convert("RGB")
    crop_top, crop_bottom, crop_left, crop_right = 0, 3650, 1800, 3000
    split_src = 1728  # the poster's waterline, in source pixels
    hook = poster.crop((crop_left, crop_top, crop_right, crop_bottom))
    hook_h = h
    hook_w = round(hook.width * hook_h / hook.height)
    split = round((split_src - crop_top) * hook_h / hook.height)
    hook = cutout(hook, split_src - crop_top).resize((hook_w * 2, hook_h * 2), Image.LANCZOS)
    hx = W - hook_w - 40

    facts = [("Head office", "Amsterdam"), ("Flagship", "Normand Jarstein"), ("Working depth at Sakarya", "2,163 m")]
    rows = "".join(
        text(40 + i * 200, split + 64, k, 12, PAPER, 400, 0.5) + text(40 + i * 200, split + 88, v, 16, PAPER, 500)
        for i, (k, v) in enumerate(facts)
    )
    body = (
        f'<rect width="{W}" height="{split}" fill="{PAPER}"/>'
        f'<rect y="{split}" width="{W}" height="{h - split}" fill="{ABYSS}"/>'
        f'<image x="{hx}" y="0" width="{hook_w}" height="{hook_h}" href="{image_b64(hook, quality=82)}"/>'
        + lockup(40, 38, 150, INK)
        + text(40, split - 96, "One contract.", 64, INK, 500, track=-1.6)
        + text(40, split - 28, "Every depth.", 64, INK, 500, track=-1.6)
        + f'<g class="below">{rows}</g>'
        + text(40, h - 58, "Offshore project integrator", 15, PAPER, 500)
        + text(40, h - 36, "Black Sea and Eastern Mediterranean", 15, PAPER, 400, 0.62)
    )
    style = (
        ".below{animation:rise 1.2s cubic-bezier(.2,.7,.2,1) both .3s}"
        "@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}"
        "@media (prefers-reduced-motion:reduce){.below{animation:none}}"
    )
    write("hero.svg", svg(h, body, style))


# ---------------------------------------------------------------- fleet
# Below the line, so dense: one asset at a time with its figures, crossfading
# every five seconds, with a progress bar per asset.


def fleet():
    h = 600
    n, hold = len(ASSETS), 5
    cycle = n * hold
    px, py, pw, ph = 40, 156, 560, 360
    tx = 640
    slides = []
    for i, a in enumerate(ASSETS):
        photo = image_b64(cover(a["image"], pw * 2, ph * 2, a["focus"]), quality=74)
        caption = text(px + 16, py + ph - 16, a["caption"], 12, PAPER, 400, 0.8) if a.get("caption") else ""
        figs = ""
        for j, (v, unit, label) in enumerate(a["figures"]):
            fy = py + 140 + j * 74
            unit_span = f'<tspan font-size="16" fill-opacity=".62" dx="6">{escape(unit)}</tspan>' if unit else ""
            figs += (
                f'<line x1="{tx}" x2="{W - 40}" y1="{fy - 44}" y2="{fy - 44}" stroke="{PAPER}" stroke-opacity=".16"/>'
                f'<text x="{tx}" y="{fy}" font-size="34" fill="{PAPER}" font-weight="500" letter-spacing="-0.6">{escape(v)}{unit_span}</text>'
                + text(tx, fy + 20, label, 12, PAPER, 400, 0.5)
            )
        slides.append(
            f'<g class="s" style="animation-delay:{i * hold}s">'
            f'<image x="{px}" y="{py}" width="{pw}" height="{ph}" href="{photo}"/>'
            + caption
            + text(W - 40, 56, f"{i + 1:02d} / {n:02d}", 12, PAPER, 500, 0.62, track=1.2, anchor="end")
            + text(tx, py + 26, a["name"], 30, PAPER, 500, track=-0.6)
            + text(tx, py + 54, a["type"], 15, PAPER, 400, 0.62)
            + text(tx, py + 76, a["access"], 13, PAPER, 400, 0.5)
            + figs
            + "</g>"
        )
    gap = 8
    bw = (W - 80 - gap * (n - 1)) / n
    bars = "".join(
        f'<rect x="{40 + i * (bw + gap):.1f}" y="{h - 44}" width="{bw:.1f}" height="2" fill="{PAPER}" fill-opacity=".16"/>'
        f'<rect class="b" style="animation-delay:{i * hold}s" x="{40 + i * (bw + gap):.1f}" y="{h - 44}" width="{bw:.1f}" height="2" fill="{PAPER}"/>'
        for i in range(n)
    )
    f = 0.5 / cycle * 100
    s = hold / cycle * 100
    style = (
        f".s{{opacity:0;animation:show {cycle}s infinite both}}"
        f"@keyframes show{{0%{{opacity:0}}{f:.2f}%{{opacity:1}}{s - f:.2f}%{{opacity:1}}{s:.2f}%{{opacity:0}}100%{{opacity:0}}}}"
        f".b{{transform-box:fill-box;transform-origin:left;transform:scaleX(0);animation:fill {cycle}s linear infinite both}}"
        f"@keyframes fill{{0%{{transform:scaleX(0)}}{s:.2f}%{{transform:scaleX(1)}}{s + 0.01:.2f}%{{transform:scaleX(0)}}100%{{transform:scaleX(0)}}}}"
        "@media (prefers-reduced-motion:reduce){.s,.b{animation:none}.s:first-of-type{opacity:1}}"
    )
    body = (
        f'<rect width="{W}" height="{h}" fill="{ABYSS}"/>'
        + kicker(40, 56, "Fleet", PAPER)
        + text(40, 112, "The vessel that fits the scope", 40, PAPER, 500, track=-1)
        + "".join(slides)
        + bars
    )
    write("fleet.svg", svg(h, body, style))


# ---------------------------------------------------------------- values
# Above the line, so calm: seven words, each with the sentence behind it.


def values():
    cols, gap, top = 4, 32, 112
    cw = (W - 80 - gap * (cols - 1)) / cols
    wrapped = [wrap(body, 14, cw) for _, body in VALUES]
    row_h = [0, 0]
    for i, lines in enumerate(wrapped):
        row_h[i // cols] = max(row_h[i // cols], 92 + len(lines) * 21)
    h = top + row_h[0] + 40 + row_h[1] + 24
    cells = ""
    for i, ((name, _), lines) in enumerate(zip(VALUES, wrapped)):
        x = 40 + (i % cols) * (cw + gap)
        y = top + (0 if i < cols else row_h[0] + 40)
        cells += (
            f'<line x1="{x:.1f}" x2="{x + cw:.1f}" y1="{y}" y2="{y}" stroke="{INK}" stroke-opacity=".16"/>'
            + text(x, y + 28, f"{i + 1:02d}", 12, INK, 500, 0.5, track=1.2)
            + text(x, y + 66, name, 28, INK, 500, track=-0.6)
            + "".join(text(x, y + 96 + k * 21, line, 14, INK, 400, 0.62) for k, line in enumerate(lines))
        )
    x = 40 + 3 * (cw + gap)
    y = top + row_h[0] + 40
    mark = lockup(x, y + row_h[1] - 40, 120, INK)
    body = f'<rect width="{W}" height="{h}" fill="{PAPER}"/>' + kicker(40, 64, "Values", INK) + cells + mark
    write("values.svg", svg(h, body))


# ---------------------------------------------------------------- locations
# Cobalt fills maps. The sea is drawn as a sounding: every dot sized by the
# depth under it. One Signal point, where the work is: the Sakarya field.


def locations():
    vw, vh = GEO["viewBox"]
    h = vh
    dots = "".join(
        f'<path d="{b["d"]}" stroke-width="{b["w"] * 1.15:.2f}" stroke-opacity="{min(b["o"] * 1.5, 0.95):.2f}"/>' for b in GEO["halftone"]
    )
    arcs = "".join(f'<path class="arc" d="{d}"/>' for d in GEO["arcs"].values())
    pts = GEO["points"]
    sx, sy = GEO["sakarya"]

    def place(key, dx, dy, anchor="start"):
        x, y = pts[key]
        name, role, coord = PLACES[key]
        tx = x + dx
        return (
            f'<circle cx="{x}" cy="{y}" r="5" fill="{PAPER}"/>'
            f'<circle cx="{x}" cy="{y}" r="10" fill="none" stroke="{PAPER}" stroke-opacity=".5"/>'
            + text(tx, y + dy, name, 18, PAPER, 500, anchor=anchor)
            + text(tx, y + dy + 20, role, 13, PAPER, 400, 0.75, anchor=anchor)
            + text(tx, y + dy + 38, coord, 12, PAPER, 400, 0.62, anchor=anchor)
        )

    legend_y = h - 44
    legend = text(40, legend_y - 22, "Depth", 12, PAPER, 500, 0.62)
    for i, item in enumerate(GEO["legend"]):
        lx = 40 + i * 78
        legend += (
            f'<circle cx="{lx + item["w"]}" cy="{legend_y}" r="{item["w"] * 1.6:.2f}" fill="{PAPER}" fill-opacity="{item["o"]}"/>'
            + text(lx + 14, legend_y + 4, f'{item["d"]:,} m', 12, PAPER, 400, 0.62)
        )
    body = (
        f'<rect width="{W}" height="{h}" fill="{COBALT}"/>'
        f'<g transform="scale({W / vw})" fill="none" stroke="{PAPER}" stroke-linecap="round">{dots}</g>'
        f'<g fill="none" stroke="{PAPER}" stroke-opacity=".55" stroke-width="1.2" stroke-dasharray="2 5">{arcs}</g>'
        f'<rect y="{h - 300}" width="{W * 0.62:.0f}" height="300" fill="url(#fade)"/>'
        + kicker(40, h - 206, "Locations", PAPER, 0.75)
        + text(40, h - 156, "Two offices and an operational base", 34, PAPER, 500, track=-0.8)
        + text(40, h - 116, "in three countries, run from Amsterdam", 34, PAPER, 500, 0.62, track=-0.8)
        + place("amsterdam", 20, -4)
        + place("stavanger", 20, -4)
        + place("filyos", 20, 30)
        + f'<circle class="ping" cx="{sx}" cy="{sy}" r="6" fill="none" stroke="{SIGNAL}" stroke-width="2"/>'
        f'<circle cx="{sx}" cy="{sy}" r="6" fill="{SIGNAL}"/>'
        + text(sx - 18, sy - 22, "Sakarya gas field", 16, PAPER, 500, anchor="end")
        + text(sx - 18, sy - 4, "2,163 m of water", 12, PAPER, 400, 0.62, anchor="end")
        + legend
        + text(40 + 4 * 78 + 12, legend_y + 4, "NOAA ETOPO1, Natural Earth", 11, PAPER, 400, 0.5)
    )
    defs = (
        f'<defs><radialGradient id="fade" cx="0" cy="1" r="1">'
        f'<stop offset=".5" stop-color="{COBALT}" stop-opacity=".96"/><stop offset="1" stop-color="{COBALT}" stop-opacity="0"/>'
        "</radialGradient></defs>"
    )
    style = (
        ".arc{animation:flow 2.4s linear infinite}@keyframes flow{to{stroke-dashoffset:-14}}"
        ".ping{transform-box:fill-box;transform-origin:center;animation:ping 2.4s cubic-bezier(.2,.7,.2,1) infinite}"
        "@keyframes ping{0%{transform:scale(1);opacity:.9}100%{transform:scale(4.5);opacity:0}}"
        f"text{{paint-order:stroke;stroke:{COBALT};stroke-width:5px;stroke-linejoin:round}}"
        "@media (prefers-reduced-motion:reduce){.arc,.ping{animation:none}}"
    )
    write("locations.svg", svg(h, defs + body, style))


if __name__ == "__main__":
    hero()
    fleet()
    values()
    locations()
