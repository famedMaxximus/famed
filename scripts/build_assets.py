#!/usr/bin/env python3
"""build_assets.py - draws every visual used by README.md. Standard library only.

    python scripts/build_assets.py

Inputs  (edit these, then re-run):
    assets/intel.json   intelligence radar  (axes, 0-100, self-rated)
    assets/ml.json      machine-learning radar
    assets/stack.json   stack panel columns
    ROWS below          the terminal lines inside the banner

Outputs (each as -dark.svg and -light.svg, swapped by <picture> in the README):
    assets/banner-*.svg   assets/radar-intel-*.svg
    assets/radar-ml-*.svg assets/stack-*.svg
"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"

MONO = ("'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,"
        "'Liberation Mono','DejaVu Sans Mono',monospace")

THEMES = {
    "dark": dict(bg="#060A12", panel="#0A1120", panel2="#0E1830", line="#16314D",
                 faint="#0F2238", text="#D6E4F0", muted="#7C94AB",
                 intel="#00E0B8", ml="#A58BFF", core="#5AA9FF", alert="#FF4D6D",
                 glow=True),
    "light": dict(bg="#F4F8FB", panel="#FFFFFF", panel2="#EEF4F9", line="#C5D5E4",
                  faint="#E2ECF4", text="#0F1B2A", muted="#566C84",
                  intel="#00836E", ml="#6342E0", core="#1F6FD1", alert="#D93A55",
                  glow=False),
}

# Banner terminal lines, two columns: (key, value, colour-role or None)
ROWS_LEFT = [
    ("subject", "Thabiso Thelingoane", None),
    ("role", "Cyber Security Intelligence Analyst", "intel"),
    ("also", "Machine Learning (Stanford · DeepLearning.AI)", "ml"),
    ("founder", "Famed Labs", None),
    ("president", "NUL CyberSquad", None),
    ("origin", "Lesotho", None),
    ("education", "BSc CS (UoPeople, GPA 3.6) · BSc Math & CS (NUL)", None),
    ("languages", "Sesotho · English · Chinese", None),
]
ROWS_RIGHT = [
    ("interests", "Chess · CTFs · Kaggle", None),
    ("typing", "70 WPM · 95% accuracy", None),
    ("core.lang", "Python · Bash · PowerShell · C", None),
    ("core.security", "Nmap · Burp · Nuclei · Metasploit", None),
    ("core.forensics", "Volatility · Wireshark · Autopsy", None),
    ("core.infra", "Linux · Windows · Active Directory · SIEM", None),
    ("arena", "TryHackMe · HackerOne · Kaggle · CTFs", None),
    ("rank", "#1 TryHackMe Lesotho · ICC 2025 Finalist", None),
]


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #

def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def tw(s: str, size: float) -> float:
    """Advance width of a monospace string (0.6 em per glyph)."""
    return len(s) * size * 0.6


def mix(a: str, b: str, t: float) -> str:
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(pa, pb))


def head(w: int, h: int, label: str, extra: str = "") -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}" '
            f'font-family="{MONO}">{extra}')


REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


# --------------------------------------------------------------------------- #
# banner (terminal card; the face lives in the scan HUD below it)
# --------------------------------------------------------------------------- #

def banner(theme: str) -> str:
    c = THEMES[theme]
    W, H = 1180, 410
    fs, lh = 14, 28
    y0 = 102
    cols = ((44, 184, ROWS_LEFT), (624, 764, ROWS_RIGHT))

    css = (
        ".ln{animation:ln .01s steps(1) backwards}"
        "@keyframes ln{from{opacity:0}to{opacity:0}}"
        ".cur{animation:blink 1.1s steps(1) infinite}"
        "@keyframes blink{50%{opacity:0}}"
        ".pn{animation:pn 2.8s ease-in-out infinite}"
        "@keyframes pn{50%{opacity:.25}}"
        + REDUCED
    )
    o = [head(W, H, "Thabiso Thelingoane - live cyber and ML profile",
              f"<style>{css}</style>")]
    o.append(f'<rect width="{W}" height="{H}" rx="18" fill="{c["bg"]}"/>')
    o.append(f'<rect x="13" y="13" width="{W - 26}" height="{H - 26}" rx="12" fill="{c["panel"]}" stroke="{c["line"]}"/>')
    o.append(f'<path d="M13 56H{W - 13}" stroke="{c["line"]}"/>')
    for i, col in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
        o.append(f'<circle cx="{38 + i * 21}" cy="35" r="5.5" fill="{col}" opacity=".85"/>')
    o.append(f'<text x="108" y="40" font-size="14" fill="{c["muted"]}">famed@lesotho:~$ <tspan fill="{c["text"]}">./profile.sh --live</tspan></text>')
    o.append(f'<circle class="pn" cx="{W - 92}" cy="35" r="4" fill="{c["intel"]}"/>')
    o.append(f'<text x="{W - 80}" y="40" font-size="13" fill="{c["muted"]}">live</text>')
    o.append(f'<path d="M602 78V{y0 + 7 * lh + 14}" stroke="{c["line"]}" stroke-dasharray="2 5"/>')

    n = 0
    for kx, vx, rows in cols:
        for i, (k_, v, role) in enumerate(rows):
            y = y0 + i * lh
            fill = c[role] if role else c["text"]
            weight = ' font-weight="700"' if role else ""
            delay = 0.5 + n * 0.22
            n += 1
            o.append(f'<g class="ln" style="animation-delay:{delay:.2f}s">'
                     f'<text x="{kx}" y="{y}" font-size="{fs}" fill="{c["muted"]}">{esc(k_)}</text>'
                     f'<text x="{vx}" y="{y}" font-size="{fs}" fill="{fill}"{weight}>{esc(v)}</text></g>')
    py = y0 + 8 * lh + 4
    o.append(f'<text x="44" y="{py}" font-size="{fs}" fill="{c["intel"]}">$</text>')
    o.append(f'<rect class="cur" x="60" y="{py - 12}" width="8" height="15" fill="{c["intel"]}"/>')

    # footer: the two cycles side by side
    fy = H - 58
    o.append(f'<path d="M13 {fy}H{W - 13}" stroke="{c["line"]}"/>')
    o.append(f'<text x="40" y="{fy + 28}" font-size="12.5" fill="{c["muted"]}">intelligence cycle  '
             f'<tspan fill="{c["intel"]}">collect → process → analyze → disseminate</tspan></text>')
    o.append(f'<text x="{W - 40}" y="{fy + 28}" font-size="12.5" text-anchor="end" fill="{c["muted"]}">ml lifecycle  '
             f'<tspan fill="{c["ml"]}">data → features → model → deploy</tspan></text>')
    o.append("</svg>")
    return "".join(o)


# --------------------------------------------------------------------------- #
# radar
# --------------------------------------------------------------------------- #

def wrap(label: str, width: int = 16) -> list[str]:
    lines, cur = [], ""
    for w in label.split():
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


def radar(spec: dict, theme: str, accent: str, tag: str) -> str:
    c = THEMES[theme]
    acc = c[accent]
    axes = spec["axes"]
    n = len(axes)
    W, H = 590, 540
    cx, cy, r = W / 2, 275, 135
    LBL, LH = 14, 17

    def pt(i, rad):
        a = -math.pi / 2 + i * 2 * math.pi / n
        return rad * math.cos(a), rad * math.sin(a)

    o = [head(W, H, f"{spec['title']} radar chart")]
    if c["glow"]:
        o.append('<defs><filter id="glow" x="-30%" y="-30%" width="160%" height="160%">'
                 '<feGaussianBlur stdDeviation="3" result="b"/>'
                 '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>')
    o.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="{c["panel"]}" stroke="{c["line"]}"/>')
    # corner brackets
    L = 18
    for (x, y, dx, dy) in ((10, 10, 1, 1), (W - 10, 10, -1, 1), (10, H - 10, 1, -1), (W - 10, H - 10, -1, -1)):
        o.append(f'<path d="M{x} {y + dy * L}V{y}H{x + dx * L}" fill="none" stroke="{acc}" stroke-width="2"/>')
    o.append(f'<text x="30" y="40" font-size="15" font-weight="700" fill="{acc}">{esc(tag)}</text>')
    o.append(f'<text x="{W - 30}" y="40" font-size="12.5" text-anchor="end" fill="{c["muted"]}">self-rated · 0-100</text>')
    o.append(f'<path d="M30 54H{W - 30}" stroke="{c["line"]}"/>')

    o.append(f'<g transform="translate({cx},{cy})">')
    # rings
    for k in range(5, 0, -1):
        rr = r * k / 5
        dash = "" if k == 5 else ' stroke-dasharray="2 5"'
        o.append(f'<circle r="{rr:.1f}" fill="none" stroke="{c["line"]}" stroke-width="1"{dash}/>')
    # spokes
    for i in range(n):
        x, y = pt(i, r)
        o.append(f'<line x1="0" y1="0" x2="{x:.1f}" y2="{y:.1f}" stroke="{c["faint"] if theme == "dark" else c["line"]}" stroke-width="1"/>')
    # radar sweep (a trail of thin wedges, rotating)
    o.append('<g>')
    o.append('<animateTransform attributeName="transform" type="rotate" from="0 0 0" to="360 0 0" dur="10s" repeatCount="indefinite"/>')
    steps, width = 8, 4.0
    for s in range(steps):
        a1 = -math.pi / 2 - math.radians(s * width)
        a2 = -math.pi / 2 - math.radians((s + 1) * width)
        x1, y1 = r * math.cos(a1), r * math.sin(a1)
        x2, y2 = r * math.cos(a2), r * math.sin(a2)
        op = 0.20 * (1 - s / steps) ** 2
        o.append(f'<path d="M0 0L{x1:.1f} {y1:.1f}A{r} {r} 0 0 0 {x2:.1f} {y2:.1f}Z" fill="{acc}" fill-opacity="{op:.3f}"/>')
    x, y = pt(0, r)
    o.append(f'<line x1="0" y1="0" x2="{x:.1f}" y2="{y:.1f}" stroke="{acc}" stroke-opacity=".55"/>')
    o.append('</g>')

    # data shape (grows in once)
    shape = []
    for i, a in enumerate(axes):
        v = max(0, min(100, float(a["value"])))
        shape.append(pt(i, r * v / 100))
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in shape)
    o.append('<g><animateTransform attributeName="transform" type="scale" values="0.05;1" dur="1.1s" '
             'calcMode="spline" keyTimes="0;1" keySplines="0.22 1 0.36 1" fill="freeze"/>')
    flt = ' filter="url(#glow)"' if c["glow"] else ""
    o.append(f'<polygon points="{poly}" fill="{acc}" fill-opacity="{0.20 if c["glow"] else 0.16}" stroke="{acc}" stroke-width="2" stroke-linejoin="round"{flt}/>')
    for i, (x, y) in enumerate(shape):
        col = c["intel"] if axes[i].get("bridge") and accent != "intel" else acc
        d = 5.5 if axes[i].get("bridge") else 4
        o.append(f'<path d="M{x:.1f} {y - d:.1f}L{x + d:.1f} {y:.1f}L{x:.1f} {y + d:.1f}L{x - d:.1f} {y:.1f}Z" fill="{c["panel"]}" stroke="{col}" stroke-width="1.8"/>')
    o.append('</g>')
    o.append(f'<circle r="2.5" fill="{acc}"/>')

    # labels
    for i, a in enumerate(axes):
        cs = math.cos(-math.pi / 2 + i * 2 * math.pi / n)
        sn = math.sin(-math.pi / 2 + i * 2 * math.pi / n)
        lx, ly = (r + 18) * cs, (r + 18) * sn
        anchor = "middle" if abs(cs) < 0.3 else ("start" if cs > 0 else "end")
        lines = wrap(a["label"])
        h = (len(lines) + 1) * LH
        if abs(sn) < 0.3 and abs(cs) >= 0.3:
            top = ly - h / 2
        elif sn < 0:
            top = ly - h - 2
        else:
            top = ly + 2
        bridge = a.get("bridge") and accent != "intel"
        name_col = c["intel"] if bridge else c["text"]
        val_col = c["intel"] if bridge else acc
        for k, line in enumerate(lines):
            o.append(f'<text x="{lx:.1f}" y="{top + (k + 1) * LH - 4:.1f}" text-anchor="{anchor}" font-size="{LBL}" fill="{name_col}">{esc(line)}</text>')
        o.append(f'<text x="{lx:.1f}" y="{top + (len(lines) + 1) * LH - 4:.1f}" text-anchor="{anchor}" font-size="{LBL}" font-weight="700" fill="{val_col}">{a["value"]:g}</text>')
    o.append('</g>')

    if any(a.get("bridge") for a in axes) and accent != "intel":
        fx, fy = 30, H - 22
        o.append(f'<path d="M{fx} {fy - 5}L{fx + 5} {fy}L{fx} {fy + 5}L{fx - 5} {fy}Z" fill="none" stroke="{c["intel"]}" stroke-width="1.8"/>')
        o.append(f'<text x="{fx + 14}" y="{fy + 4}" font-size="13" fill="{c["muted"]}">where intelligence meets ml</text>')
    o.append("</svg>")
    return "".join(o)


# --------------------------------------------------------------------------- #
# stack panel
# --------------------------------------------------------------------------- #

def stack(spec: dict, theme: str) -> str:
    c = THEMES[theme]
    W, pad, gap = 1100, 28, 28
    colw = (W - 2 * pad - 2 * gap) / 3
    FS, CH, CG = 12.5, 24, 8
    body = []
    bottoms = []
    for ci, col in enumerate(spec["columns"]):
        x0 = pad + ci * (colw + gap)
        acc = c[col["color"]]
        y = pad + 14
        body.append(f'<text x="{x0:.0f}" y="{y}" font-size="14" font-weight="700" fill="{acc}">{esc(col["title"])}</text>')
        body.append(f'<path d="M{x0:.0f} {y + 10}H{x0 + colw:.0f}" stroke="{acc}" stroke-opacity=".5"/>')
        y += 34
        for g in col["groups"]:
            body.append(f'<text x="{x0:.0f}" y="{y}" font-size="11.5" fill="{c["muted"]}">{esc(g["name"])}</text>')
            y += 10
            x, rowy = x0, y
            for item in g["items"]:
                w = tw(item, FS) + 20
                if x + w > x0 + colw + 0.5:
                    x = x0
                    rowy += CH + CG
                body.append(f'<rect x="{x:.1f}" y="{rowy}" width="{w:.1f}" height="{CH}" rx="4" fill="{acc}" fill-opacity=".10" stroke="{acc}" stroke-opacity=".45"/>')
                body.append(f'<text x="{x + 10:.1f}" y="{rowy + 16}" font-size="{FS}" fill="{c["text"]}">{esc(item)}</text>')
                x += w + CG
            y = rowy + CH + 22
        bottoms.append(y)
    H = round(max(bottoms) - 4 + pad / 2)
    o = [head(W, H, "Skill and tool stack: intelligence and security, shared core, machine learning")]
    o.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="{c["panel"]}" stroke="{c["line"]}"/>')
    for ci in (1, 2):
        sx = pad + ci * (colw + gap) - gap / 2
        o.append(f'<path d="M{sx:.0f} {pad}V{H - pad}" stroke="{c["line"]}" stroke-dasharray="2 5"/>')
    o.extend(body)
    o.append("</svg>")
    return "".join(o)


# --------------------------------------------------------------------------- #

def main() -> None:
    intel = json.loads((ASSETS / "intel.json").read_text(encoding="utf-8"))
    ml = json.loads((ASSETS / "ml.json").read_text(encoding="utf-8"))
    stk = json.loads((ASSETS / "stack.json").read_text(encoding="utf-8"))
    for theme in ("dark", "light"):
        out = {
            f"banner-{theme}.svg": banner(theme),
            f"radar-intel-{theme}.svg": radar(intel, theme, "intel", "signal.a / intelligence"),
            f"radar-ml-{theme}.svg": radar(ml, theme, "ml", "signal.b / machine learning"),
            f"stack-{theme}.svg": stack(stk, theme),
        }
        for name, svg in out.items():
            (ASSETS / name).write_text(svg, encoding="utf-8")
            print("wrote", ASSETS / name, f"({len(svg) // 1024} KB)")


if __name__ == "__main__":
    main()
