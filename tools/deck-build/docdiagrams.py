"""Diagrams for the doc-based decks (diagram-design Swiss profile, slide scale)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from dd import *
SRC = os.environ.get("DIA_OUT", "/home/user/src")
def out(deck, sid): return f"{SRC}/{deck}/dia/{sid}.svg"

# ---------------- WEB GUI ----------------
d = Diagram("wg-split", 1664, 240, "Client and server", "The browser sends control requests to the C# server; the server streams the simulation state back.")
p = [(560, 72), (1104, 72)]; d.arrow(p); d.on(p, "control · POST")
p = [(1104, 168), (560, 168)]; d.arrow(p, "accent", dashed=True); d.on(p, "state · SSE stream", side="below", color=ACC)  # mirrors the top arrow
d.node(0, 0, 560, 240, "Browser (client)", subs=["web/ · React + TypeScript", "draws grid, AGVs, routes", "sends Play, Pause, Step"])
d.node(1104, 0, 560, 240, "C# server", subs=["src/AgvSim.Server · ASP.NET Core", "owns and steps the simulation", "answers control, streams state"])
d.save(out("webgui", "split"))

d = Diagram("wg-url", 1664, 168, "Parts of a URL", "http://localhost:5080/api/state splits into protocol, machine, port and path.")
parts = [("http://", ["protocol", "how to talk"]), ("localhost", ["machine", "this computer"]),
         (":5080", ["port", "launchSettings.json"]), ("/api/state", ["path", "mapped in Program.cs"])]
for i, (n, s) in enumerate(parts):
    d.node(i * 424, 0, 392, 168, n, subs=s, name_size=36, align="center", kind="focal" if i == 2 else "backend")
d.save(out("webgui", "url"))

d = Diagram("wg-ports", 1664, 200, "Ports", "The browser opens Vite on port 5173; Vite forwards /api requests to the C# server on port 5080.")
p = [(400, 60), (632, 60)]; d.arrow(p); d.on(p, "opens :5173", at=508)
p = [(1032, 60), (1264, 60)]; d.arrow(p, "accent"); d.on(p, "forwards /api", at=1140, color=ACC)
d.node(0, 0, 400, 120, "Browser", "the page you look at")
d.node(632, 0, 400, 120, "Vite :5173", "dev server, Node.js")
d.node(1264, 0, 400, 120, "C# server :5080", "AgvSim.Server, .NET")
d.text(832, 168, "set in web/vite.config.ts", 22, SOFT, anchor="middle")
d.text(1464, 168, "set in launchSettings.json", 22, SOFT, anchor="middle")
d.save(out("webgui", "ports"))

d = Diagram("wg-flow", 1664, 500, "Opening the page", "The browser loads the app from Vite, loads setup data, opens the live stream, then sends control requests.")
cx = [200, 832, 1464]
for x in cx: d.line([(x, 84), (x, 500)], "#B5B5B3", 2, "8,8")
def msg(x1, x2, y, t, kind="default", dashed=False):
    p = [(x1, y), (x2 + (-6 if x2 > x1 else 6), y)]
    d.arrow(p, kind, dashed=dashed)
    # centred between the source lifeline and the next one, so the text never crosses a lifeline
    nxt = min((c for c in cx if c > x1), default=x2) if x2 > x1 else max((c for c in cx if c < x1), default=x2)
    d.on(p, t, at=(x1 + nxt) / 2, color=ACC if kind == "accent" else INK, size=22, mono=True, weight=400)
msg(200, 832, 150, "1  GET /  (the app)"); msg(832, 200, 204, "page + code", "soft", True)
msg(200, 1464, 276, "2  GET /api/options, /scenario, /map")
msg(200, 1464, 348, "3  GET /api/stream  (stays open)"); msg(1464, 200, 402, "data: snapshot, after every step", "accent", True)
msg(200, 1464, 474, "4  POST /api/play, /pause, /step, /speed/{n}")
for x, n in zip(cx, ["Browser", "Vite :5173", "C# server :5080"]):
    d.node(x - 180, 0, 360, 84, n, align="center")
d.save(out("webgui", "flow"))

# ---------------- SIM PLAN ----------------
d = Diagram("sp-arch", 1664, 504, "Simulator architecture", "Three swappable slots propose plans and moves; the engine's tick loop applies them and its referee checks collisions and deadlocks.")
d.zone(0, 176, 1664, 328, "Engine · owns time and safety", "bottom")
for i, (n, s) in enumerate([("IPathPlanner", "A*, space-time A*, SIPP"), ("ITrafficPlanner", "Prioritized, Windowed, CBS, PIBT"), ("IExecutor", "follower, reservation, ADG")]):
    x = i * 568
    d.arrow([(x + 264, 112), (x + 264, 216)])
    d.node(x, 0, 528, 112, n, s, tag="slot")
d.on([(264, 112), (264, 216)], "proposes", at=144)  # centred on the part above the engine zone
p = [(422, 304), (422, 368)]; d.arrow(p); d.on(p, "checks result")
p = [(1254, 304), (1254, 368)]; d.arrow(p); d.on(p, "records")
d.node(24, 216, 1616, 88, "Tick loop", "each tick: ask the slots, approve moves, apply them; replan on new task, every h ticks, or delay")
d.node(24, 368, 796, 88, "Referee", "counts collisions and deadlocks itself", "focal")
d.node(868, 368, 772, 88, "Metrics", "throughput, lead time, wait, planning time")
d.save(out("simplan", "arch"))

d = Diagram("sp-roadmap", 1664, 200, "Algorithms roadmap", "Five stages from plain A* to CBS and PIBT; stage 1 is the common industry baseline, rolling node reservation.")
st = [("A*", "no coordination", "shows collisions"), ("Node reservation", "+ deadlock detector", "safe, but jams"),
      ("Space-time A*", "+ prioritized", "plans around others"), ("SIPP, windowed", "+ ADG executor", "scales to a stream"),
      ("CBS, PIBT", "optimal vs fast", "best vs fastest")]
for i, (n, s, w) in enumerate(st):
    x = i * 340
    if i: d.arrow([(x - 36, 68), (x, 68)])
    d.node(x, 0, 304, 136, n, s, "focal" if i == 1 else "backend", align="center", tag=f"stage {i}", name_size=28)
    d.text(x + 152, 184, w, 24, SOFT, anchor="middle")
d.save(out("simplan", "roadmap"))

# ---------------- TRAFFIC ----------------
d = Diagram("tc-layers", 1664, 480, "Traffic control stack", "Task assignment on top, two optional planning layers, the always-needed execution rules, then the AGVs.")
rows_ = [("Task assignment", "who takes which order", "external"), ("1  Route planner", "full timed routes to the goal", "backend"),
         ("2  Windowed planner", "next few steps, repeated every few seconds", "backend"),
         ("3  Execution rules", "lock the next nodes, release after passing", "focal"), ("AGVs", "drive, report progress", "store")]
for i, (n, s, k) in enumerate(rows_):
    d.node(0, i * 100, 1184, 80, n, s, k)
d.line([(1224, 100), (1224, 280)], INK, 3); d.text(1256, 182, "Planning: a choice", 30, INK, 600, family=HEAD); d.text(1256, 216, "route quality", 24, SOFT)
d.line([(1224, 300), (1224, 380)], ACC, 4); d.text(1256, 332, "Safety: always", 30, ACC, 600, family=HEAD); d.text(1256, 364, "works when AGVs run late", 24, SOFT)
d.save(out("traffic", "layers"))

d = Diagram("tc-window", 1664, 330, "Windowed planning", "Plan w steps collision-free, execute the first h, then re-plan from the new positions.")
C = 80; X0 = 32
def strip(y, off, label):
    for c in range(20):
        x = X0 + c * C
        if off <= c < off + 3: f, s = ACC, ACC
        elif off + 3 <= c < off + 8: f, s = PAPER2, INK
        else: f, s = PAPER, "#B5B5B3"
        fo = ' fill-opacity="0.85"' if f == ACC else ""
        d.raw(f'<rect x="{x}" y="{y}" width="{C - 8}" height="56" fill="{f}"{fo} stroke="{s}" stroke-width="2"/>', "nodes")
    d.text(X0, y - 16, label, eyebrow=True)
strip(40, 0, "plan now: window w = 8 steps")
strip(232, 3, "3 steps later: re-plan from the new positions")
d.text(X0, 132, "executed (h = 3)", 24, ACC, 600)
d.text(X0 + 3 * C + 16, 132, "planned, may change", 24, MUTED)
d.text(X0 + 8 * C + 40, 132, "beyond the window: not checked", 24, SOFT)
d.save(out("traffic", "window"))

d = Diagram("tc-stack", 1664, 344, "Recommended stack", "Assignment feeds a windowed planner, which feeds a reservation executor that grants locks to the AGVs; a deadlock detector and one-way lanes support the planner.")
xs = [0, 488, 976, 1464]
p = [(330, 56), (488, 56)]; d.arrow(p); d.on(p, "goals", at=401)
p = [(818, 56), (976, 56)]; d.arrow(p, "accent"); d.on(p, "order", at=889, color=ACC)
p = [(1306, 56), (1464, 56)]; d.arrow(p); d.on(p, "locks", at=1377)
p = [(330, 288), (600, 288), (600, 112)]; d.arrow(p, "soft"); d.on(p, "weights", seg=1, side="left", color=SOFT)  # mirrors "re-plan"
p = [(976, 288), (706, 288), (706, 112)]; d.arrow(p, "soft"); d.on(p, "re-plan", seg=1)
p = [(1141, 232), (1141, 112)]; d.arrow(p, "soft", end=False, start=True); d.on(p, "watches")
d.node(0, 0, 330, 112, "Task assignment", "travel, congestion, age")
d.node(488, 0, 330, 112, "Windowed planner", "RHCR, 1–5 s", "focal")
d.node(976, 0, 330, 112, "Reservation exec.", "ADG order, free on exit", "focal")
d.node(1464, 0, 200, 112, "AGVs", "drive", "store")
d.node(0, 232, 330, 112, "One-way lanes", "guidance weights")
d.node(976, 232, 330, 112, "Deadlock detector", "cycle check + recovery")
d.save(out("traffic", "stack"))
