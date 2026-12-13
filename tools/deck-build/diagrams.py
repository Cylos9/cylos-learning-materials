"""Redraw every deck diagram with the diagram-design Swiss profile (slide scale)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from dd import *

SRC = os.environ.get("DIA_OUT", "/home/user/src")
def out(deck, sid):
    os.makedirs(f"{SRC}/{deck}/dia", exist_ok=True)
    return f"{SRC}/{deck}/dia/{sid}.svg"

# ======================= EXPLAINER =======================
# --- architecture (type: architecture) ---
d = Diagram("ex-arch", 1664, 592, "AGV simulator architecture: four layers",
            "The browser reaches the ASP.NET server through the Vite dev server; the server controls SimulationHost; "
            "SimulationHost and the CLI run the Core engine, and algorithms plug into its two slots.")
d.zone(0, 400, 1664, 192, "AgvSim.Core · the simulation engine: owns time, AGVs and safety", "bottom")
d.arrow([(360, 56), (456, 56)], start=True)
d.arrow([(816, 56), (912, 56)], start=True)
p = [(1484, 112), (1484, 208)]; d.arrow(p); d.on(p, "controls")
p = [(180, 320), (180, 428)]; d.arrow(p); d.on(p, "runs N ticks")
p = [(1484, 320), (1484, 428)]; d.arrow(p); d.on(p, "calls Step()", side="left")  # no room on the right
d.arrow([(622, 320), (622, 428)], "accent"); d.arrow([(1042, 320), (1042, 428)], "accent")
d.text(832, 382, "plugs in", 24, ACC, 500, anchor="middle")  # shared by the two slot arrows, centred between them
d.node(0, 0, 360, 112, "Browser", "React GUI, draws the map")
d.node(456, 0, 360, 112, "Vite dev server", ":5173, forwards /api")
d.node(912, 0, 752, 112, "AgvSim.Server", "ASP.NET Core on :5080 · REST /api/* · SSE /api/stream")
d.node(0, 208, 360, 112, "AgvSim.Cli", "headless run, prints table")
d.node(456, 208, 752, 112, "AgvSim.Algorithms", "Registry: AStar, Independent, PlanFollower")
d.node(1304, 208, 360, 112, "SimulationHost", "clock, 1 to 60 ticks/s")
d.node(24, 428, 356, 112, "Tasks", "generator + assigner")
d.node(444, 428, 356, 112, "ITrafficPlanner", "proposes routes", "focal", tag="slot")
d.node(864, 428, 356, 112, "IExecutor", "approves steps", "focal", tag="slot")
d.node(1284, 428, 356, 112, "Referee", "collisions + metrics")
d.save(out("explainer", "architecture"))

# --- projects (type: dependency graph) ---
d = Diagram("ex-proj", 1664, 488, "Project references in the AgvSim solution",
            "Server and Cli reference Algorithms, Algorithms and Tests reference Core, and the web app talks to the server over HTTP only.")
p = [(290, 56), (416, 56)]; d.arrow(p, "soft", dashed=True); d.on(p, "HTTP", at=345, color=SOFT)
d.arrow([(596, 112), (596, 216)]); d.arrow([(1052, 112), (1052, 216)])
d.arrow([(824, 328), (824, 376)])
d.arrow([(1484, 112), (1484, 432), (1232, 432)])
d.node(0, 0, 290, 112, "web/", "React + Vite", "optional", sub2="TypeScript")
d.node(416, 0, 360, 112, "AgvSim.Server", "API + stream")
d.node(872, 0, 360, 112, "AgvSim.Cli", "console app")
d.node(1304, 0, 360, 112, "AgvSim.Tests", "xUnit")
d.node(416, 216, 816, 112, "AgvSim.Algorithms", "plug-ins + Registry + Scenario")
d.node(416, 376, 816, 112, "AgvSim.Core", "model, interfaces, engine (no algorithms)", "focal")
d.text(0, 424, "Arrow = project reference", 22, SOFT)
d.text(0, 456, "Dashed = HTTP, not a reference", 22, SOFT)
d.save(out("explainer", "projects"))

# --- states (type: state machine) ---
d = Diagram("ex-states", 1664, 272, "AGV life cycle in the simulator",
            "An AGV goes Idle, ToPickup, Loading, ToDrop, Unloading and back to Idle when its task is done.")
xs = [0, 346, 692, 1038, 1384]
for a, b in zip(xs, xs[1:]):
    d.arrow([(a + 280, 56), (b, 56)])
p = [(1524, 112), (1524, 196), (140, 196), (140, 112)]; d.arrow(p)
d.on(p, "task done: completed tick saved, throughput +1", seg=1)
for x, (n, s) in zip(xs, [("Idle", "to parking"), ("ToPickup", "drives empty"), ("Loading", "waits 3 ticks"),
                         ("ToDrop", "drives loaded"), ("Unloading", "waits 3 ticks")]):
    d.node(x, 0, 280, 112, n, s, "focal" if n == "ToDrop" else "backend")
d.save(out("explainer", "states"))

# --- referee (custom: two conflict pictograms) ---
d = Diagram("ex-ref", 640, 256, "Vertex and edge conflicts",
            "A vertex conflict is two AGVs in the same cell in the same tick; an edge conflict is two AGVs swapping cells in one tick.")
d.text(0, 30, "Vertex conflict", 30, INK, 600)
d.text(352, 30, "Edge conflict", 30, INK, 600)
cell = 88
# vertex: three cells, middle shared
for i in range(3):
    fill = TINT if i == 1 else PAPER
    d.raw(f'<rect x="{i*cell}" y="64" width="{cell}" height="{cell}" fill="{fill}" stroke="{INK if i != 1 else ACC}" stroke-width="3"/>', "nodes")
d.raw(f'<circle cx="44" cy="108" r="22" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>'
      f'<circle cx="220" cy="108" r="22" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>', "nodes")
d.raw(f'<path d="M66 108H116" stroke="{ACC}" stroke-width="4" marker-end="url(#ex-ref-accent)"/>'
      f'<path d="M198 108H148" stroke="{ACC}" stroke-width="4" marker-end="url(#ex-ref-accent)"/>', "texts")
# edge: two cells, swap
for i in range(2):
    d.raw(f'<rect x="{352+i*cell}" y="64" width="{cell}" height="{cell}" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>', "nodes")
d.raw(f'<circle cx="396" cy="108" r="22" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>'
      f'<circle cx="484" cy="108" r="22" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>', "nodes")
d.raw(f'<path d="M396 84V60Q396 52 404 52H476Q484 52 484 60V80" fill="none" stroke="{ACC}" stroke-width="4" marker-end="url(#ex-ref-accent)"/>'
      f'<path d="M484 132V156Q484 164 476 164H404Q396 164 396 156V136" fill="none" stroke="{ACC}" stroke-width="4" marker-end="url(#ex-ref-accent)"/>', "texts")
d.text(0, 212, "two AGVs, same cell,", 24, SOFT); d.text(0, 244, "same tick", 24, SOFT)
d.text(352, 212, "two AGVs swap cells", 24, SOFT); d.text(352, 244, "in one tick", 24, SOFT)
d.save(out("explainer", "referee"))

# --- flow (type: sequence) ---
d = Diagram("ex-flow", 1664, 560, "Browser, server and engine messages",
            "The browser posts reset and play to the server, which drives SimulationHost; each Step changes the simulation "
            "and the server pushes a new snapshot to the browser over the open event stream.")
cx = [150, 640, 1110, 1514]
for x in cx:
    d.line([(x, 84), (x, 560)], "#B5B5B3", 2, "8,8")
d.raw(f'<rect x="40" y="376" width="1600" height="176" fill="none" stroke="{SOFT}" stroke-width="2"/>', "zones")
d.zones.append(d._eyebrow(172, 410, "loop · every 1/speed s"))  # starts right of the Browser lifeline, so no text crosses a line
def msg(x1, x2, y, t, kind="default", dashed=False):
    p = [(x1, y), (x2 + (-6 if x2 > x1 else 6), y)]
    d.arrow(p, kind, dashed=dashed)
    d.on(p, t, at=(x1 + x2) / 2, color=ACC if kind == "accent" else INK, size=22, mono=True, weight=400)
msg(150, 640, 156, "POST /api/reset"); msg(640, 1110, 156, "Reset(scenario)"); msg(1110, 1514, 156, "new (Registry)")
msg(150, 640, 244, "GET /api/stream"); d.text(395, 280, "stays open", 22, SOFT, anchor="middle")
msg(150, 640, 340, "POST /api/play"); msg(640, 1110, 340, "Play()")
msg(1110, 1514, 460, "Step()")
msg(1110, 640, 524, "changed"); msg(640, 150, 524, "data: {Snapshot}", "accent", True)
for x, n in zip(cx, ["Browser", "Server endpoints", "SimulationHost", "Simulation"]):
    d.node(x - 150, 0, 300, 84, n, align="center")
d.save(out("explainer", "flow"))

# ======================= C# =======================
# --- build (type: process) ---
d = Diagram("cs-build", 1664, 448, "What dotnet build does",
            "Your code is restored, compiled by Roslyn and written as an assembly of IL; obj holds intermediate files and bin holds what you run.")
xs = [0, 432, 864, 1296]
for a, b in zip(xs, xs[1:]):
    d.arrow([(a + 368, 56), (b, 56)])
d.arrow([(616, 112), (616, 216)]); d.arrow([(1048, 112), (1048, 216)]); d.arrow([(1480, 112), (1480, 216)])
for x, (n, s) in zip(xs, [("Your code", ".cs files + .csproj"), ("Restore", "NuGet packages, lock"),
                         ("Compile", "MSBuild runs Roslyn"), ("Assembly (.dll)", "IL + metadata")]):
    d.node(x, 0, 368, 112, n, s, "focal" if x == 1296 else "backend")
d.node(432, 216, 800, 112, "obj/", "restore results, generated .g.cs, half-built files", "store")
d.node(1296, 216, 368, 112, "bin/", "what you run", "store")
d.text(0, 404, "C++: preprocess, compile to machine code, link.  C#: no preprocessor pass, no link step.", 26, INK, 600)
d.text(0, 440, "The output is still IL, a portable bytecode. Machine code is made later, at run time.", 24, SOFT)
d.save(out("csharp", "build"))

# --- run (type: process with feedback) ---
d = Diagram("cs-run", 1664, 252, "What dotnet run does",
            "A launcher starts the host, the host starts the CLR, and the JIT compiles each method to machine code the first time Main's code calls it.")
xs = [0, 342, 684, 1026, 1368]
for a, b in zip(xs, xs[1:]):
    d.arrow([(a + 296, 68), (b, 68)])
p = [(1516, 136), (1516, 184), (1174, 184), (1174, 136)]; d.arrow(p, "accent", dashed=True)
d.on(p, "each new method is compiled on its first call", seg=1, side="below", color=ACC)  # above is blocked by the two up-turns
for x, (n, s1, s2) in zip(xs, [("Launcher", "AgvSim.Cli.exe", "or dotnet x.dll"), ("Host", "reads", "runtimeconfig.json"),
                               ("CLR starts", "GC, type loader,", "loads your .dll"), ("JIT", "IL to x64 code,", "per method"),
                               ("Main runs", "hot methods are", "re-JITted faster")]):
    d.node(x, 0, 296, 136, n, s1, "focal" if n == "JIT" else "backend", sub2=s2)
d.save(out("csharp", "run"))

# ======================= KEY IDEAS =======================
# --- role (type: architecture, context) ---
d = Diagram("ki-role", 1664, 176, "Where the FMS sits",
            "The WMS sends transport orders to the FMS and gets status back; the FMS sends vehicle orders to the AGVs and gets their state back.")
for (a, b), top, bot in (((360, 652), "transport orders", "status"), ((1012, 1304), "vehicle orders", "state")):
    p = [(a, 72), (b, 72)]; d.arrow(p); d.on(p, top, at=(a + b - 16) / 2)
    q = [(b, 120), (a, 120)]; d.arrow(q); d.on(q, bot, at=(a + b + 16) / 2, side="below")
d.node(0, 40, 360, 112, "WMS", "owns orders, inventory")
d.node(652, 40, 360, 112, "FMS", "owns vehicles and space", "focal")
d.node(1304, 40, 360, 112, "AGV", "owns motion, safety")
d.save(out("keyideas", "role"))

# --- architecture (type: architecture) ---
d = Diagram("ki-arch", 1664, 568, "Inside the FMS: six modules",
            "Orders flow from the WMS through the order manager, task allocator, path planner and traffic control to the AGVs; "
            "AGV state reports update the shared fleet state and map.")
d.zone(0, 136, 1664, 304); d.zones.append(d._eyebrow(1640, 166, "FMS (this project)", anchor="end"))
p = [(180, 96), (180, 176)]; d.arrow(p, start=True); d.on(p, "orders in, status out", at=116)  # centred on the part above the FMS zone
d.arrow([(392, 224), (440, 224)]); d.arrow([(808, 224), (856, 224)]); d.arrow([(1224, 224), (1272, 224)])
d.line([(624, 272), (624, 320)]); d.line([(1040, 272), (1040, 320)])
p = [(1456, 272), (1456, 472)]; d.arrow(p); d.on(p, "routes")
p = [(1272, 520), (512, 520), (512, 416)]; d.arrow(p); d.on(p, "state reports", seg=0)
d.node(0, 0, 360, 96, "WMS", "orders, priorities")
d.node(24, 176, 368, 96, "Order manager", "queue, WMS status")
d.node(440, 176, 368, 96, "Task allocator", "which AGV, what order", "focal")
d.node(856, 176, 368, 96, "Path planner", "MAPF, timed routes", "focal")
d.node(1272, 176, 368, 96, "Traffic control", "release by ADG")
d.node(24, 320, 1200, 96, "Fleet state and map", "positions, battery, reservations, roadmap graph", "store")
d.node(1272, 472, 368, 96, "AGVs / simulator", "VDA 5050 over MQTT", "external")
d.save(out("keyideas", "architecture"))

# --- challenge (custom: four drawn panels, replaces the web image) ---
d = Diagram("ki-chal", 1664, 520, "What an FMS must handle",
            "Four panels: orders keep arriving; each order needs a robot; paths must not collide; and real robots run late.")
PW, GAP, PH = 392, 32, 360
titles = [("Orders keep coming", "a steady stream, not a batch"), ("Who takes which order", "match robots to orders"),
          ("Paths must not collide", "many robots, shared aisles"), ("Delays will happen", "plans must survive them")]
for i, (t, s) in enumerate(titles):
    x0 = i * (PW + GAP)
    d.raw(f'<rect x="{x0}" y="0" width="{PW}" height="{PH}" fill="{PAPER2}"/>', "zones")
    d.text(x0, 420, t, 30, INK, 600); d.text(x0, 456, s, 24, SOFT)
def R(x, y, w, h, fill=PAPER, stroke=INK, sw=3):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
def C(x, y, r=18, fill=PAPER, stroke=INK):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="3"/>'
def A(dpath, color=MUTED, kind="default", sw=4, dash=""):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<path d="{dpath}" fill="none" stroke="{color}" stroke-width="{sw}"{ds} marker-end="url(#ki-chal-{kind})"/>'
# panel 1: order chips flowing into a shelf block
p = []
for k, y in enumerate([64, 132, 200]):
    p.append(R(40, y, 120, 48)); p.append(f'<text x="100" y="{y+32}" fill="{INK}" font-family="{SANS}" font-size="22" font-weight="600" text-anchor="middle">order</text>')
p.append(A("M168 156H232"))
for r_ in range(3):
    for c_ in range(2):
        p.append(R(248 + c_ * 56, 72 + r_ * 72, 40, 48, PAPER, SOFT, 2))
p.append(f'<text x="40" y="300" fill="{SOFT}" font-family="{SANS}" font-size="22">new orders every few seconds</text>')
d.raw("".join(p), "texts")
# panel 2: robots matched to orders
x0 = PW + GAP; p = []
for k in range(3):
    y = 84 + k * 88
    p.append(C(x0 + 72, y)); p.append(R(x0 + 296, y - 22, 44, 44))
p.append(A(f"M{x0+92} 84H{x0+288}", ACC, "accent", 5))
p.append(A(f"M{x0+92} 172H{x0+180}Q{x0+188} 172 {x0+188} 180V252Q{x0+188} 260 {x0+196} 260H{x0+288}"))
p.append(A(f"M{x0+92} 260H{x0+152}Q{x0+160} 260 {x0+160} 252V180Q{x0+160} 172 {x0+168} 172H{x0+288}"))
p.append(f'<text x="{x0+72}" y="324" fill="{SOFT}" font-family="{SANS}" font-size="22" text-anchor="middle">robots</text>')
p.append(f'<text x="{x0+318}" y="324" fill="{SOFT}" font-family="{SANS}" font-size="22" text-anchor="middle">orders</text>')
d.raw("".join(p), "texts")
# panel 3: two paths crossing at a junction
x0 = 2 * (PW + GAP); p = []
p.append(f'<path d="M{x0+56} 180H{x0+336}M{x0+196} 48V312" stroke="#D6D6D3" stroke-width="40"/>')
p.append(C(x0 + 72, 180)); p.append(C(x0 + 196, 64))
p.append(A(f"M{x0+94} 180H{x0+316}"))
p.append(A(f"M{x0+196} 86V296"))
p.append(f'<rect x="{x0+172}" y="156" width="48" height="48" fill="{TINT}" stroke="{ACC}" stroke-width="4"/>')
p.append(f'<text x="{x0+232}" y="148" fill="{ACC}" font-family="{SANS}" font-size="22" font-weight="600">same spot?</text>')
d.raw("".join(p), "texts")
# panel 4: planned vs actual timing
x0 = 3 * (PW + GAP); p = []
p.append(f'<text x="{x0+32}" y="92" fill="{SOFT}" font-family="{SANS}" font-size="22">plan</text>')
p.append(R(x0 + 120, 68, 160, 36, PAPER, INK))
p.append(f'<text x="{x0+32}" y="172" fill="{SOFT}" font-family="{SANS}" font-size="22">real</text>')
p.append(R(x0 + 120, 148, 160, 36, PAPER, SOFT, 2)); p.append(R(x0 + 280, 148, 72, 36, TINT, ACC, 3))
p.append(f'<text x="{x0+316}" y="224" fill="{ACC}" font-family="{SANS}" font-size="22" font-weight="600" text-anchor="middle">+5 s</text>')
p.append(f'<path d="M{x0+32} 264H{x0+360}" stroke="{SOFT}" stroke-width="2" marker-end="url(#ki-chal-soft)"/>')
p.append(f'<text x="{x0+32}" y="300" fill="{SOFT}" font-family="{SANS}" font-size="22">time</text>')
d.raw("".join(p), "texts")
d.save(out("keyideas", "challenge"))

# --- states (type: state machine) ---
d = Diagram("ki-states", 1664, 392, "AGV states in an FMS",
            "An idle AGV is assigned an order, drives to pickup, loads, carries and unloads, then returns to idle; "
            "it can also leave idle to charge, and any state can fall into a fault.")
d.zone(0, 0, 1664, 176, "Order execution")
row = [(24, "To pickup", "routing, MAPF, delays"), (440, "Loading", "device handshake"),
       (856, "Carrying", "routing, MAPF, delays"), (1272, "Unloading", "drop confirmation")]
for (a, *_), (b, *_) in zip(row, row[1:]):
    d.arrow([(a + 368, 100), (b, 100)])
p = [(147, 264), (147, 152)]; d.arrow(p, "accent"); d.on(p, "assign", color=ACC)
p = [(1456, 152), (1456, 212), (269, 212), (269, 264)]; d.arrow(p); d.on(p, "delivered", seg=1)
p = [(392, 296), (584, 296)]; d.arrow(p, "accent"); d.on(p, "battery low", at=480, color=ACC)
p = [(584, 336), (392, 336)]; d.arrow(p); d.on(p, "charged", at=496, side="below")  # mirrors "battery low"
for x, n, s in row:
    d.node(x, 48, 368, 104, n, s)
d.node(24, 264, 368, 104, "Idle / parked", "allocation, where to park")
d.node(584, 264, 368, 104, "Charging", "when, which charger")
d.node(1272, 264, 368, 104, "Fault", "from any state: recover", "optional")
d.save(out("keyideas", "states"))

# --- mapf (type: process, four parallel methods) ---
d = Diagram("ki-mapf", 1664, 528, "Four ways to keep two AGVs apart",
            "Prioritized planning, CBS, PIBT and time windows each resolve the junction clash at a different step.")
xs = [368, 704, 1040, 1376]
rows = [("Prioritized", "one AGV at a time", [("Plan A first", "shortest path"), ("Reserve A", "cells + times"),
                                               ("Plan B around A", "reservations"), ("B waits", "one step")]),
        ("CBS", "plan, then fix clashes", [("Plan A, B alone", "ignore others"), ("Find clash", "J at t=2"),
                                          ("Branch", "A or B yields"), ("Keep cheapest", "optimal")]),
        ("PIBT", "decide each tick", [("Every tick", "no full plan"), ("Top priority", "takes J"),
                                      ("Others yield", "or step aside"), ("Raise waiter", "priority")]),
        ("Time windows", "prioritized, real time", [("A books J", "8–11 s"), ("B searches", "free windows"),
                                                    ("J busy at 9 s", "B waits"), ("No clash", "real durations")])]
d.raw(f'<rect x="{1040-16}" y="40" width="{288+32}" height="488" fill="{TINT}"/>', "zones")
d.zones.append(d._eyebrow(1040 + 144, 28, "where the clash is solved", ACC, "middle"))
for i, (rn, rs, steps) in enumerate(rows):
    y = 56 + i * 120
    d.text(0, y + 40, rn, 30, INK, 600); d.text(0, y + 74, rs, 24, SOFT)
    for (a), (b) in zip(xs, xs[1:]):
        d.arrow([(a + 288, y + 48), (b, y + 48)])
    for x, (n, s) in zip(xs, steps):
        d.node(x, y, 288, 96, n, s, align="center", name_size=26)
d.save(out("keyideas", "mapf"))

# --- cbs (type: tree) ---
d = Diagram("ki-cbs", 1664, 432, "A conflict-based search tree",
            "The root plans A and B alone and finds a clash at J; each branch forbids one AGV from J at t=2, both cost 7, and the first is kept.")
p = [(739, 152), (739, 200), (360, 200), (360, 256)]; d.arrow(p); d.on(p, "option 1", seg=1)
p = [(925, 152), (925, 200), (1304, 200), (1304, 256)]; d.arrow(p); d.on(p, "option 2", seg=1)
d.node(552, 0, 560, 152, "Root: plan A and B alone", subs=["cost 6 (3 + 3)", ("clash: both at J at t=2", ACC)])
d.node(0, 256, 720, 176, "Constraint: A not at J, t=2", kind="focal",
       subs=["replan A only: A waits 1 step", "cost 7, no clash", ("solution", ACC)])
d.node(944, 256, 720, 176, "Constraint: B not at J, t=2",
       subs=["replan B only: B waits 1 step", "cost 7, no clash", "equally good; either works"])
d.save(out("keyideas", "cbs"))

# --- adg (type: swimlane-like dependency) ---
d = Diagram("ki-adg", 1664, 384, "An action dependency graph",
            "AGV A goes to n1, crosses J, leaves J and goes on; AGV B waits and may enter J only after A has left it.")
d.zone(0, 0, 1664, 120); d.zone(0, 264, 1664, 120)
d.text(24, 70, "AGV A", 30, INK, 600); d.text(24, 334, "AGV B", 30, INK, 600)
xs = [200, 588, 976, 1364]
for y in (24, 288):
    for a, b in zip(xs, xs[1:]):
        d.arrow([(a + 296, y + 36), (b, y + 36)])
p = [(1124, 96), (1124, 288)]; d.arrow(p, "accent"); d.on(p, "B enters J only after A has left it", color=ACC)
for x, n in zip(xs, ["go to n1", "cross J", "leave J", "go to n3"]):
    d.node(x, 24, 296, 72, n, align="center")
for x, n in zip(xs, ["go to m1", "wait", "enter J", "go to m3"]):
    d.node(x, 288, 296, 72, n, align="center")
d.save(out("keyideas", "adg"))
print("done")
