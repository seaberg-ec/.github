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
        "figures": [("250", "t", "AHC crane, 3,000 m"), ("1,230", "m²", "Free deck"), ("110", "POB", "Accommodation")],
    },
    {
        "name": "Normand Mermaid",
        "type": "DP3 subsea vessel",
        "access": "Availability secured for Q1 2027",
        "image": IMG / "fleet/normand-mermaid.jpg",
        "focus": (0.52, 0.66),
        "figures": [("100", "t", "AHC crane"), ("765", "m²", "Cargo deck"), ("2", "×", "Work-class ROVs")],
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

CAPS_TEXT = "Subsea & Offshore Engineering Construction & Installation Inspection, Maintenance & Repair Offshore Wind Engineering Decommissioning & Recovery Bridging concept to execution with studies, installation analysis and operational planning. Subsea structure installation and light construction, supported by a 250 t active-heave crane. ROV-supported IMR campaigns that keep subsea infrastructure inspected, serviced and online. Cable and foundation support, walk-to-work and survey for offshore wind developments. Safe recovery, recycling and seabed clean-up at the end of an asset's working life."

# ---------------------------------------------------------------- font

ALL_TEXT = json.dumps([ASSETS, VALUES, PLACES, CAPS_TEXT], ensure_ascii=False, default=str) + (
    "One contract. Every depth. Offshore project integrator Black Sea and Eastern Mediterranean "
    "FLEET VALUES LOCATIONS CAPABILITIES What we are capable of Five disciplines. One contract. The vessel, the ROVs, the survey spread and the engineering, held by Seaberg from quay to seabed. Representative render  The vessel that fits the scope Two offices and an operational base in three countries "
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
    crop_top, crop_bottom, crop_left, crop_right = 0, 3950, 1810, 3060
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
# The site's lineup: one photo panel per asset, the active one wide. Every
# five seconds the next panel widens, and its figures show below the lineup.

PANEL_EASE = "0.2 0.7 0.2 1"


def smil(attr, keys, values, dur, splines=None, fmt="{:.1f}"):
    """A looping SMIL animation; SMIL runs inside SVG shown as an image."""
    vals = ";".join(v if isinstance(v, str) else fmt.format(v) for v in values)
    kt = ";".join(f"{k:.4f}" for k in keys)
    spline = f' calcMode="spline" keySplines="{";".join(splines)}"' if splines else ""
    return f'<animate attributeName="{attr}" dur="{dur}s" repeatCount="indefinite" keyTimes="{kt}" values="{vals}"{spline}/>'


def fleet():
    h = 640
    n, hold, tr = len(ASSETS), 5.0, 0.7
    cycle = n * hold
    lx, ly, lw, lh, gap = 40, 150, W - 80, 300, 8
    unit = (lw - gap * (n - 1)) / (n - 1 + 2.1)

    def layout(k):
        widths = [unit * 2.1 if i == k else unit for i in range(n)]
        xs, x = [], lx
        for w_ in widths:
            xs.append(x)
            x += w_ + gap
        return xs, widths

    states = [layout(k) for k in range(n)]
    times, seq = [0.0], [n - 1]
    for k in range(n):
        times += [k * hold + tr, (k + 1) * hold]
        seq += [k, k]
    keys = [t / cycle for t in times]
    splines = [PANEL_EASE if j % 2 == 0 else "0 0 1 1" for j in range(len(times) - 1)]

    def anim(attr, fn, fmt="{:.1f}"):
        return smil(attr, keys, [fn(k) for k in seq], cycle, splines, fmt)

    iw, ih = 420, lh
    panels, details = "", ""
    for i, a in enumerate(ASSETS):
        photo = image_b64(cover(a["image"], iw * 2, ih * 2, a["focus"]), quality=74)
        px = lambda k, i=i: states[k][0][i]
        pw = lambda k, i=i: states[k][1][i]
        active = lambda k, i=i: 1 if k == i else 0
        x0 = px(n - 1)
        caption = (
            f'<text x="{x0 + 16:.1f}" y="{ly + 26}" font-size="11" fill="{PAPER}" fill-opacity=".7">{escape(a["caption"])}'
            + anim("x", lambda k: px(k) + 16)
            + anim("opacity", active, "{}")
            + "</text>"
            if a.get("caption")
            else ""
        )
        panels += (
            f'<clipPath id="c{i}"><rect x="{x0:.1f}" y="{ly}" width="{pw(n - 1):.1f}" height="{lh}">'
            + anim("x", px) + anim("width", pw)
            + f'</rect></clipPath><g clip-path="url(#c{i})">'
            f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" fill="#0B0D12"/>'
            f'<image x="{x0 + (pw(n - 1) - iw) / 2:.1f}" y="{ly}" width="{iw}" height="{ih}" href="{photo}">'
            + anim("x", lambda k: px(k) + (pw(k) - iw) / 2)
            + "</image>"
            f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" fill="url(#shade)"/>'
            + caption
            + f'<text x="{x0 + 16:.1f}" y="{ly + lh - 62}" font-size="11" fill="{PAPER}" fill-opacity=".55" letter-spacing="1.2">{i + 1:02d}'
            + anim("x", lambda k: px(k) + 16) + "</text>"
            + f'<text x="{x0 + 16:.1f}" y="{ly + lh - 38}" font-size="17" fill="{PAPER}" font-weight="600" letter-spacing="-0.3">{escape(a["name"])}'
            + anim("x", lambda k: px(k) + 16) + "</text>"
            + f'<text x="{x0 + 16:.1f}" y="{ly + lh - 18}" font-size="12" fill="{PAPER}" fill-opacity=".65" opacity="0">{escape(a["type"])}'
            + anim("x", lambda k: px(k) + 16) + anim("opacity", active, "{}") + "</text>"
            + "</g>"
        )
        figs = ""
        for j, (v, unit_, label) in enumerate(a["figures"]):
            fx = 440 + j * 180
            unit_span = f'<tspan font-size="15" fill-opacity=".62" dx="5">{escape(unit_)}</tspan>' if unit_ else ""
            figs += (
                f'<text x="{fx}" y="{ly + lh + 82}" font-size="30" fill="{PAPER}" font-weight="500" letter-spacing="-0.6">{escape(v)}{unit_span}</text>'
                + text(fx, ly + lh + 104, label, 12, PAPER, 400, 0.5)
            )
        details += (
            f'<g opacity="0">'
            + anim("opacity", active, "{}")
            + text(W - 40, 56, f"{i + 1:02d} / {n:02d}", 12, PAPER, 500, 0.62, track=1.2, anchor="end")
            + text(lx, ly + lh + 72, a["name"], 24, PAPER, 500, track=-0.5)
            + text(lx, ly + lh + 96, a["type"], 14, PAPER, 400, 0.62)
            + text(lx, ly + lh + 116, a["access"], 12, PAPER, 400, 0.5)
            + figs
            + "</g>"
        )
    defs = (
        '<defs><linearGradient id="shade" x1="0" x2="0" y1="0" y2="1">'
        f'<stop offset=".45" stop-color="{ABYSS}" stop-opacity="0"/><stop offset="1" stop-color="{ABYSS}" stop-opacity=".88"/>'
        "</linearGradient></defs>"
    )
    body = (
        defs
        + f'<rect width="{W}" height="{h}" fill="{ABYSS}"/>'
        + kicker(40, 56, "Fleet", PAPER)
        + text(40, 112, "The vessel that fits the scope", 40, PAPER, 500, track=-1)
        + panels
        + f'<line x1="{lx}" x2="{W - 40}" y1="{ly + lh + 32}" y2="{ly + lh + 32}" stroke="{PAPER}" stroke-opacity=".16"/>'
        + details
    )
    write("fleet.svg", svg(h, body))


# ---------------------------------------------------------------- capabilities
# Each card is a small Seaberg poster, as on the site: paper above the line,
# abyss below, and the object across it in ink dots above and bone dots below.
# In turn, each card's line rises and its deep turns cobalt, as on hover.

CAPS = [
    ("subsea-offshore-engineering", "Subsea & Offshore Engineering", "Bridging concept to execution with studies, installation analysis and operational planning."),
    ("construction-installation", "Construction & Installation", "Subsea structure installation and light construction, supported by a 250 t active-heave crane."),
    ("inspection-maintenance-repair", "Inspection, Maintenance & Repair", "ROV-supported IMR campaigns that keep subsea infrastructure inspected, serviced and online."),
    ("offshore-wind-engineering", "Offshore Wind Engineering", "Cable and foundation support, walk-to-work and survey for offshore wind developments."),
    ("decommissioning-recovery", "Decommissioning & Recovery", "Safe recovery, recycling and seabed clean-up at the end of an asset's working life."),
]


def mask_png(path):
    a = np.asarray(Image.open(path))[..., -1]
    buf = io.BytesIO()
    Image.fromarray(((a > 0) * 255).astype("uint8")).convert("1").save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def capabilities():
    cols, gap, top = 3, 16, 136
    cw = (W - 80 - gap * (cols - 1)) / cols
    ch = cw * 5 / 4
    h = round(top + 2 * ch + gap + 40)
    slot, rise = 3.0, 0.7
    cycle = slot * len(CAPS)
    plates = LANDING / "public/img/capabilities/plates"
    cards = ""
    for i, (slug, title, body) in enumerate(CAPS):
        x = 40 + (i % cols) * (cw + gap)
        y = top + (i // cols) * (ch + gap)
        l0, l1 = y + ch * 0.382, y + ch * 0.34
        t0 = i * slot
        times = sorted({0.0, t0, t0 + rise, t0 + slot - rise, t0 + slot, cycle})
        at = lambda t: 1 if t0 + rise <= t <= t0 + slot - rise else 0
        keys = [t / cycle for t in times]
        up = [at(t) for t in times]
        spl = [PANEL_EASE] * (len(times) - 1)
        line = lambda: [l1 if u else l0 for u in up]
        an = lambda attr, vals, fmt="{:.1f}": smil(attr, keys, vals, cycle, spl, fmt)
        above, below = mask_png(plates / f"{slug}-above.png"), mask_png(plates / f"{slug}-below.png")
        title_lines = wrap(title, 19, cw * 0.58)
        body_lines = wrap(body, 13, cw - 44 - 44)
        shift = an("transform", [f"0 {(l1 - l0) if u else 0:.1f}" for u in up], "{}").replace(
            "<animate ", '<animateTransform type="translate" '
        )
        cards += (
            f'<mask id="ma{i}"><image x="{x:.1f}" y="{y:.1f}" width="{cw:.1f}" height="{ch:.1f}" href="{above}"/></mask>'
            f'<mask id="mb{i}"><image x="{x:.1f}" y="{y:.1f}" width="{cw:.1f}" height="{ch:.1f}" href="{below}"/></mask>'
            f'<clipPath id="ka{i}"><rect x="{x:.1f}" y="{y:.1f}" width="{cw:.1f}" height="{l0 - y:.1f}">{an("height", [v - y for v in line()])}</rect></clipPath>'
            f'<clipPath id="kb{i}"><rect x="{x:.1f}" y="{l0:.1f}" width="{cw:.1f}" height="{y + ch - l0:.1f}">{an("y", line())}{an("height", [y + ch - v for v in line()])}</rect></clipPath>'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="{PAPER}"/>'
            f'<rect x="{x:.1f}" y="{l0:.1f}" width="{cw:.1f}" height="{y + ch - l0:.1f}" fill="{ABYSS}">'
            + an("y", line()) + an("height", [y + ch - v for v in line()])
            + an("fill", [COBALT if u else ABYSS for u in up], "{}")
            + "</rect>"
            f'<g clip-path="url(#ka{i})"><rect x="{x:.1f}" y="{y:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="{INK}" mask="url(#ma{i})"/></g>'
            f'<g clip-path="url(#kb{i})"><rect x="{x:.1f}" y="{y:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="{PAPER}" mask="url(#mb{i})"/></g>'
            + text(x + 22, y + 34, f"{i + 1:02d}", 12, INK, 500, 0.5, track=1.2)
            + "<g>" + shift
            + "".join(
                text(x + 22, l0 - 18 - (len(title_lines) - 1 - k) * 22, t_, 19, INK, 500, track=-0.4)
                for k, t_ in enumerate(title_lines)
            )
            + "</g>"
            + "".join(
                text(x + 22, y + ch - 24 - (len(body_lines) - 1 - k) * 18, t_, 13, PAPER, 400, 0.62)
                for k, t_ in enumerate(body_lines)
            )
            + f'<g transform="translate({x + cw - 22 - 34:.1f} {y + ch - 22 - 34:.1f})">'
            f'<rect width="34" height="34" fill="none" stroke="{PAPER}" stroke-opacity=".16"/>'
            f'<path d="M11 17h12M18 12l5 5-5 5" fill="none" stroke="{PAPER}" stroke-width="1.4"/></g>'
        )
    # The sixth tile is Seaberg itself, so cobalt.
    x, y = 40 + 2 * (cw + gap), top + ch + gap
    dots = "".join(
        f'<circle cx="{cx}" cy="{cy}" r="{r}"/>'
        for r, cy in [(3.6, 21.2), (3.689, 35.6), (4.299, 50), (5.004, 64.4), (5.76, 78.8)]
        for cx in [26.5, 40.9, 55.3, 69.7, 84.1]
    )
    one_body = wrap("The vessel, the ROVs, the survey spread and the engineering, held by Seaberg from quay to seabed.", 13, cw - 60)
    cards += (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="{COBALT}"/>'
        f'<svg x="{x + 22:.1f}" y="{y + 26:.1f}" width="56" height="54" viewBox="20.74 17.6 69.12 66.96" fill="{PAPER}">{dots}</svg>'
        + text(x + 22, y + ch - 150, "Five disciplines.", 30, PAPER, 500, track=-0.8)
        + text(x + 22, y + ch - 116, "One contract.", 30, PAPER, 500, track=-0.8)
        + "".join(text(x + 22, y + ch - 80 + k * 18, t_, 13, PAPER, 400, 0.8) for k, t_ in enumerate(one_body))
    )
    body = (
        f'<rect width="{W}" height="{h}" fill="#E4E1DA"/>'
        + kicker(40, 64, "Capabilities", INK)
        + text(40, 104, "What we are capable of", 34, INK, 500, track=-0.8)
        + cards
    )
    write("capabilities.svg", svg(h, body))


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
    capabilities()
    values()
    locations()
