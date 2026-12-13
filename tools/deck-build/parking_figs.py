"""Illustrations for the AGV parking deck. Each function returns an SVG string."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from collections import deque
from floor import Floor, warehouse, STATIONS, LOOP, INK, MUTED, SOFT, ACC, BLUE, PAPER, SANS
import dd

# Distributed park spots used across scenes (side pockets off the aisles)
DIST = [(5, 0), (9, 0), (5, 8), (9, 8), (0, 4), (14, 4)]
ZONE = [(0, 2), (0, 3), (0, 4), (0, 5), (0, 6)]
LEG = ["idle", "parked", "busy", "spot", "station", "route"]


# ---------------------------------------------------------------- policies
def central(cell=60, mini=False):
    f = warehouse("pol-central", cell, None if mini else ["idle", "parked", "spot", "charger", "route"],
                  "Central zone parking", "Idle AGVs drive to one shared parking bay at the left end, beside the chargers.")
    f.charger(0, 2); f.charger(0, 3)
    for c in ZONE[2:]:
        f.spot(*c)
    f.agv(0, 2, INK); f.agv(0, 3, INK); f.agv(0, 4, INK)
    f.agv(7, 7, ACC, "w")
    f.route([(7, 7), (1, 7), (1, 5), (0, 5)])
    if not mini:
        f.outline(0, 2, 0, 6)
        f.note(7, 7, "Drop done at S5, no new order", dy=-0.95, color=ACC)
        f.note(0, 2, "Central zone", dx=-0.4, dy=-0.95, color=MUTED, anchor="start")
        f.route([(0, 4), (1, 4), (1, 1), (11, 1), (11, 0)], color=SOFT, width=3, end_off=0.45)
        f.note(9, 1, "Next order at S3: long empty trip", dy=0.75, color=SOFT, weight=500)
    return f.svg()


def distributed(cell=60, mini=False):
    f = warehouse("pol-dist", cell, None if mini else ["idle", "parked", "spot", "route"],
                  "Distributed parking", "Park spots sit in small pockets near every group of stations; idle AGVs spread out.")
    for c in DIST:
        f.spot(*c)
    f.agv(5, 0, INK); f.agv(0, 4, INK); f.agv(14, 4, INK)
    f.agv(11, 7, ACC, "w")
    f.route([(11, 7), (9, 7), (9, 8)])
    if not mini:
        f.note(11, 7, "Drop done at S6: go to a free pocket nearby", dx=0.9, dy=-0.95, color=ACC, anchor="end")
    return f.svg()


def drop_off(cell=60, mini=False):
    f = warehouse("pol-stay", cell, None if mini else ["idle", "busy", "station"],
                  "Stay at drop-off", "The idle AGV stays in front of station S5; two working AGVs cannot pass or drop.")
    f.agv(7, 7, ACC, "s")
    f.agv(11, 7, BLUE, "w"); f.route([(11, 7), (8, 7)], color=BLUE, dashed=False, start_off=0.32, end_off=0.42)
    f.agv(3, 7, BLUE, "e"); f.route([(3, 7), (6, 7)], color=BLUE, dashed=False, start_off=0.32, end_off=0.42)
    if not mini:
        f.note(7, 7, "Idle, stays at S5", dy=-1.9, color=ACC)
        f.note(11, 7, "Wants to drop at S5: waits", dx=0.4, dy=-0.95, color=BLUE)
        f.note(3, 7, "Passing by: waits", dx=-0.4, dy=-0.95, color=BLUE)
    return f.svg()


def circulatory(cell=60, mini=False):
    f = warehouse("pol-loop", cell, None if mini else ["idle", "station", "route"],
                  "Circulatory loop", "Idle AGVs keep driving round the outer loop until they receive an order.")
    f.route(LOOP, color=ACC, dashed=True, width=(2 if mini else 4), end=False, loop=True)
    _loop_chevrons(f)
    f.agv(4, 1, ACC, "e"); f.agv(13, 5, ACC, "s")
    if not mini:
        f.note(7, 4, "Keeps driving until an order arrives", dy=0.0, color=ACC)
    return f.svg()


def _loop_chevrons(f):
    import math
    n = len(LOOP)
    for i in range(1, n, 4):
        a, b = LOOP[i], LOOP[(i + 1) % n]
        (x1, y1), (x2, y2) = f.mid(*a), f.mid(*b)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2; dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy) or 1; ux, uy = dx / L, dy / L; s = 5 if f.mini else 11
        p = [(mx + ux * s, my + uy * s), (mx - ux * s - uy * s, my - uy * s + ux * s), (mx - ux * s + uy * s, my - uy * s - ux * s)]
        f.L["routes"].append(f'<polygon points="{" ".join(f"{u:.1f},{v:.1f}" for u, v in p)}" fill="{ACC}"/>')


def dynamic(phase, cell=44, mini=False):
    top = phase == "am"
    f = warehouse(f"pol-dyn-{phase}", cell, None, "Dynamic positioning",
                  "Morning demand is at the top stations; in the afternoon it moves to the bottom and idle AGVs follow.")
    for n in (("S1", "S2", "S3") if top else ("S4", "S5", "S6")):
        f.heat(*STATIONS[n], 1.0)
    for c in DIST:
        f.spot(*c)
    if top:
        f.agv(5, 0, INK); f.agv(9, 0, INK); f.agv(14, 4, INK)
    else:
        f.agv(5, 0, ACC, ghost=True); f.agv(9, 0, ACC, ghost=True)
        f.agv(5, 8, ACC, "s"); f.agv(9, 8, ACC, "s"); f.agv(14, 4, INK)
        f.route([(5, 0), (5, 1), (7, 1), (7, 7), (5, 7), (5, 8)], end_off=0.36)
        f.route([(9, 0), (9, 1), (7, 1), (7, 7), (9, 7), (9, 8)], end_off=0.36)
    return f.svg()


def overview():
    """Five mini maps for the at-a-glance slide."""
    return [central(20, True), distributed(20, True), drop_off(20, True), circulatory(20, True), dynamic("pm", 20, True)]


# ---------------------------------------------------------------- other scenes
def idea():
    f = warehouse("idea", 60, ["idle", "parked", "spot", "route"], "What a park spot is",
                  "An AGV finishes a drop at S5, has no new order, and drives to a nearby park spot off the aisle.")
    for c in DIST:
        f.spot(*c)
    f.agv(9, 0, INK); f.agv(0, 4, INK)
    f.agv(7, 7, ACC, ghost=True)
    f.agv(5, 8, ACC, "s")
    f.route([(7, 7), (5, 7), (5, 8)], end_off=0.36)
    f.note(7, 7, "1  Drop done, no order", dy=-1.9, color=ACC)
    f.note(5, 8, "2  Waits here, off the aisle", dy=-1.85, color=ACC)
    return f.svg()


def offroute(good):
    f = warehouse("off-" + ("good" if good else "bad"), 44, None, "Off-route rule",
                  "A parked AGV in the cross aisle blocks a working AGV; parked in a side pocket it blocks nobody.")
    if good:
        f.spot(14, 4); f.agv(14, 4, ACC, "w")
        f.agv(7, 7, BLUE, "n"); f.route([(7, 7), (7, 1), (7, 0)], color=BLUE, dashed=False, end_off=0.45)
    else:
        f.agv(7, 4, ACC, "n")
        f.agv(7, 7, BLUE, "n"); f.route([(7, 7), (7, 5)], color=BLUE, dashed=False, end_off=0.42)
        f.note(7, 4, "Parked in the aisle", dx=0.7, dy=0.0, color=ACC, size=20, anchor="start")
        f.note(7, 6, "Blocked", dx=0.7, dy=0.0, color=BLUE, size=20, anchor="start")
    return f.svg()


def _bfs(f, passable, src):
    dist = {src: 0}; q = deque([src])
    while q:
        c, r = q.popleft()
        for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c + dc, r + dr)
            if n in passable and n not in dist:
                dist[n] = dist[(c, r)] + 1; q.append(n)
    return dist


def demand():
    W = {"S1": 40, "S2": 10, "S3": 5, "S4": 30, "S5": 25, "S6": 5}
    f = warehouse("demand", 50, ["idle", "spot", "station", "demand"], "Choosing spots by demand",
                  "Stations are weighted by requests per hour; the three spots that minimise demand-weighted travel are chosen.",
                  pad=(44, 0, 44, 0))
    cands = DIST + ZONE[:1] + [(14, 2), (14, 6), (0, 6)]
    passable = set(f.aisles) | set(STATIONS.values()) | set(cands)
    dmat = {s: _bfs(f, passable, s) for s in cands}
    import itertools
    best = min(itertools.combinations(cands, 3),
               key=lambda S: sum(w * min(dmat[s][STATIONS[n]] for s in S) for n, w in W.items()))
    for n, w in W.items():
        c, r = STATIONS[n]
        f.heat(c, r, w / 40)
        f.text_at(f.mid(c, r)[0], (f.xy(c, r)[1] - 12) if r == 0 else (f.xy(c, r)[1] + f.c + 30),
                  f"{w} / h", color=MUTED, size=22, anchor="middle", weight=600)
    for s in cands:
        f.spot(*s, chosen=s in best)
        if s in best:
            f.agv(*s, ACC, "n" if s[1] == 8 else ("s" if s[1] == 0 else "e"))
    return f.svg(), best


def reserve(mode):
    f = Floor("res-" + mode, 11, 4, 72, title="Reserve the spot when you assign it",
              desc="Two idle AGVs choose the same spot when they arrive and get stuck; reserving at assignment sends the second to another spot.")
    f.aisle(0, 2, 10, 2)
    f.racks(0, 3, 10, 3, None)
    f.spot(5, 1, "P1", chosen=(mode == "good")); f.spot(8, 1, "P2")
    f.agv(1, 2, ACC, "e"); f.agv(10, 2, INK, "w")
    if mode == "bad":
        f.route([(1, 2), (5, 2), (5, 1)], end_off=0.4)
        f.route([(10, 2), (5, 2), (5, 1)], color=INK, end_off=0.4)
        f.note(5, 1, "Both want P1: they block each other", dy=-0.8, color=ACC, size=20)
    else:
        f.route([(1, 2), (5, 2), (5, 1)], end_off=0.4)
        f.route([(10, 2), (8, 2), (8, 1)], color=INK, end_off=0.4)
        f.note(5, 1, "Reserved at assignment", dy=-0.8, color=ACC, size=20)
        f.note(8, 1, "Goes to P2", dx=1.2, dy=-0.8, color=MUTED, size=20)
    return f.svg()


def deep_lane():
    f = Floor("lane", 11, 6, 80, legend=["idle", "parked", "spot"], title="Deep parking lane",
              desc="Three AGVs park in a dead-end lane; only the one at the front can leave without moving the others.")
    f.aisle(0, 4, 10, 4)
    f.racks(0, 5, 10, 5, None)
    for r in (1, 2, 3):
        f.spot(5, r, "")
    f.agv(5, 1, INK, "s"); f.agv(5, 2, INK, "s"); f.agv(5, 3, ACC, "s")
    f.route([(5, 3), (5, 4), (9, 4)], end_off=0.3)
    f.outline(5, 1, 5, 3)
    f.note(5, 1, "Last out: blocked", dx=2.2, dy=0.0, color=MUTED, size=20)
    f.note(5, 3, "Front: leaves first", dx=-2.3, dy=0.0, color=ACC, size=20)
    f.note(5, 0, "Dead end", dy=0.2, color=SOFT, size=20, boxed=False)
    return f.svg()


def count():
    f = Floor("count", 12, 3, 92, title="How many spots",
              desc="Six AGVs need at least six rest spots (chargers count), plus spares for maintenance and growth.")
    for i in range(6):
        f.agv(i, 0, INK, "s")
    f.charger(0, 2); f.charger(1, 2)
    for i in range(2, 6):
        f.spot(i, 2)
    f.spot(6, 2, "+", chosen=True); f.spot(7, 2, "+", chosen=True)
    f.text_at(f.xy(6, 0)[0] + 16, f.mid(6, 0)[1] + 8, "6 AGVs", color=INK, size=26, weight=600)
    f.text_at(f.xy(8, 2)[0] + 16, f.mid(8, 2)[1] + 8, "6 + 2 spares", color=ACC, size=26, weight=600)
    for i in range(6):
        x, y = f.mid(i, 1)
        f.L["routes"].append(f'<path d="M{x} {y-14}L{x} {y+14}" stroke="{SOFT}" stroke-width="3" marker-end="url(#count-soft)"/>')
    return f.svg()


def charging():
    f = Floor("charge", 11, 5, 80, legend=["idle", "parked", "charger", "spot"], title="Chargers inside the park bay", pad=(0, 40, 0, 0),
              desc="Three chargers and four park spots share one bay off the aisle; a low-battery AGV is sent to a reserved charger.")
    f.aisle(0, 3, 10, 3)
    f.racks(0, 4, 10, 4, None)
    for c in (1, 2, 3):
        f.charger(c, 2)
    f.spot(4, 2, "W")
    for c in (6, 7, 8, 9):
        f.spot(c, 2)
    f.agv(1, 2, INK, "s"); f.agv(2, 2, INK, "s"); f.agv(7, 2, INK, "s")
    f.reserved(3, 2, ACC)
    f.agv(10, 3, ACC, "w")
    f.route([(10, 3), (3, 3), (3, 2)], end_off=0.4)
    f.note(10, 3, "Battery 18%", dx=0.45, dy=0.95, color=ACC, size=20, anchor="end")
    f.note(4, 2, "Wait pocket", dy=-0.95, color=MUTED, size=20)
    f.note(3, 2, "Reserved", dx=-1.4, dy=-0.95, color=ACC, size=20)
    return f.svg()


def executor(blocked):
    f = Floor("exe-" + ("bad" if blocked else "good"), 14, 3, 56, title="A parked AGV holds its node",
              desc="With 3-node look-ahead reservation, a working AGV cannot reserve the node held by an AGV parked in the aisle.")
    f.aisle(0, 1, 13, 1)
    f.racks(0, 2, 13, 2, None)
    if not blocked:
        f.spot(7, 0)
    f.agv(2, 1, BLUE, "e")
    if blocked:
        f.reserved(3, 1); f.reserved(4, 1); f.reserved(5, 1)
        f.agv(6, 1, ACC, "e"); f.reserved(6, 1, ACC)
        f.note(6, 1, "Parked in the aisle: node held forever", dx=-0.4, dy=0.85, color=ACC, size=20, anchor="start")
        f.note(4, 1, "3 nodes reserved, 4th refused: waits", dx=-2.4, dy=-0.85, color=BLUE, size=20, anchor="start")
    else:
        f.agv(7, 0, ACC, "s")
        f.reserved(3, 1); f.reserved(4, 1); f.reserved(5, 1)
        f.route([(2, 1), (12, 1)], color=BLUE, dashed=False, end_off=0.3, start_off=0.4)
        f.note(7, 0, "Parked in a pocket", dx=0.6, dy=0.0, color=ACC, size=20, anchor="start")
    return f.svg()


def yield_vs_park(mode):
    f = warehouse("yield-" + mode, 44, None, "Park or yield",
                  "Parking sends the idle AGV on a long trip; yielding keeps it in place and steps aside only when another AGV passes.")
    if mode == "park":
        f.spot(0, 5)
        f.agv(9, 1, ACC, ghost=True); f.agv(0, 5, ACC, "e")
        f.route([(9, 1), (1, 1), (1, 5), (0, 5)], end_off=0.36)
    else:
        f.agv(7, 1, ACC, ghost=True); f.agv(7, 2, ACC, "n")
        f.route([(7, 1), (7, 2)], end_off=0.3, start_off=0.2)
        f.agv(3, 1, BLUE, "e"); f.route([(3, 1), (11, 1)], color=BLUE, dashed=False, end_off=0.3)
        f.note(7, 2, "Steps aside", dx=2.0, dy=0.3, color=ACC, size=20)
    return f.svg()


def priority_flow():
    d = dd.Diagram("prio", 1664, 520, "Choosing a spot", "Decision order when an AGV becomes idle.")
    y, h, w = 60, 150, 270
    xs = [0, 348, 697, 1046, 1394]
    names = [("AGV is idle", "no order waiting", "backend"), ("Battery low?", "below threshold", "plain"),
             ("Legal rest spot?", "where it stands", "plain"), ("Best free spot", "by coverage", "backend"),
             ("Reserve it now", "then drive there", "focal")]
    for x, (n, s, k) in zip(xs, names):
        d.node(x, y, w, h, n, s, kind=k)
    for i in range(4):
        x1 = xs[i] + w; x2 = xs[i + 1]
        p = [(x1, y + h / 2), (x2, y + h / 2)]
        d.arrow(p)
        if i in (1, 2):
            d.on(p, "no", at=(x1 + x2 - 16) / 2)
    d.node(348, 340, w, 130, "Free charger", "reserve, charge", kind="backend")
    d.node(697, 340, w, 130, "Stay put", "no extra travel", kind="backend")
    for x in (348, 697):
        p = [(x + w / 2, y + h), (x + w / 2, 340)]
        d.arrow(p); d.on(p, "yes")
    d.text(1046 + w / 2, 300, "Trip can be interrupted by a new order", 24, SOFT, 500, anchor="middle")
    p = d.check()
    if p: raise SystemExit("prio: " + "; ".join(p))
    return d.fixed_svg()


def evidence():
    """Bar pairs from Lee, Park & Jang (2024)."""
    rows = [("Average waiting time", 136.38, 113.23, "s"), ("Average delivery time", 275.85, 249.83, "s"),
            ("Time spent charging", 17.20, 20.89, "%")]
    W, H = 1664, 470
    out = [f'<svg class="fig" xmlns="http://www.w3.org/2000/svg" role="img" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'aria-labelledby="ev-t"><title id="ev-t">Nearest-spot parking versus spreading idle AGVs</title>']
    lab_w, bar_x, bar_max = 420, 440, 820
    y = 30
    for name, a, b, u in rows:
        top = max(a, b)
        out.append(f'<text x="0" y="{y+52}" fill="#111111" font-family="{SANS}" font-size="28" font-weight="600">{name}</text>')
        for i, (v, col, tag) in enumerate(((a, "#B5B5B3", "Nearest spot"), (b, ACC, "Spread (k-median)"))):
            yy = y + i * 50; wv = bar_max * v / top
            out.append(f'<rect x="{bar_x}" y="{yy+14}" width="{wv:.0f}" height="36" fill="{col}"/>')
            val = f"{v:.1f} {u}" if u == "s" else f"{v:.1f}%"
            out.append(f'<text x="{bar_x+wv+16:.0f}" y="{yy+42}" fill="{"#111111" if i else MUTED}" font-family="{SANS}" '
                       f'font-size="24" font-weight="{600 if i else 400}">{val}  {tag}</text>')
        out.append(f'<line x1="0" y1="{y+124}" x2="{W}" y2="{y+124}" stroke="#E2E2E0" stroke-width="2"/>')
        y += 146
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------- pushing
def push_overview():
    f = warehouse("push", 60, ["idle", "busy", "spot", "route"], "Pushing a parked AGV",
                  "A working AGV's planned route runs through an idle AGV parked in the cross aisle; the fleet manager pushes the idle AGV ahead to a free pocket.")
    for c in ((5, 0), (9, 0), (14, 4)):
        f.spot(*c, chosen=(c == (9, 0)))
    f.agv(14, 4, INK, "w")
    f.agv(7, 7, BLUE, "n")
    f.route([(7, 7), (7, 1), (7, 0)], color=BLUE, dashed=False, end_off=0.45, width=4)
    f.agv(7, 4, ACC, ghost=True)
    f.agv(9, 0, ACC, "s")
    f.route([(7, 4), (7, 1), (9, 1), (9, 0)], end_off=0.36)
    f.note(7, 7, "1  Route to S2 is planned", dx=0.6, dy=-0.95, color=BLUE, anchor="start")
    f.note(7, 4, "2  Parked AGV on the route", dx=-0.6, dy=0.0, color=ACC, anchor="end")
    f.note(9, 0, "3  Pushed ahead to a free spot", dx=0.0, dy=1.9, color=ACC)
    return f.svg()


def push_direction(good):
    f = Floor("pushdir-" + ("good" if good else "bad"), 14, 3, 56, title="Push target direction",
              desc="Pushing the parked AGV to a spot behind the working AGV makes them meet head-on; a spot ahead keeps both moving the same way.")
    f.aisle(0, 1, 13, 1)
    f.racks(0, 2, 13, 2, None)
    f.spot(2, 0, chosen=not good); f.spot(10, 0, chosen=good)
    f.agv(4, 1, BLUE, "e")
    f.agv(8, 1, ACC, "w" if not good else "e")
    if good:
        f.route([(8, 1), (10, 1), (10, 0)], end_off=0.36)
        f.route([(4, 1), (12, 1)], color=BLUE, dashed=False, end_off=0.3, start_off=0.4, width=3)
        f.note(10, 0, "Target ahead", dx=0.6, dy=0.0, color=ACC, size=20, anchor="start")
    else:
        f.route([(8, 1), (2, 1), (2, 0)], end_off=0.36)
        f.note(6, 1, "Head-on: both stuck", dy=0.85, color=ACC, size=20)
        f.note(2, 0, "Target behind", dx=0.6, dy=0.0, color=ACC, size=20, anchor="start")
    return f.svg()


def push_narrow():
    f = Floor("pushnarrow", 12, 5, 72, legend=["idle", "busy", "spot", "station"], title="Push before entering a dead end",
              desc="The working AGV must reach station S at the end of a dead-end lane where an idle AGV waits; it waits outside while the idle AGV is pushed out to a pocket.")
    f.aisle(0, 3, 11, 3); f.aisle(6, 1, 6, 2)
    f.racks(0, 4, 11, 4, None)
    f.station(6, 0, "S")
    f.spot(9, 2, chosen=True)
    f.agv(6, 1, ACC, ghost=True)
    f.agv(9, 2, ACC, "s")
    f.route([(6, 1), (6, 3), (9, 3), (9, 2)], end_off=0.36)
    f.agv(4, 3, BLUE, "e")
    f.route([(1, 3), (4, 3)], color=BLUE, dashed=False, start_off=0.0, end_off=0.42, width=3, end=False)
    f.note(4, 3, "Waits outside the lane", dx=0.0, dy=-0.95, color=BLUE, size=20)
    f.note(6, 1, "Pushed out first", dx=0.6, dy=0.0, color=ACC, size=20, anchor="start")
    f.note(6, 0, "Dead end", dx=-0.6, dy=0.0, color=SOFT, size=20, anchor="end", boxed=False)
    return f.svg()
