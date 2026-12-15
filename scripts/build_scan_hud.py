#!/usr/bin/env python3
"""build_scan_hud.py - draws assets/facial-scan-hud-dark.svg and -light.svg.

    pip install numpy scipy segno
    python scripts/build_scan_hud.py

An animated, self-contained SVG profile HUD:
  * centre   a procedural 3D wireframe head (generic model, simulated scan) with
             blinking eyes, a scan beam, landmark nodes and skill callouts that
             alternate between an INTEL set and an ML set
  * left     self-rated attributes, typing speed (dial + accuracy), languages
  * right    awards, certifications, education
  * bottom   career timeline, dossier fields, roles, location, QR id card
Content comes from assets/operator.json. Only the head scan is simulated.

Animation is CSS (blink, eye tracking, callout rotation, toasts, typing) plus
SMIL for the scan beam and the mesh illumination band. Under
prefers-reduced-motion everything stops and the face stays fully visible.
"""
from __future__ import annotations

import base64
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hud_geometry import View, bw, hw, path_d  # noqa: E402

try:
    import segno
except ImportError:  # the QR card is skipped if segno is missing
    segno = None

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
D = json.loads((ASSETS / "operator.json").read_text(encoding="utf-8"))

W, H = 1200, 868
MONO = ("'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,"
        "'Liberation Mono','DejaVu Sans Mono',monospace")
FLAG = "FAMED{4ppl13d_1nt3ll1g3nc3_f0r_4_c0mpl3x_w0rld}"

THEMES = {
    "dark": dict(BG="#090d0e", PANEL="#0c1213", LINE="#223130", GRID="#112220", GRID_MAJOR="#1a3532",
                 CY="#2fe8d0", CY_DIM="#1ba89a", CY_HI="#c8fff6", GN="#8cff3a", GN_DIM="#4c9a2a",
                 TXT="#d5e2df", MUTED="#8a9b98", DIM="#5c6c69", BRK="#3a5350", BLK="#2a3a38",
                 TRACK="#16201f", AMBER="#d9a441", VIOLET="#a58bff", FACE="#041412", APBG="#020b0a",
                 VIG0="#0d1415", VIG1="#070a0b", IRIS0="#0c6e66", IRIS1="#083a36",
                 QRBG="#e8f5f2", QRFG="#06201c", GLOW=True),
    "light": dict(BG="#f5f8f8", PANEL="#ffffff", LINE="#c4d2d0", GRID="#e6eeec", GRID_MAJOR="#cfdedb",
                  CY="#0a9a8a", CY_DIM="#37b3a6", CY_HI="#05524a", GN="#2f8a0c", GN_DIM="#3f9a1c",
                  TXT="#10201e", MUTED="#4d6360", DIM="#6b807d", BRK="#97b0ac", BLK="#c7d6d3",
                  TRACK="#dde8e6", AMBER="#b97d12", VIOLET="#6342e0", FACE="#eaf5f3", APBG="#0b2d2a",
                  VIG0="#f8fbfb", VIG1="#eef4f3", IRIS0="#0c6e66", IRIS1="#083a36",
                  QRBG="#ffffff", QRFG="#06201c", GLOW=False),
}


class Th:
    def __init__(self, d):
        self.__dict__.update(d)


c = Th(THEMES["dark"])

# head placement inside the centre panel
CX0, CY0, CW, CH = 320, 100, 560, 496
HEAD_CX, HEAD_CY, HEAD_S = 600, 283, 0.92
BODY_CUT = 572
V = View(HEAD_CX, HEAD_CY, HEAD_S)
EK = HEAD_S / 0.82          # eye drawing scale (eyes are drawn for scale 0.82)

# blink timeline (seconds in an 18 s loop)
PERIOD = 18.0
BLINKS = [3.4, 8.7, 12.8, 13.3, 17.3]       # 12.8 + 13.3 is a double blink
T_CLOSE, T_HOLD, T_OPEN = 0.09, 0.03, 0.10
SWEEP_BLINKS = [8.7, 17.3]
CYCLE = 12.0                                # callout / typing / timeline loop


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #

def f1(v) -> str:
    return f"{v:.1f}"


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def pct(t: float, period: float = PERIOD) -> str:
    return f"{t / period * 100:.3f}%"


def text(x, y, s, size=10, fill=None, anchor="start", weight="400", ls="0.5", cls="", style=""):
    fill = fill or c.MUTED
    k = f' class="{cls}"' if cls else ""
    st = f' style="{style}"' if style else ""
    return (f'<text{k}{st} x="{f1(x)}" y="{f1(y)}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}" letter-spacing="{ls}">{esc(s)}</text>')


def brackets(x, y, w, h, col, ln=10, sw=1.2):
    return (f'<path d="M{x} {y + ln}V{y}H{x + ln}M{x + w - ln} {y}H{x + w}V{y + ln}'
            f'M{x + w} {y + h - ln}V{y + h}H{x + w - ln}M{x + ln} {y + h}H{x}V{y + h - ln}" '
            f'fill="none" stroke="{col}" stroke-width="{sw}"/>')


def frame(x, y, w, h):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c.PANEL}" stroke="{c.LINE}"/>'
            + brackets(x - 3, y - 3, w + 6, h + 6, c.BRK, 9, 1.2))


def tag(xr, y, label, col):
    w = len(label) * 5.3 + 12
    return (f'<rect x="{f1(xr - w)}" y="{y}" width="{f1(w)}" height="15" fill="none" stroke="{col}" stroke-opacity=".7"/>'
            + text(xr - w / 2, y + 10.5, label, 8, col, "middle", "700", "0.8"))


def panel(x, y, w, h, title, tg, tg_col=None):
    return (frame(x, y, w, h) + text(x + 14, y + 22, title, 10.5, c.MUTED, weight="700", ls="1.6")
            + tag(x + w - 12, y + 10, tg, tg_col or c.GN_DIM))


def chip(x, y, label, col, size=11, h=22, fill_op=".10"):
    w = len(label) * size * 0.6 + 18
    return (f'<rect x="{f1(x)}" y="{f1(y)}" width="{f1(w)}" height="{h}" rx="3" fill="{col}" fill-opacity="{fill_op}" '
            f'stroke="{col}" stroke-opacity=".55"/>'
            + text(x + 9, y + h / 2 + size * 0.35, label, size, c.TXT, ls="0.3"), w)


# --------------------------------------------------------------------------- #
# head geometry -> path data
# --------------------------------------------------------------------------- #

def face_mesh() -> tuple[str, int]:
    ys = set(np.arange(-146, 156, 11).tolist())
    ys |= set(np.arange(-36, 12, 6).tolist())
    ys |= set(np.arange(36, 60, 6).tolist())
    ys |= set(np.arange(66, 112, 6).tolist())
    parts = []
    for y in sorted(ys):
        w = float(hw(y))
        if w < 4:
            continue
        x = np.linspace(-w, w, 64)
        parts.append(path_d(*V.face(x, np.full_like(x, y)), 0.2))
    us = [0, .06, .12, .19, .27, .36, .46, .57, .68, .8, .91]
    for u in sorted(set([-v for v in us] + us)):
        y = np.linspace(-146, 153, 120)
        parts.append(path_d(*V.face(u * hw(y), y), 0.2))
    return "".join(parts), len(parts)


def curve(fn, ts):
    xs, ys = zip(*(fn(t) for t in ts))
    return V.face(np.array(xs), np.array(ys))


def feature_lines() -> str:
    parts = []
    for s in (-1, 1):
        t = np.linspace(0, 1, 40)
        parts.append(path_d(*curve(lambda t: (s * (14 + 50 * t), -22 - 8 * np.sin(np.pi * (t * .9 + .05)) + 6 * t * t), t)))
        parts.append(path_d(*curve(lambda t: (s * (14 + 50 * t), -15 - 7 * np.sin(np.pi * (t * .9 + .05)) + 5 * t * t), t)))
        th = np.linspace(0, 2 * np.pi, 60)
        for rx, ry in ((27, 15), (33, 19)):
            parts.append(path_d(*curve(lambda a: (s * 38 + rx * np.cos(a), -4 + ry * np.sin(a)), th)))
        ty = np.linspace(-16, 46, 40)
        sxn = 8 + np.clip((ty + 18) / 64, 0, 1) * 10
        parts.append(path_d(*V.face(s * sxn * 1.05, ty)))
        tx = np.linspace(0, 1, 20)
        parts.append(path_d(*curve(lambda t: (s * (2 + 18 * t), 52 - 3 * np.sin(np.pi * t) - 4 * t * t), tx)))
        ty = np.linspace(44, 86, 30)
        parts.append(path_d(*V.face(s * (22 + 12 * ((ty - 44) / 42) ** 1.4), ty)))
        ty = np.linspace(40, 148, 60)
        parts.append(path_d(*V.face(s * (hw(ty) - 9), ty)))
    tx = np.linspace(-28, 28, 60)
    parts.append(path_d(*V.face(tx, 72 + 4 * (np.abs(tx) / 28) ** 1.5 - 2.5 * np.exp(-(tx / 5) ** 2))))
    parts.append(path_d(*V.face(tx, 84 - 2 * (tx / 28) ** 2)))
    txl = np.linspace(-26, 26, 60)
    parts.append(path_d(*V.face(txl, 84 + 15 * np.clip(1 - (txl / 26) ** 2, 0, 1) ** 0.7)))
    tx = np.linspace(-16, 16, 30)
    parts.append(path_d(*V.face(tx, 112 + 3 * (tx / 16) ** 2)))
    return "".join(parts)


def ear_lines() -> str:
    parts = []
    for s in (-1, 1):
        cx_, cy_ = s * (float(hw(12)) + 7), 12.0
        th = np.linspace(0, 2 * np.pi, 48)

        def pt(rx, ry, ox, a):
            return (cx_ + ox * s + rx * np.cos(a), cy_ + ry * np.sin(a))

        for rx, ry, ox in ((15, 33, 0), (8, 22, -3)):
            xs, ys = zip(*(pt(rx, ry, ox, a) for a in th))
            parts.append(path_d(*V.p(np.array(xs), np.array(ys), 16.0)))
        for a in np.linspace(0, 2 * np.pi, 11)[:-1]:
            (x1, y1), (x2, y2) = pt(8, 22, -3, a), pt(15, 33, 0, a)
            parts.append(path_d(*V.p(np.array([x1, x2]), np.array([y1, y2]), 16.0)))
        for y in np.linspace(-14, 44, 7):
            xe = cx_ - s * 11 * (1 - ((y - cy_) / 33) ** 2) ** 0.5 if abs(y - cy_) < 33 else cx_
            parts.append(path_d(*V.p(np.array([s * float(hw(y)), xe]), np.array([y, y]), 10.0)))
    return "".join(parts)


def body_lines() -> str:
    parts = []
    for y in np.arange(124, 306, 8):
        w = float(bw(y))
        x = np.linspace(-w, w, 44)
        parts.append(path_d(*V.body(x, np.full_like(x, y)), 0.25))
    for u in np.arange(-1.0, 1.01, 0.1):
        y = np.linspace(120, 304, 60)
        parts.append(path_d(*V.body(u * bw(y), y), 0.25))
    for s in (-1, 1):
        t = np.linspace(0, 1, 24)
        parts.append(path_d(*V.body(s * (50 - 42 * t), 126 + 90 * t)))
        parts.append(path_d(*V.body(s * (8 + 112 * t), 224 + 16 * t - 10 * np.sin(np.pi * t))))
        parts.append(path_d(*V.body(s * (58 + 92 * t), 190 + 46 * t)))
    return "".join(parts)


def head_outline() -> str:
    y = np.linspace(-149.5, 155.5, 150)
    w = hw(y)
    xl, yl = V.p(-w, y)
    xr, yr = V.p(w, y)
    return path_d(np.r_[xl, xr[::-1]], np.r_[yl, yr[::-1]], 0.2) + "Z"


LANDMARKS = {
    0: (0, -134), 1: (-72, -96), 2: (72, -96), 3: (-84, -30), 4: (84, -30), 5: (-62, -4),
    6: (62, -4), 7: (0, -26), 8: (0, 44), 9: (-66, 30), 10: (66, 30), 11: (-28, 84),
    12: (28, 84), 13: (0, 146), 14: (-68, 112), 15: (68, 112), 16: (0, 100),
}
LM_EDGES = [(0, 1), (0, 2), (1, 3), (2, 4), (1, 7), (2, 7), (3, 5), (4, 6), (5, 7), (6, 7), (7, 8),
            (5, 8), (6, 8), (5, 9), (6, 10), (8, 9), (8, 10), (8, 11), (8, 12), (9, 11), (10, 12),
            (11, 13), (12, 13), (9, 14), (10, 15), (11, 14), (12, 15), (14, 13), (15, 13),
            (3, 9), (4, 10), (11, 16), (12, 16), (16, 13)]

# skill callouts: (landmark, side, INTEL label, ML label or None)
SLOTS = [
    (1, "L", "CRITICAL THINKING", "APPLIED MATH", 0),
    (2, "R", "THREAT INTEL", "MACHINE LEARNING", 0),
    (5, "L", "OSINT", "KAGGLE", 0),
    (6, "R", "PEN TESTING", "PYTHON", 0),
    (11, "L", "BRIEFING", None, -22),
    (12, "R", "ETHICAL HACKING", None, -22),
    (14, "L", "LEADERSHIP", None, 22),
    (15, "R", "INTEL ANALYSIS", None, 22),
]


# --------------------------------------------------------------------------- #
# eyes (drawn at scale 0.82, placed with a scale transform)
# --------------------------------------------------------------------------- #

AP_A, AP_H = 19.5, 7.0
APERTURE = (f"M{-AP_A} 0C{-AP_A * .5} {-AP_H * 1.25} {AP_A * .5} {-AP_H * 1.25} {AP_A} 0"
            f"C{AP_A * .5} {AP_H * .9} {-AP_A * .5} {AP_H * .9} {-AP_A} 0Z")
UPPER_LID = (f"M{-AP_A - 8} -34H{AP_A + 8}V0H{AP_A}C{AP_A * .5} {-AP_H * 1.25} {-AP_A * .5} {-AP_H * 1.25} {-AP_A} 0H{-AP_A - 8}Z")
LOWER_LID = (f"M{-AP_A - 8} 0H{-AP_A}C{-AP_A * .5} {AP_H * .9} {AP_A * .5} {AP_H * .9} {AP_A} 0H{AP_A + 8}V34H{-AP_A - 8}Z")
CLOSE_LINE = f"M{-AP_A} 0Q0 5.6 {AP_A} 0"
CREASE = f"M{-AP_A - 3} -4C{-AP_A * .4} {-AP_H * 2.3} {AP_A * .5} {-AP_H * 2.1} {AP_A + 4} -1"


def eye(cx: float, cy: float) -> str:
    inv = 1 / EK
    return (
        f'<g transform="translate({f1(cx)} {f1(cy)}) scale({EK:.4f})">'
        f'<ellipse class="eplate" rx="24" ry="11.5" fill="{c.FACE}"/>'
        f'<path d="{CREASE}" fill="none" stroke="{c.CY}" stroke-width=".9" opacity=".55"/>'
        f'<g clip-path="url(#ap)">'
        f'<rect x="-30" y="-16" width="60" height="32" fill="{c.APBG}"/>'
        f'<circle class="eglow" r="13" fill="url(#eg)"/>'
        f'<g class="iris"><circle r="5.8" fill="url(#ig)" stroke="{c.CY}" stroke-width="1.1"/>'
        f'<path d="M0 -5.8V-2.6M0 2.6V5.8M-5.8 0H-2.6M2.6 0H5.8" stroke="{c.CY}" stroke-width=".6" opacity=".7"/>'
        f'<circle r="2.4" fill="#010605"/><circle cx="1.9" cy="-1.9" r=".9" fill="{c.GN}"/></g>'
        f'<rect class="esweep" x="-24" y="-1" width="48" height="1.4" fill="{c.CY_HI}"/>'
        f'<g class="lidL"><path d="{LOWER_LID}" fill="{c.FACE}"/></g>'
        f'<g class="lidU"><path d="{UPPER_LID}" fill="{c.FACE}"/></g>'
        f'<g class="emesh" transform="scale({inv:.4f}) translate({f1(-cx)} {f1(-cy)})" fill="none" stroke="{c.CY}">'
        f'<g stroke-width=".62" opacity=".85"><use href="#mFace" xlink:href="#mFace"/></g>'
        f'<g stroke-width="1.05"><use href="#mFeat" xlink:href="#mFeat"/></g></g>'
        f'</g>'
        f'<path class="eout" d="{APERTURE}" fill="none" stroke="{c.CY_HI}" stroke-width="1.3" stroke-linejoin="round"/>'
        f'<path class="eclose" d="{CLOSE_LINE}" fill="none" stroke="{c.CY_HI}" stroke-width="1.3" stroke-linecap="round"/>'
        f'<g class="ret"><circle r="22" fill="none" stroke="{c.GN}" stroke-width=".8" stroke-dasharray="2 6" opacity=".8"/>'
        f'<path d="M0 -26V-21M0 21V26M-26 0H-21M21 0H26" stroke="{c.GN}" stroke-width=".9"/></g>'
        f'</g>'
    )


# --------------------------------------------------------------------------- #
# CSS
# --------------------------------------------------------------------------- #

def blink_kf(name: str, open_v: str, closed_v: str, prop: str) -> str:
    parts = [f"0%{{{prop}:{open_v}}}"]
    for t in BLINKS:
        parts += [f"{pct(t)}{{{prop}:{open_v}}}", f"{pct(t + T_CLOSE)}{{{prop}:{closed_v}}}",
                  f"{pct(t + T_CLOSE + T_HOLD)}{{{prop}:{closed_v}}}",
                  f"{pct(t + T_CLOSE + T_HOLD + T_OPEN)}{{{prop}:{open_v}}}"]
    parts.append(f"100%{{{prop}:{open_v}}}")
    return f"@keyframes {name}{{{''.join(parts)}}}"


def glow_kf() -> str:
    parts = ["0%{opacity:0}"]
    for t in BLINKS:
        te = t + T_CLOSE + T_HOLD + T_OPEN
        parts += [f"{pct(te)}{{opacity:0}}", f"{pct(te + .12)}{{opacity:.9}}", f"{pct(te + .40)}{{opacity:0}}"]
    parts.append("100%{opacity:0}")
    return f"@keyframes eglow{{{''.join(parts)}}}"


def sweep_kf() -> str:
    parts = ["0%{opacity:0;transform:translateY(-8px)}"]
    for t in SWEEP_BLINKS:
        te = t + T_CLOSE + T_HOLD + T_OPEN
        parts += [f"{pct(te)}{{opacity:0;transform:translateY(-8px)}}",
                  f"{pct(te + .03)}{{opacity:1;transform:translateY(-8px)}}",
                  f"{pct(te + .38)}{{opacity:1;transform:translateY(8px)}}",
                  f"{pct(te + .42)}{{opacity:0;transform:translateY(8px)}}"]
    parts.append("100%{opacity:0;transform:translateY(-8px)}")
    return f"@keyframes esweep{{{''.join(parts)}}}"


def iris_kf() -> str:
    pts = [(0, 0), (1.2, 0), (1.5, 2.4), (3.0, 2.4), (3.3, 0), (6.0, 0), (6.4, -2.2), (7.6, -2.2),
           (8.0, 0), (11.0, 0), (11.25, 1.6), (11.7, 1.6), (12.0, 0), (14.5, 0), (14.9, -1.8),
           (15.9, -1.8), (16.3, 0), (18.0, 0)]
    return "@keyframes iris{" + "".join(f"{pct(t)}{{transform:translateX({dx}px)}}" for t, dx in pts) + "}"


def type_kf(name: str, start: float, nchars: int, cps: float) -> str:
    """Reveal text by shrinking a cover box in `nchars` steps (cps = characters per second)."""
    end = start + nchars / cps
    p = lambda t: pct(t, CYCLE)  # noqa: E731
    return (f"@keyframes {name}{{0%{{transform:scaleX(1)}}{p(start)}{{transform:scaleX(1);animation-timing-function:steps({nchars},end)}}"
            f"{p(end)}{{transform:scaleX(0)}}{p(CYCLE - .1)}{{transform:scaleX(0)}}100%{{transform:scaleX(1)}}}}")


def build_css() -> str:
    cps = D["typing"]["wpm"] * 5 / 60          # characters per second at the stated WPM
    n = len(D["awards"])
    css = [
        f"text{{font-family:{MONO}}}",
        ".lm{transform-box:fill-box;transform-origin:center;animation:lm 2.8s ease-in-out infinite}",
        "@keyframes lm{0%,100%{opacity:.55;transform:scale(1)}50%{opacity:1;transform:scale(1.4)}}",
        ".hl{animation:hl 3.4s ease-in-out infinite}",
        "@keyframes hl{0%,100%{opacity:.15}50%{opacity:.5}}",
        f".lidU{{animation:lidU {PERIOD}s linear infinite}}", blink_kf("lidU", "translateY(0px)", "translateY(9.6px)", "transform"),
        f".lidL{{animation:lidL {PERIOD}s linear infinite}}", blink_kf("lidL", "translateY(0px)", "translateY(-2.2px)", "transform"),
        f".eplate{{animation:eplate {PERIOD}s linear infinite}}", blink_kf("eplate", "1", "0", "opacity"),
        f".emesh{{opacity:0;animation:emesh {PERIOD}s linear infinite}}", blink_kf("emesh", "0", "1", "opacity"),
        f".eout{{animation:eout {PERIOD}s linear infinite}}", blink_kf("eout", "1", "0", "opacity"),
        f".eclose{{opacity:0;animation:eclose {PERIOD}s linear infinite}}", blink_kf("eclose", "0", "1", "opacity"),
        f".eglow{{opacity:0;animation:eglow {PERIOD}s linear infinite}}", glow_kf(),
        f".esweep{{opacity:0;animation:esweep {PERIOD}s linear infinite}}", sweep_kf(),
        f".iris{{animation:iris {PERIOD}s ease-in-out infinite}}", iris_kf(),
        ".ret{transform-box:fill-box;transform-origin:center;animation:ret 3.6s ease-in-out infinite}",
        "@keyframes ret{0%,100%{transform:scale(1);opacity:.7}50%{transform:scale(.93);opacity:1}}",
        ".spin{transform-box:fill-box;transform-origin:center;animation:spin 46s linear infinite}",
        "@keyframes spin{to{transform:rotate(360deg)}}",
        ".spinr{transform-box:fill-box;transform-origin:center;animation:spin 30s linear infinite reverse}",
        # INTEL / ML callout sets
        f".setA{{animation:setA {CYCLE}s linear infinite}}",
        "@keyframes setA{0%{opacity:1}45%{opacity:1}50%{opacity:0}95%{opacity:0}100%{opacity:1}}",
        f".setB{{animation:setB {CYCLE}s linear infinite}}",
        "@keyframes setB{0%{opacity:0}45%{opacity:0}50%{opacity:1}95%{opacity:1}100%{opacity:0}}",
        # achievement toasts
        ".toast{opacity:0}",
        f"@keyframes toast{{0%{{opacity:0;transform:translateX(26px)}}2.5%{{opacity:1;transform:translateX(0)}}"
        f"21%{{opacity:1;transform:translateX(0)}}25%{{opacity:0;transform:translateX(0)}}100%{{opacity:0}}}}",
        # attribute / telemetry bars
        ".bar{transform-box:fill-box;transform-origin:left center;animation:bar 5s ease-in-out infinite alternate}",
        "@keyframes bar{from{transform:scaleX(.95)}to{transform:scaleX(1)}}",
        ".ring{animation:ring 6s ease-in-out infinite alternate}",
        "@keyframes ring{from{stroke-dashoffset:0}to{stroke-dashoffset:-3}}",
        ".cell{animation:cell 5s steps(1) infinite}",
        "@keyframes cell{0%,60%,100%{opacity:0}30%{opacity:.14}}",
        ".blip{animation:blip 1.8s steps(1) infinite}",
        "@keyframes blip{0%,100%{opacity:1}50%{opacity:.25}}",
        # typing dial needle and keystroke equaliser
        ".needle{animation:needle 12s ease-in-out infinite}",
        "@keyframes needle{0%{transform:rotate(0deg)}7%{transform:rotate(110deg)}10%{transform:rotate(103deg)}"
        "14%{transform:rotate(107deg)}20%{transform:rotate(104deg)}40%{transform:rotate(106deg)}60%{transform:rotate(103deg)}"
        "80%{transform:rotate(107deg)}100%{transform:rotate(105deg)}}",
        ".eq{transform-box:fill-box;transform-origin:center bottom;animation:eq 0.9s ease-in-out infinite alternate}",
        "@keyframes eq{from{transform:scaleY(.25)}to{transform:scaleY(1)}}",
        # timeline dots light up in order
        f".tdot{{animation:tdot {CYCLE}s linear infinite}}",
        "@keyframes tdot{0%{opacity:0}6%{opacity:1}92%{opacity:1}100%{opacity:0}}",
        # typed terminal line
        ".cover{transform-box:fill-box;transform-origin:right center;transform:scaleX(0)}",
        f".covA{{animation:covA {CYCLE}s linear infinite}}", type_kf("covA", 0.4, 8, cps),
        f".covB{{animation:covB {CYCLE}s linear infinite}}", type_kf("covB", 2.3, 21, cps),
        # morse
        ".mo{opacity:.85;animation:mo 6s linear infinite}",
        "@keyframes mo{0%{opacity:.2}3%{opacity:1}10%{opacity:1}13%{opacity:.2}100%{opacity:.2}}",
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}.beam,.band,.toast,.setB{display:none}}",
    ]
    return "".join(css)


# --------------------------------------------------------------------------- #
# centre panel
# --------------------------------------------------------------------------- #

def center_panel() -> str:
    o = [frame(CX0, CY0, CW, CH)]
    minor = "".join(f"M{x} {CY0}V{CY0 + CH}" for x in range(CX0 + 20, CX0 + CW, 20))
    minor += "".join(f"M{CX0} {y}H{CX0 + CW}" for y in range(CY0 + 20, CY0 + CH, 20))
    major = "".join(f"M{x} {CY0}V{CY0 + CH}" for x in range(CX0 + 100, CX0 + CW, 100))
    major += "".join(f"M{CX0} {y}H{CX0 + CW}" for y in range(CY0 + 100, CY0 + CH, 100))
    o.append(f'<path d="{minor}" stroke="{c.GRID}" stroke-width=".6" fill="none"/>')
    o.append(f'<path d="{major}" stroke="{c.GRID_MAJOR}" stroke-width=".8" fill="none"/>')
    for i, x in enumerate(range(CX0 + 100, CX0 + CW, 100)):
        o.append(text(x + 2, CY0 + 9, f"X{(i + 1) * 100}", 6, c.DIM, ls="0.3"))
    for k, (gx, gy) in enumerate([(1, 4), (26, 6), (2, 17), (26, 15), (13, 22)]):
        o.append(f'<rect class="cell" style="animation-delay:{k * 0.9:.1f}s" x="{CX0 + gx * 20}" y="{CY0 + gy * 20}" '
                 f'width="20" height="20" fill="{c.CY}" opacity="0"/>')
    for yy in (float(V.face(0, -4)[1]), float(V.face(0, 52)[1]), float(V.face(0, 154)[1])):
        o.append(f'<path d="M{CX0 + 8} {f1(yy)}H{CX0 + CW - 8}" stroke="{c.CY_DIM}" stroke-width=".6" stroke-dasharray="2 5" opacity=".5"/>')
    o.append(f'<path d="M{HEAD_CX} {CY0 + 12}V{CY0 + CH - 12}" stroke="{c.CY_DIM}" stroke-width=".6" stroke-dasharray="2 5" opacity=".45"/>')
    o.append(text(CX0 + 12, CY0 + CH - 10, "SUBJECT: GENERIC_MODEL · SIMULATED SCAN", 8, c.DIM, ls="1"))
    o.append(text(CX0 + CW - 12, CY0 + CH - 10, "SCANNING 3D 01", 8, c.DIM, "end", ls="1.4"))
    return "".join(o)


def landmarks_group() -> str:
    pts = {k: tuple(float(v) for v in V.face(x, y)) for k, (x, y) in LANDMARKS.items()}
    o = []
    for i, (a, b) in enumerate(LM_EDGES):
        (x1, y1), (x2, y2) = pts[a], pts[b]
        o.append(f'<line class="hl" style="animation-delay:{(i * 0.37) % 3.4:.2f}s" x1="{f1(x1)}" y1="{f1(y1)}" '
                 f'x2="{f1(x2)}" y2="{f1(y2)}" stroke="{c.CY_HI}" stroke-width=".8"/>')
    for k, (x, y) in pts.items():
        d = (k * 0.43) % 2.8
        o.append(f'<circle cx="{f1(x)}" cy="{f1(y)}" r="5.4" fill="none" stroke="{c.GN}" stroke-width=".7" opacity=".45"/>')
        o.append(f'<circle class="lm" style="animation-delay:{d:.2f}s" cx="{f1(x)}" cy="{f1(y)}" r="2.7" fill="{c.GN}"/>')
    return "".join(o), pts


def callouts(pts) -> str:
    left_end, right_start = 478, 722
    a, b = [], []
    for node, side, la, lb, dy in SLOTS:
        x, y = pts[node]
        yl = y + dy
        for lab, col, bucket in ((la, c.CY, a), (lb, c.VIOLET, b)):
            if not lab:
                continue
            sg = -1 if side == "L" else 1
            xe = x + sg * 14                      # short run out of the node
            xd = xe + sg * abs(dy)                # 45 degree step to the label height
            xt = (left_end + 6) if side == "L" else (right_start - 6)
            path = f"M{f1(x)} {f1(y)}H{f1(xe)}L{f1(xd)} {f1(yl)}H{xt}" if dy else f"M{f1(x)} {f1(y)}H{xt}"
            bucket.append(f'<path d="{path}" fill="none" stroke="{col}" stroke-width=".9" opacity=".75"/>')
            bucket.append(f'<circle cx="{xt}" cy="{f1(yl)}" r="2" fill="{col}"/>')
            if side == "L":
                bucket.append(text(left_end, yl - 5, lab, 12, c.TXT, "end", "700", "0.8"))
            else:
                bucket.append(text(right_start, yl - 5, lab, 12, c.TXT, "start", "700", "0.8"))
    # mode chip (top left of the centre panel)
    cx_, cy_ = CX0 + 12, CY0 + 12
    a.append(f'<rect x="{cx_}" y="{cy_}" width="116" height="22" fill="none" stroke="{c.CY}" stroke-opacity=".7"/>'
             f'<circle cx="{cx_ + 12}" cy="{cy_ + 11}" r="3" fill="{c.CY}"/>' + text(cx_ + 22, cy_ + 15, "MODE: INTEL", 10.5, c.CY, weight="700", ls="1.2"))
    b.append(f'<rect x="{cx_}" y="{cy_}" width="116" height="22" fill="none" stroke="{c.VIOLET}" stroke-opacity=".7"/>'
             f'<circle cx="{cx_ + 12}" cy="{cy_ + 11}" r="3" fill="{c.VIOLET}"/>' + text(cx_ + 22, cy_ + 15, "MODE: ML", 10.5, c.VIOLET, weight="700", ls="1.2"))
    return f'<g class="setA">{"".join(a)}</g><g class="setB">{"".join(b)}</g>'


def toasts() -> str:
    n = len(D["awards"])
    per = 16.0 / n * 1.0
    o = []
    x, y, w, h = CX0 + CW - 12 - 212, CY0 + 12, 212, 38
    for i, a in enumerate(D["awards"]):
        o.append(f'<g class="toast" style="animation:toast {per * n:.1f}s linear infinite;animation-delay:{i * per:.1f}s">'
                 f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c.PANEL}" stroke="{c.GN}" stroke-opacity=".8"/>'
                 f'<rect x="{x}" y="{y}" width="3" height="{h}" fill="{c.GN}"/>'
                 + text(x + 12, y + 14, "ACHIEVEMENT UNLOCKED", 8.5, c.GN_DIM, weight="700", ls="1.2")
                 + text(x + 12, y + 29, a["toast"], 11.5, c.TXT, weight="700", ls="0.4") + "</g>")
    return "".join(o)


def head_group(body_d: str, ear_d: str) -> str:
    ex, ey = (float(v) for v in V.face(38, -4))
    exl, eyl = (float(v) for v in V.face(-38, -4))
    top = float(V.face(0, -150)[1]) - 6
    bottom = BODY_CUT + 6
    flt = ' filter="url(#glow)"' if c.GLOW else ""
    o = []
    o.append(f'<g clip-path="url(#cutB)" fill="none" stroke="{c.CY_DIM}" stroke-width=".6" opacity=".75"><path d="{body_d}"/></g>')
    o.append(f'<path d="{head_outline()}" fill="{c.FACE}" stroke="none"/>')
    o.append(f'<path d="{head_outline()}" fill="url(#hf)" stroke="none"/>')
    o.append(f'<g fill="none" stroke="{c.CY}" stroke-width=".62" opacity=".8"><use href="#mFace" xlink:href="#mFace"/></g>')
    o.append(f'<g fill="none" stroke="{c.CY}" stroke-width="1.05" opacity=".95"><use href="#mFeat" xlink:href="#mFeat"/></g>')
    o.append(f'<path d="{head_outline()}" fill="none" stroke="{c.CY_HI}" stroke-width="1.5"{flt}/>')
    o.append(f'<g class="band" clip-path="url(#bandClip)" fill="none" stroke="{c.CY_HI}" stroke-width="1" opacity=".85">'
             f'<use href="#mFace" xlink:href="#mFace"/><use href="#mFeat" xlink:href="#mFeat"/></g>')
    o.append(f'<g fill="none" stroke="{c.CY}" stroke-width=".8" opacity=".9"><path d="{ear_d}"/></g>')
    o.append(eye(exl, eyl))
    o.append(eye(ex, ey))
    lm, pts = landmarks_group()
    o.append(lm)
    o.append(callouts(pts))
    o.append('<g class="beam">'
             f'<rect x="{HEAD_CX - 124}" y="-14" width="248" height="14" fill="url(#beamG)"/>'
             f'<rect x="{HEAD_CX - 132}" y="-1" width="264" height="1.4" fill="url(#beamH)"/>'
             f'<animateTransform attributeName="transform" type="translate" values="0 {f1(top)};0 {f1(bottom)};0 {f1(bottom)}" '
             f'keyTimes="0;.72;1" dur="8s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;.04;.68;.72;1" dur="8s" repeatCount="indefinite"/></g>')
    ft, fb = float(V.face(0, -150)[1]), float(V.face(0, 156)[1])
    o.append(brackets(HEAD_CX - 134, ft - 14, 268, fb - ft + 28, c.GN, 12, 1.4))
    o.append(f'<circle class="spin" cx="{HEAD_CX}" cy="{HEAD_CY + 4}" r="196" fill="none" stroke="{c.CY_DIM}" stroke-width=".8" stroke-dasharray="1 9" opacity=".5"/>')
    o.append(f'<circle class="spinr" cx="{HEAD_CX}" cy="{HEAD_CY + 4}" r="188" fill="none" stroke="{c.GN_DIM}" stroke-width=".8" stroke-dasharray="26 40 4 40" opacity=".4"/>')
    return "".join(o)


def defs(mesh_d: str, feat_d: str) -> str:
    top = float(V.face(0, -150)[1]) - 6
    bottom = BODY_CUT + 6
    glow = ('<filter id="glow" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1.6" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>') if c.GLOW else ""
    return (
        "<defs>"
        f'<path id="mFace" d="{mesh_d}"/><path id="mFeat" d="{feat_d}"/>'
        f'<clipPath id="ap"><path d="{APERTURE}"/></clipPath>'
        f'<clipPath id="cutB"><rect x="{CX0 + 1}" y="{CY0 + 1}" width="{CW - 2}" height="{BODY_CUT - CY0 - 1}"/></clipPath>'
        f'<clipPath id="inC"><rect x="{CX0 + 1}" y="{CY0 + 1}" width="{CW - 2}" height="{CH - 2}"/></clipPath>'
        f'<clipPath id="bandClip"><rect x="{CX0}" y="{f1(top)}" width="{CW}" height="30">'
        f'<animate attributeName="y" values="{f1(top)};{f1(bottom)};{f1(bottom)}" keyTimes="0;.72;1" dur="8s" repeatCount="indefinite"/>'
        f'</rect></clipPath>'
        f'<radialGradient id="hf" cx=".5" cy=".42" r=".6"><stop offset="0" stop-color="{c.CY}" stop-opacity=".12"/>'
        f'<stop offset="1" stop-color="{c.CY}" stop-opacity=".02"/></radialGradient>'
        f'<radialGradient id="ig" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{c.IRIS0}"/><stop offset="1" stop-color="{c.IRIS1}"/></radialGradient>'
        f'<radialGradient id="eg"><stop offset="0" stop-color="{c.CY}" stop-opacity=".8"/><stop offset="1" stop-color="{c.CY}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="beamG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c.CY}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{c.CY}" stop-opacity=".22"/></linearGradient>'
        f'<linearGradient id="beamH" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{c.CY_HI}" stop-opacity="0"/>'
        f'<stop offset=".18" stop-color="{c.CY_HI}" stop-opacity=".95"/><stop offset=".82" stop-color="{c.CY_HI}" stop-opacity=".95"/>'
        f'<stop offset="1" stop-color="{c.CY_HI}" stop-opacity="0"/></linearGradient>'
        f'<linearGradient id="vig" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c.VIG0}"/><stop offset="1" stop-color="{c.VIG1}"/></linearGradient>'
        f"{glow}</defs>"
    )


# --------------------------------------------------------------------------- #
# left panel: attributes, typing, languages
# --------------------------------------------------------------------------- #

def left_panel() -> str:
    x0, y0, w, h = 30, 100, 270, 496
    o = [panel(x0, y0, w, h, "ATTRIBUTES", "SELF-RATED", c.GN_DIM)]
    L = w - 28
    for i, a in enumerate(D["attributes"]):
        yy = y0 + 52 + i * 30
        o.append(text(x0 + 14, yy, a["label"], 12, c.TXT))
        o.append(text(x0 + w - 14, yy, f'{a["value"]:g}', 12, c.GN, "end", "700"))
        o.append(f'<path d="M{x0 + 14} {yy + 10}H{x0 + 14 + L}" stroke="{c.TRACK}" stroke-width="6"/>')
        o.append(f'<g class="bar" style="animation-delay:{i * .5:.1f}s"><path d="M{x0 + 14} {yy + 10}H{x0 + 14 + L * a["value"] / 100:.1f}" '
                 f'stroke="{c.GN_DIM}" stroke-width="6" stroke-dasharray="7 2.5"/></g>')
    # typing
    ty = y0 + 238
    o.append(f'<path d="M{x0 + 14} {ty - 8}H{x0 + w - 14}" stroke="{c.LINE}"/>')
    o.append(text(x0 + 14, ty + 6, "TYPING SPEED", 10.5, c.MUTED, weight="700", ls="1.6"))
    o.append(tag(x0 + w - 12, ty - 6, "STATED", c.GN_DIM))
    wpm, acc = D["typing"]["wpm"], D["typing"]["accuracy"]
    cx, cy, r = x0 + 92, y0 + 326, 48
    f = wpm / 120
    ang = math.pi - f * math.pi
    ex_, ey_ = cx + r * math.cos(ang), cy - r * math.sin(ang)
    o.append(f'<path d="M{cx - r} {cy}A{r} {r} 0 0 1 {cx + r} {cy}" fill="none" stroke="{c.TRACK}" stroke-width="8"/>')
    o.append(f'<path d="M{cx - r} {cy}A{r} {r} 0 0 1 {f1(ex_)} {f1(ey_)}" fill="none" stroke="{c.GN}" stroke-width="8" stroke-dasharray="5 2"/>')
    for v in range(0, 121, 20):
        a_ = math.pi - v / 120 * math.pi
        o.append(f'<path d="M{f1(cx + (r + 7) * math.cos(a_))} {f1(cy - (r + 7) * math.sin(a_))}L{f1(cx + (r + 11) * math.cos(a_))} {f1(cy - (r + 11) * math.sin(a_))}" stroke="{c.DIM}"/>')
        o.append(text(cx + (r + 20) * math.cos(a_), cy - (r + 20) * math.sin(a_) + 3, str(v), 7.5, c.DIM, "middle", ls="0"))
    deg = f * 180
    o.append(f'<g class="needle" style="transform-origin:{cx}px {cy}px;transform:rotate({deg:.0f}deg)">'
             f'<path d="M{cx} {cy}L{cx - r + 6} {cy}" stroke="{c.TXT}" stroke-width="2" stroke-linecap="round"/></g>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="5" fill="{c.PANEL}" stroke="{c.TXT}" stroke-width="1.5"/>')
    o.append(text(cx, cy + 30, str(wpm), 30, c.GN, "middle", "700", "1"))
    o.append(text(cx, cy + 44, "WPM", 10, c.MUTED, "middle", "700", "2"))
    # accuracy ring
    rcx, rcy, rr = x0 + 208, y0 + 300, 25
    circ = 2 * math.pi * rr
    o.append(f'<circle cx="{rcx}" cy="{rcy}" r="{rr}" fill="none" stroke="{c.TRACK}" stroke-width="6"/>')
    o.append(f'<circle class="ring" cx="{rcx}" cy="{rcy}" r="{rr}" fill="none" stroke="{c.GN}" stroke-width="6" '
             f'stroke-dasharray="{circ * acc / 100:.1f} {circ:.1f}" transform="rotate(-90 {rcx} {rcy})"/>')
    o.append(text(rcx, rcy + 5, f"{acc}%", 14, c.TXT, "middle", "700", "0"))
    o.append(text(rcx, rcy + 42, "ACCURACY", 8.5, c.MUTED, "middle", "700", "1.2"))
    # keystroke equaliser
    ey0 = y0 + 380
    for i in range(30):
        bx = x0 + 14 + i * ((w - 28) / 30)
        dur = 0.55 + (i * 37 % 11) / 14
        o.append(f'<rect class="eq" style="animation-duration:{dur:.2f}s;animation-delay:{(i * 53 % 9) / 10:.1f}s" x="{bx:.1f}" y="{ey0}" '
                 f'width="5.2" height="14" fill="{c.GN_DIM}" opacity=".8"/>')
    # languages and interests
    ly = y0 + 414
    for head_, items, col in (("LANGUAGES", D["languages"], c.CY), ("INTERESTS", D["interests"], c.GN)):
        o.append(text(x0 + 14, ly, head_, 9, c.MUTED, weight="700", ls="1.6"))
        x = x0 + 14
        for it in items:
            svg_, wd = chip(x, ly + 7, it, col, 11, 22)
            o.append(svg_)
            x += wd + 6
        ly += 42
    return "".join(o)


# --------------------------------------------------------------------------- #
# right panel: awards, certifications, education
# --------------------------------------------------------------------------- #

def medal(cx, cy, col):
    return (f'<circle cx="{cx}" cy="{cy}" r="13" fill="none" stroke="{col}" stroke-width="1.4"/>'
            f'<circle cx="{cx}" cy="{cy}" r="9" fill="{col}" fill-opacity=".14" stroke="{col}" stroke-opacity=".5"/>'
            f'<path d="M{cx} {cy - 6}L{cx + 1.8} {cy - 1.8}L{cx + 6} {cy - 1.8}L{cx + 2.6} {cy + 1}L{cx + 3.8} {cy + 5.4}L{cx} {cy + 2.8}'
            f'L{cx - 3.8} {cy + 5.4}L{cx - 2.6} {cy + 1}L{cx - 6} {cy - 1.8}L{cx - 1.8} {cy - 1.8}Z" fill="{col}"/>')


def right_panel() -> str:
    x0, y0, w, h = 900, 100, 270, 496
    o = [panel(x0, y0, w, h, "ACHIEVEMENTS", "STATED")]
    for i, a in enumerate(D["awards"]):
        yy = y0 + 56 + i * 52
        o.append(medal(x0 + 26, yy + 2, c.GN if i else c.AMBER))
        o.append(text(x0 + 48, yy - 1, a["title"], 13, c.TXT, weight="700", ls="0.6"))
        o.append(text(x0 + 48, yy + 15, a["sub"], 10, c.MUTED, ls="0.2"))
    sy = y0 + 270
    o.append(f'<path d="M{x0 + 14} {sy - 14}H{x0 + w - 14}" stroke="{c.LINE}"/>')
    o.append(text(x0 + 14, sy, "CERTIFICATIONS", 10.5, c.MUTED, weight="700", ls="1.6"))
    for i, ct in enumerate(D["certs"]):
        svg_, _ = chip(x0 + 14, sy + 10 + i * 29, ct, c.CY, 11.5, 23)
        o.append(svg_)
    ey = sy + 124
    o.append(f'<path d="M{x0 + 14} {ey - 14}H{x0 + w - 14}" stroke="{c.LINE}"/>')
    o.append(text(x0 + 14, ey, "EDUCATION", 10.5, c.MUTED, weight="700", ls="1.6"))
    for i, ed in enumerate(D["education"]):
        yy = ey + 22 + i * 44
        o.append(f'<rect x="{x0 + 14}" y="{yy - 11}" width="3" height="32" fill="{c.GN}"/>')
        o.append(text(x0 + 26, yy, ed["title"], 12.5, c.TXT, weight="700", ls="0.3"))
        o.append(text(x0 + 26, yy + 16, ed["sub"], 10, c.MUTED, ls="0.2"))
    return "".join(o)


# --------------------------------------------------------------------------- #
# timeline, bottom row, footer
# --------------------------------------------------------------------------- #

def timeline() -> str:
    x0, y0, w, h = 30, 612, 1140, 92
    o = [frame(x0, y0, w, h)]
    o.append(text(x0 + 14, y0 + 18, "TIMELINE", 10.5, c.MUTED, weight="700", ls="1.6"))
    o.append(tag(x0 + w - 12, y0 + 7, "STATED", c.GN_DIM))
    items = D["timeline"]
    n = len(items)
    ly = y0 + 52
    xa, xb = x0 + 70, x0 + w - 70
    o.append(f'<path d="M{x0 + 20} {ly}H{x0 + w - 20}" stroke="{c.LINE}" stroke-width="1.5"/>')
    for i, it in enumerate(items):
        x = xa + (xb - xa) * i / (n - 1)
        above = i % 2 == 1
        o.append(f'<path d="M{f1(x)} {ly}V{ly + (-14 if above else 14)}" stroke="{c.BRK}"/>')
        o.append(f'<circle cx="{f1(x)}" cy="{ly}" r="5" fill="{c.PANEL}" stroke="{c.BRK}" stroke-width="1.4"/>')
        o.append(f'<circle class="tdot" style="animation-delay:{i * 1.1:.1f}s" cx="{f1(x)}" cy="{ly}" r="3.4" fill="{c.GN}"/>')
        dy = -25 if above else 31
        o.append(text(x, ly + dy, it["when"], 9, c.GN_DIM, "middle", "700", "1"))
        o.append(text(x, ly + dy + 12, it["what"], 10.5, c.TXT, "middle", "700", "0.4"))
    return "".join(o)


def qr_card(x, y, size) -> str:
    if segno is None:
        return ""
    q = segno.make(D["linkedin"], error="m", micro=False)
    m = [list(row) for row in q.matrix]
    n = len(m)
    ms = (size - 12) / n
    d = []
    for r, row in enumerate(m):
        cidx = 0
        while cidx < n:
            if row[cidx]:
                s = cidx
                while cidx < n and row[cidx]:
                    cidx += 1
                d.append(f"M{s} {r}h{cidx - s}v1h-{cidx - s}z")
            else:
                cidx += 1
    return (f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="3" fill="{c.QRBG}"/>'
            f'<g transform="translate({x + 6} {y + 6}) scale({ms:.4f})"><path d="{"".join(d)}" fill="{c.QRFG}" shape-rendering="crispEdges"/></g>')


def morse(xr, y) -> str:
    code = {"A": ".-", "D": "-..", "E": ".", "F": "..-.", "M": "--"}
    items = []
    for li, ch in enumerate(D["morse"]):
        for sym in code[ch]:
            items.append(sym)
        items.append("g")
    w = lambda s: {".": 4, "-": 12, "g": 8}[s]  # noqa: E731
    total = sum(w(s) + 4 for s in items)
    x = xr - total
    o = []
    k = 0
    for s in items:
        if s == "g":
            x += 8
            continue
        if s == ".":
            o.append(f'<circle class="mo" style="animation-delay:{k * .22:.2f}s" cx="{x + 2}" cy="{y}" r="2" fill="{c.GN}"/>')
        else:
            o.append(f'<rect class="mo" style="animation-delay:{k * .22:.2f}s" x="{x}" y="{y - 2}" width="12" height="4" rx="2" fill="{c.GN}"/>')
        x += w(s) + 4
        k += 1
    return "".join(o)


def bottom_row() -> str:
    y0, h = 716, 120
    o = []
    # dossier
    dx, dw = 30, 530
    dd = D["dossier"]
    o.append(panel(dx, y0, dw, h, "DOSSIER", "STATED"))
    cells = [(dx + 14, y0 + 44, "ALIAS", dd["alias"]), (dx + 290, y0 + 44, "BASE", dd["base"]),
             (dx + 14, y0 + 76, "STATUS", dd["status"]), (dx + 290, y0 + 76, "SOURCE", dd["source"]),
             (dx + 14, y0 + 108, "AFFILIATIONS", dd["affiliations"])]
    for x, y, lab, val in cells:
        o.append(text(x, y - 11, lab, 8, c.DIM, ls="1.4", weight="700"))
        o.append(text(x, y + 1, val, 12, c.TXT, ls="0.2"))
    # roles + location
    rx, rw = 580, 360
    o.append(panel(rx, y0, rw, h, "ROLES · LOCATION", "STATED"))
    for i, r in enumerate(D["roles"]):
        yy = y0 + 46 + i * 19
        o.append(f'<circle class="blip" style="animation-delay:{i * .4:.1f}s" cx="{rx + 20}" cy="{yy - 3.5}" r="3" fill="{c.GN}"/>')
        o.append(text(rx + 32, yy, r, 11, c.TXT, ls="0.3"))
    mx, my = rx + rw - 62, y0 + 62
    for rad, op in ((8, .9), (16, .6), (24, .35)):
        o.append(f'<circle cx="{mx}" cy="{my}" r="{rad}" fill="none" stroke="{c.CY}" stroke-width="1" opacity="{op}"/>')
    o.append(f'<circle class="ret" cx="{mx}" cy="{my}" r="30" fill="none" stroke="{c.GN}" stroke-width=".8" stroke-dasharray="2 5"/>')
    o.append(f'<path d="M{mx - 32} {my}H{mx + 32}M{mx} {my - 32}V{my + 32}" stroke="{c.CY_DIM}" stroke-width=".6" opacity=".6"/>')
    o.append(f'<circle class="lm" cx="{mx}" cy="{my}" r="3.4" fill="{c.GN}"/>')
    o.append(text(mx, y0 + 106, "LOC: " + D["location"]["label"], 8.5, c.MUTED, "middle", "700", "1"))
    o.append(text(mx, y0 + 117, D["location"]["coords"], 8.5, c.MUTED, "middle", "400", "0.6"))
    # id card
    ix, iw = 960, 210
    o.append(panel(ix, y0, iw, h, "OPERATOR ID", "LINKEDIN", c.GN_DIM))
    o.append(qr_card(ix + 12, y0 + 30, 82))
    o.append(text(ix + 104, y0 + 52, "SCAN TO", 10, c.TXT, weight="700", ls="1"))
    o.append(text(ix + 104, y0 + 66, "CONNECT", 10, c.TXT, weight="700", ls="1"))
    o.append(text(ix + 104, y0 + 88, "famedMaxximus", 8.5, c.MUTED, ls="0"))
    o.append(text(ix + 104, y0 + 100, "famed_maxximus", 8.5, c.MUTED, ls="0"))
    return "".join(o)


def footer() -> str:
    y0 = 842
    o = [f'<rect x="30" y="{y0}" width="1140" height="22" fill="{c.PANEL}" stroke="{c.LINE}"/>']
    cps = D["typing"]["wpm"] * 5 / 60
    o.append(text(44, y0 + 15, "$ whoami", 11.5, c.GN, ls="0.4"))
    o.append(text(124, y0 + 15, "> thabiso_thelingoane", 11.5, c.TXT, ls="0.4"))
    # cover boxes reveal the text at the stated typing speed
    o.append(f'<rect class="cover covA" x="43" y="{y0 + 4}" width="{len("$ whoami") * 6.9 + 10:.1f}" height="15" fill="{c.PANEL}"/>')
    o.append(f'<rect class="cover covB" x="123" y="{y0 + 4}" width="{len("> thabiso_thelingoane") * 6.9 + 12:.1f}" height="15" fill="{c.PANEL}"/>')
    o.append(text(600, y0 + 14.5, D["tagline"].upper(), 9.5, c.MUTED, "middle", "400", "2.2"))
    o.append(morse(1156, y0 + 11))
    return "".join(o)


def top_ruler() -> str:
    o = [f'<path d="M30 14H1170" stroke="{c.LINE}"/>']
    labels = ["04:00", "01:00", "11:00", "04:00", "10:00", "04:00", "01:00", "11:00", "04:00", "10:00", "01:00"]
    for i, x in enumerate(range(30, 1171, 10)):
        major = (x - 30) % 100 == 0
        o.append(f'<path d="M{x} 14V{19 if major else 17}" stroke="{c.BRK if major else c.LINE}"/>')
        if major and i // 10 < len(labels):
            o.append(text(x + 2, 11, labels[i // 10], 6, c.DIM, ls="0.3"))
    return "".join(o)


def header() -> str:
    o = [top_ruler()]
    o.append(text(30, 58, D["name"].upper(), 34, c.TXT, weight="700", ls="2.5"))
    o.append(text(32, 82, D["role"].upper(), 13, c.GN, ls="2"))
    x, y, w, h = 900, 32, 270, 46
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{c.GN}" stroke-dasharray="4 3" stroke-opacity=".8"/>')
    o.append(text(x + w / 2, y + 20, "OPEN-SOURCE PROFILE", 13, c.GN, "middle", "700", "2.2"))
    o.append(text(x + w / 2, y + 36, "PUBLIC · SELF-REPORTED · v1", 9, c.MUTED, "middle", "400", "1.6"))
    return "".join(o)


# --------------------------------------------------------------------------- #

def build(theme: str) -> str:
    global c
    c = Th(THEMES[theme])
    mesh_d, n_lines = face_mesh()
    feat_d = feature_lines()
    ear_d = ear_lines()
    body_d = body_lines()
    flag = base64.b64encode(FLAG.encode()).decode()

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}" role="img" aria-label="Animated operator profile for {esc(D["name"])}: a wireframe scan of a generic head with '
         f'blinking eyes and skill callouts, attributes, typing speed, awards, certifications, education, timeline and contact QR. '
         f'The head scan is simulated; the profile details are self-reported." font-family="{MONO}">']
    o.append(f"<!-- psst, CTF player: there is a flag in this file. hint: it is base64. {flag} -->")
    o.append(f"<style>{build_css()}</style>")
    o.append(defs(mesh_d, feat_d))
    o.append(f'<rect width="{W}" height="{H}" rx="16" fill="url(#vig)"/>')
    o.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="{c.LINE}"/>')
    o.append(header())
    o.append(center_panel())
    o.append('<g clip-path="url(#inC)">')
    o.append(head_group(body_d, ear_d))
    o.append(toasts())
    o.append("</g>")
    o.append(left_panel())
    o.append(right_panel())
    o.append(timeline())
    o.append(bottom_row())
    o.append(footer())
    o.append("</svg>")
    return "".join(o)


def main() -> None:
    for theme in ("dark", "light"):
        svg = build(theme)
        out = ASSETS / f"facial-scan-hud-{theme}.svg"
        out.write_text(svg, encoding="utf-8")
        print(f"wrote {out} ({len(svg) / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
