"""Figures for the 'Distributing idle AGVs at runtime' slides of the parking deck.

Numbers come from the idle-AGV simulation (idle_sim.py; run_final.py -> final_results.json),
copied here so the deck builds without the simulator.
"""
import os, sys
from html import escape
sys.path.insert(0, os.path.dirname(__file__))
import dd
from dd import INK, MUTED, SOFT, ACC, PAPER, PAPER2, RULE, SANS, HEAD, MONO, tw

DOT = "#B5B5B3"
RACK = "#E2E2E0"

# ---- simulated layout (same constants as idle_sim.py) ----
COLS, ROWS = 48, 25
AISLE_COLS = [1, 6, 11, 16, 21, 26, 31, 36, 41, 46]
MID = 12
ST_COLS = [4, 8, 13, 17, 22, 26, 31, 35, 40, 44]
BAY_COLS = [6, 11, 15, 20, 24, 29, 33, 38, 42]
SIDE_ROWS = [3, 5, 7, 9, 15, 17, 19, 21]
X11 = [3, 8, 13, 18, 23, 28, 33, 38]
X13 = [8, 13, 18, 23, 28, 33, 38, 43]
W_ST = [0.6, 1.5, 0.6, 1.5, 3.0, 3.0, 0.6, 1.5, 0.6, 0.6,
        0.6, 3.0, 1.5, 0.6, 0.6, 1.5, 0.6, 0.6, 3.0, 1.5]
STATIONS = [(0, c) for c in ST_COLS] + [(24, c) for c in ST_COLS]
SPOTS = ([(0, c) for c in BAY_COLS] + [(24, c) for c in BAY_COLS]
         + [(r, 0) for r in SIDE_ROWS] + [(r, 47) for r in SIDE_ROWS]
         + [(11, c) for c in X11] + [(13, c) for c in X13])
CLS_FILL = {3.0: ACC, 1.5: INK, 0.6: DOT}
BAR_FILL = {3.0: MUTED, 1.5: SOFT, 0.6: DOT}   # strips: grey only, red is kept for the extra AGVs

# ---- results at 40 % busy (10 runs x 4 h): label, mean response s, extra moves per order, approach ----
RESULTS = [
    ("B + one refill, rank margin 8", 11.52, 0.85, "B"),
    ("A: k-means re-solved at every change", 12.15, 2.06, "A"),
    ("A + one refill move per order", 12.48, 0.66, "A"),
    ("B + one refill, spare AGVs only", 12.59, 0.24, "B"),
    ("B: only the new idle AGV moves", 14.42, 0.0, "B"),
    ("k-means spread evenly, re-solved", 14.40, 23.30, "A"),
    ("A: only the new idle AGV moves", 15.67, 0.0, "A"),
    ("Nearest free spot (no plan)", 21.46, 0.0, "-"),
]


def _svg(slug, w, h, title, body):
    return (f'<svg class="fig" xmlns="http://www.w3.org/2000/svg" role="img" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" aria-labelledby="{slug}-t"><title id="{slug}-t">{escape(title)}</title>'
            + "".join(body) + "</svg>")


def _t(x, y, s, size=24, color=INK, weight=400, anchor="start", family=SANS):
    return (f'<text x="{x:.0f}" y="{y:.0f}" fill="{color}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>')


# ------------------------------------------------------------------ the example floor
def case_floor():
    c = 20
    fw, fh = COLS * c, ROWS * c
    leg_y = fh + 50
    out = [f'<rect x="1" y="1" width="{fw-2}" height="{fh-2}" fill="{PAPER}" stroke="{RULE}" stroke-width="2"/>']
    # racks between vertical aisles, above and below the cross aisle
    for a, b in zip(AISLE_COLS, AISLE_COLS[1:]):
        for r0, r1 in ((2, MID - 1), (MID + 1, ROWS - 3)):
            out.append(f'<rect x="{(a+1)*c}" y="{r0*c}" width="{(b-a-1)*c}" height="{(r1-r0+1)*c}" fill="{RACK}"/>')
    for (r, col) in SPOTS:
        out.append(f'<rect x="{col*c+3}" y="{r*c+3}" width="{c-6}" height="{c-6}" fill="{PAPER}" stroke="{SOFT}" '
                   f'stroke-width="2" stroke-dasharray="4,3"/>')
    for (r, col), w in zip(STATIONS, W_ST):
        out.append(f'<rect x="{col*c+1}" y="{r*c+1}" width="{c-2}" height="{c-2}" fill="{CLS_FILL[w]}"/>')
    # legend
    items = [("sq", ACC, "Hot station, 72/h"), ("sq", INK, "Medium, 36/h"), ("sq", DOT, "Cold, 14/h"),
             ("spot", None, "Park spot"), ("rack", None, "Rack")]
    x = 0
    for kind, col, lab in items:
        if kind == "sq":
            out.append(f'<rect x="{x}" y="{leg_y-18}" width="20" height="20" fill="{col}"/>')
        elif kind == "spot":
            out.append(f'<rect x="{x+1}" y="{leg_y-17}" width="18" height="18" fill="{PAPER}" stroke="{SOFT}" stroke-width="2" stroke-dasharray="4,3"/>')
        else:
            out.append(f'<rect x="{x}" y="{leg_y-18}" width="20" height="20" fill="{RACK}"/>')
        out.append(_t(x + 30, leg_y, lab, 22, MUTED))
        x += 30 + tw(lab, 22) + 34
    assert x - 34 <= fw + 4, f"legend too wide: {x}"
    out.append(_t(0, leg_y + 40, "Floor 96 m × 50 m on a 2 m grid · white lanes are aisles", 22, SOFT))
    return _svg("rt-floor", fw, leg_y + 52, "The example floor: 20 pick stations on two walls and 50 park spots", out)


# ------------------------------------------------------------------ k-means steps
def kmeans_steps():
    d = dd.Diagram("rt-km", 1620, 330, "k-means for idle AGVs",
                   "Seed centres, assign stations, move centres to the weighted mean, repeat, then snap to spots and match AGVs.")
    y, h, w = 30, 150, 284
    xs = [0, 334, 668, 1002, 1336]
    nodes = [("Seed centres", ["k-means++", "k = idle AGVs"], "backend"),
             ("Assign", ["each station to", "nearest centre"], "backend"),
             ("Move centres", ["to weighted mean", "of its stations"], "backend"),
             ("Snap to spots", ["one centre", "per park spot"], "backend"),
             ("Match AGVs", ["Hungarian,", "least travel"], "focal")]
    for x, (n, subs, k) in zip(xs, nodes):
        d.node(x, y, w, h, n, subs=subs, kind=k)
    for i in range(4):
        d.arrow([(xs[i] + w, y + h / 2), (xs[i + 1], y + h / 2)])
    cx2, cx3 = xs[1] + w / 2, xs[2] + w / 2
    loop = [(cx3, y + h), (cx3, 250), (cx2, 250), (cx2, y + h)]
    d.arrow(loop)
    d.on(loop, "repeat until no centre moves", seg=1, side="below")
    p = d.check()
    if p:
        raise SystemExit("rt-km: " + "; ".join(p))
    return d.fixed_svg()


# ------------------------------------------------------------------ station strips (who waits where)
def alloc_strip(mode):
    """mode 'A': one AGV per station + 10 without a target; 'B': hot 2, medium 2, cold 1."""
    groups = [("4 hot · 72/h", 3.0, 4, 2), ("6 medium · 36/h", 1.5, 6, 2), ("10 cold · 14/h", 0.6, 10, 1)]
    pitch, sq, ggap = 52, 40, 44
    base = 150                      # y of the station bars
    out = []
    x = 0
    for lab, w, n, nb in groups:
        gx = x
        for i in range(n):
            out.append(f'<rect x="{x}" y="{base}" width="{sq}" height="14" fill="{BAR_FILL[w]}"/>')
            k = 1 if mode == "A" else nb
            for j in range(k):
                col = ACC if (mode == "B" and j == 1) else INK
                out.append(f'<rect x="{x}" y="{base - 8 - (j + 1) * (sq + 8)}" width="{sq}" height="{sq}" rx="4" fill="{col}"/>')
            x += pitch
        out.append(_t(gx + (n * pitch - (pitch - sq)) / 2, base + 52, lab, 22, MUTED, 500, "middle"))
        x += ggap - (pitch - sq)
    width = x
    if mode == "A":
        bx = width + 30
        out.append(f'<rect x="{bx}" y="20" width="330" height="{base - 4}" fill="{PAPER2}"/>')
        for i in range(10):
            r, cc = divmod(i, 5)
            out.append(f'<rect x="{bx + 28 + cc * 56}" y="{36 + r * 52}" width="{sq}" height="{sq}" rx="4" fill="{PAPER}" '
                       f'stroke="{ACC}" stroke-width="3" stroke-dasharray="6,4"/>')
        lab = "Red: the 10 extra AGVs, no target"
        out.append(_t(bx + 165, base + 52, lab, 22, MUTED, 500, "middle"))
        width = max(bx + 330, bx + 165 + tw(lab, 22) / 2 + 16)   # label is wider than the box
    else:
        out.append(_t(width + 30, 70, "Red: the 10 extra AGVs", 22, ACC, 600))
        out.append(_t(width + 30, 102, "wait where 2 orders in a", 22, MUTED))
        out.append(_t(width + 30, 134, "minute are likely", 22, MUTED))
        width += 30 + tw("wait where 2 orders in a", 22) + 4
    title = ("Approach A with 30 idle AGVs: one per station, ten with no target" if mode == "A"
             else "Approach B with 30 idle AGVs: two at hot and medium stations, one at cold")
    return _svg("rt-strip-" + mode, int(width) + 4, base + 64, title, out)


# ------------------------------------------------------------------ extra moves per order
def moves_bars():
    rows = [("k-means spread evenly, re-solved", 23.30, True), ("A: k-means re-solved at every change", 2.06, True),
            ("B + one refill, rank margin 8", 0.85, False), ("A + one refill move per order", 0.66, False),
            ("B + one refill, spare AGVs only", 0.24, False), ("Only the new idle AGV moves (A or B)", 0.0, False)]
    W, lab_w, bar_w, vmax = 1560, 560, 760, 3.0
    rh = 66
    out = []
    for i, (lab, v, hot) in enumerate(rows):
        y = 10 + i * rh
        out.append(_t(0, y + 38, lab, 26, INK, 500))
        col = ACC if hot else DOT
        if v > vmax:
            out.append(f'<rect x="{lab_w}" y="{y + 12}" width="{bar_w}" height="36" fill="{col}"/>')
            bx = lab_w + bar_w * 0.82
            out.append(f'<path d="M{bx} {y+6} l14 0 l-10 48 l-14 0 z" fill="{PAPER}"/>')
            out.append(_t(lab_w + bar_w + 16, y + 40, f"{v:.1f} · bar cut", 24, INK, 600))
        else:
            bw = bar_w * v / vmax
            if bw > 0:
                out.append(f'<rect x="{lab_w}" y="{y + 12}" width="{bw:.0f}" height="36" fill="{col}"/>')
            out.append(_t(lab_w + bw + 16, y + 40, f"{v:.2f}" if v else "0", 24, INK, 600 if hot else 400))
    yb = 10 + len(rows) * rh
    out.append(f'<line x1="{lab_w}" y1="4" x2="{lab_w}" y2="{yb}" stroke="{INK}" stroke-width="2"/>')
    for t in (1, 2, 3):
        x = lab_w + bar_w * t / vmax
        out.append(f'<line x1="{x:.0f}" y1="{yb}" x2="{x:.0f}" y2="{yb + 10}" stroke="{SOFT}" stroke-width="2"/>')
        out.append(_t(x, yb + 36, str(t), 22, SOFT, 400, "middle"))
    out.append(_t(lab_w, yb + 36, "0", 22, SOFT, 400, "middle"))
    return _svg("rt-moves", W, yb + 48, "Extra moves of idle AGVs per order at 40% busy", out)


# ------------------------------------------------------------------ worth of the k-th AGV
def worth_bars():
    vals = {"Hot · 72/h": (ACC, [0.70, 0.34, 0.12]), "Medium · 36/h": (INK, [0.45, 0.12, 0.02]),
            "Cold · 14/h": (DOT, [0.21, 0.02, 0.00])}
    W, H = 960, 560
    x0, y0, ph = 70, 470, 380          # axis origin, plot height for 1.0 -> scaled to 0.8 max
    scale = ph / 0.8
    bw, bgap, ggap = 64, 10, 90
    out = []
    for t in (0.2, 0.4, 0.6, 0.8):
        y = y0 - t * scale
        out.append(f'<line x1="{x0}" y1="{y:.0f}" x2="{W}" y2="{y:.0f}" stroke="{RULE}" stroke-width="2"/>')
        out.append(_t(x0 - 12, y + 8, f"{t:.1f}", 22, SOFT, 400, "end"))
    out.append(f'<line x1="{x0}" y1="{y0}" x2="{W}" y2="{y0}" stroke="{INK}" stroke-width="2"/>')
    gx = x0 + 40
    for k, name in enumerate(("1st AGV", "2nd AGV", "3rd AGV")):
        for j, (lab, (col, v)) in enumerate(vals.items()):
            x = gx + j * (bw + bgap)
            h = v[k] * scale
            if h > 0:
                out.append(f'<rect x="{x}" y="{y0 - h:.0f}" width="{bw}" height="{h:.0f}" fill="{col}"/>')
            out.append(_t(x + bw / 2, y0 - h - 12, f"{v[k]:.2f}", 22, INK, 500, "middle"))
        out.append(_t(gx + (3 * bw + 2 * bgap) / 2, y0 + 40, name, 24, INK, 600, "middle"))
        gx += 3 * bw + 2 * bgap + ggap
    # legend
    lx = x0
    for lab, (col, _) in vals.items():
        out.append(f'<rect x="{lx}" y="2" width="22" height="22" fill="{col}"/>')
        out.append(_t(lx + 32, 22, lab, 22, MUTED))
        lx += 32 + tw(lab, 22) + 40
    return _svg("rt-worth", W, H, "Chance that the 1st, 2nd and 3rd AGV at a station is needed within 60 s", out)


# ------------------------------------------------------------------ results: response and moves side by side
def results_bars():
    W = 1664
    lab_w, r_w, gap, m_w = 560, 470, 90, 470
    rmax, mmax = 22.0, 2.5
    rh, top = 60, 56
    x_r, x_m = lab_w, lab_w + r_w + gap
    out = [_t(x_r, 26, "Mean response (s)", 24, MUTED, 600), _t(x_m, 26, "Extra moves per order", 24, MUTED, 600)]
    for i, (lab, r, m, ap) in enumerate(RESULTS):
        y = top + i * rh
        best = i == 0
        out.append(_t(0, y + 33, lab, 25, INK, 600 if best else 400))
        col = ACC if best else DOT
        out.append(f'<rect x="{x_r}" y="{y + 8}" width="{r_w * r / rmax:.0f}" height="32" fill="{col}"/>')
        out.append(_t(x_r + r_w * r / rmax + 12, y + 34, f"{r:.1f}", 23, INK, 600 if best else 400))
        if m > mmax:
            out.append(f'<rect x="{x_m}" y="{y + 8}" width="{m_w}" height="32" fill="{col}"/>')
            bx = x_m + m_w * 0.8
            out.append(f'<path d="M{bx:.0f} {y+2} l12 0 l-9 44 l-12 0 z" fill="{PAPER}"/>')
            out.append(_t(x_m + m_w + 12, y + 34, f"{m:.1f}", 23, INK, 400))
        else:
            bw = m_w * m / mmax
            if bw > 0:
                out.append(f'<rect x="{x_m}" y="{y + 8}" width="{bw:.0f}" height="32" fill="{col}"/>')
            out.append(_t(x_m + bw + 12, y + 34, f"{m:.2f}" if m else "0", 23, INK, 600 if best else 400))
    yb = top + len(RESULTS) * rh
    for x in (x_r, x_m):
        out.append(f'<line x1="{x}" y1="{top}" x2="{x}" y2="{yb}" stroke="{INK}" stroke-width="2"/>')
    return _svg("rt-results", W, yb + 8, "Simulated mean response and extra moves per order at 40% busy", out)


if __name__ == "__main__":
    for f in (case_floor, kmeans_steps, lambda: alloc_strip("A"), lambda: alloc_strip("B"), moves_bars, worth_bars, results_bars):
        s = f()
        print(len(s))
