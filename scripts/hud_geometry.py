"""hud_geometry.py - a small procedural 3D head used by build_scan_hud.py.

Coordinates (head units): x to the viewer's right, y DOWN, z toward the viewer.
y = -150 is the crown, y = +154 the chin, eyes sit near y = -4.
The surface is a height field z = Z(x, y) over the front of the head, so every
mesh line follows real facial depth when it is projected to the screen.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.interpolate import PchipInterpolator

# half-width of the head silhouette by height
_HW_PTS = [(-150, 0), (-149, 14), (-147, 28), (-143, 42), (-130, 64), (-106, 86), (-74, 98),
           (-40, 102), (-10, 103), (20, 101), (45, 96), (70, 88), (92, 78), (112, 64),
           (130, 48), (144, 34), (152, 21), (156, 0)]
_hw = PchipInterpolator([p[0] for p in _HW_PTS], [p[1] for p in _HW_PTS])

# half-width of neck and shoulders by height (below the jaw)
_BW_PTS = [(120, 56), (150, 54), (185, 57), (205, 70), (222, 108), (240, 152), (262, 192),
           (285, 208), (304, 212)]
_bw = PchipInterpolator([p[0] for p in _BW_PTS], [p[1] for p in _BW_PTS])

PHI = math.radians(15)          # camera looks slightly down on the subject
CPHI, SPHI = math.cos(PHI), math.sin(PHI)


def hw(y):
    y = np.asarray(y, dtype=float)
    return np.where((y >= -150) & (y <= 156), _hw(np.clip(y, -150, 156)), 0.0)


def bw(y):
    y = np.asarray(y, dtype=float)
    return _bw(np.clip(y, 120, 304))


def _g(x, y, cx, cy, sx, sy, h):
    return h * np.exp(-(((x - cx) / sx) ** 2) - (((y - cy) / sy) ** 2))


def _sm(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def Z(x, y):
    """Surface depth of the head at (x, y)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    w = np.maximum(hw(y), 1e-6)
    inside = np.clip(1 - (x / w) ** 2, 0.0, 1.0)
    dm = 92 * np.clip(1 - (y / 168.0) ** 4, 0.12, 1.0)
    z = dm * inside ** 0.45

    f = 0.0
    f = f + _g(x, y, 0, -24, 64, 9, 12)                                  # brow ridge
    for s in (-1, 1):
        f = f + _g(x, y, s * 38, -4, 27, 13, -15)                       # eye sockets
        f = f + _g(x, y, s * 60, 28, 22, 20, 14)                        # cheekbones
        f = f + _g(x, y, s * 54, 64, 18, 16, -6)                        # cheek hollows
        f = f + _g(x, y, s * 17, 46, 8, 8, 9)                           # nostril wings
        f = f + _g(x, y, s * 8, 52, 4, 3, -7)                           # nostrils
        f = f + _g(x, y, s * 70, 82, 13, 22, 4)                         # jaw muscle
    # nose: bridge widens toward the base, tip bulb
    sxn = 8 + np.clip((y + 18) / 64.0, 0, 1) * 10
    prof = 44 * _sm((y + 18) / 50.0) * _sm((55 - y) / 12.0)
    f = f + prof * np.exp(-((x / sxn) ** 2))
    f = f + _g(x, y, 0, 41, 12, 10, 16)
    # lips, groove, chin
    f = f + _g(x, y, 0, 74, 22, 6, 6)
    f = f + _g(x, y, 0, 79, 26, 5, 6)
    f = f + _g(x, y, 0, 84, 32, 2, -5)
    f = f + _g(x, y, 0, 92, 22, 6, 8)
    f = f + _g(x, y, 0, 106, 20, 4, -5)
    f = f + _g(x, y, 0, 130, 20, 14, 12)
    return z + f * inside ** 0.5


def Zb(x, y):
    """Depth of neck and shoulders."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    w = np.maximum(bw(y), 1e-6)
    inside = np.clip(1 - (x / w) ** 2, 0.0, 1.0)
    depth = np.interp(y, [120, 185, 222, 262, 304], [46, 50, 62, 64, 60])
    return depth * inside ** 0.5


class View:
    """Orthographic-ish projection of head units to SVG pixels."""

    def __init__(self, cx: float, cy: float, scale: float):
        self.cx, self.cy, self.s = cx, cy, scale

    def p(self, x, y, z=0.0):
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        z = np.asarray(z, dtype=float)
        return self.cx + self.s * x, self.cy + self.s * (y * CPHI + z * SPHI)

    def face(self, x, y):
        return self.p(x, y, Z(x, y))

    def body(self, x, y):
        return self.p(x, y, Zb(x, y))


# --------------------------------------------------------------------------- #
# polyline helpers
# --------------------------------------------------------------------------- #

def rdp(pts: np.ndarray, eps: float) -> np.ndarray:
    """Ramer-Douglas-Peucker simplification (iterative)."""
    n = len(pts)
    if n < 3:
        return pts
    keep = np.zeros(n, dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        p0, p1 = pts[a], pts[b]
        seg = p1 - p0
        L = math.hypot(*seg)
        seg_pts = pts[a + 1:b]
        if L == 0:
            d = np.hypot(*(seg_pts - p0).T)
        else:
            d = np.abs(seg[0] * (seg_pts[:, 1] - p0[1]) - seg[1] * (seg_pts[:, 0] - p0[0])) / L
        i = int(np.argmax(d))
        if d[i] > eps:
            m = a + 1 + i
            keep[m] = True
            stack.append((a, m))
            stack.append((m, b))
    return pts[keep]


def path_d(xs, ys, eps: float = 0.22) -> str:
    pts = np.column_stack([xs, ys])
    pts = rdp(pts, eps)
    if len(pts) < 2:
        return ""
    out = [f"M{pts[0][0]:.1f} {pts[0][1]:.1f}L"]
    out.append(" ".join(f"{x:.1f} {y:.1f}" for x, y in pts[1:]))
    return "".join(out)
