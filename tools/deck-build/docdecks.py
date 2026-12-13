"""Write the three doc-based decks (webgui, simplan, traffic) as slide sources for build.py."""
import json, os, shutil
SRC = "/home/user/src"
CSS = open(f"{SRC}/explainer/deck.css").read()

def deck(name, title, slides):
    d = f"{SRC}/{name}"
    os.makedirs(f"{d}/slides", exist_ok=True); os.makedirs(f"{d}/dia", exist_ok=True)
    open(f"{d}/deck.css", "w").write(CSS)
    meta = json.load(open(f"{SRC}/explainer/deck.json"))
    meta.update(title=title, cover="cover", order=[s[0] for s in slides], sections={})
    json.dump(meta, open(f"{d}/deck.json", "w"))
    for sid, cls, html in slides:
        c = f' class="{cls}"' if cls else ""
        open(f"{d}/slides/{sid}.html", "w").write(f'<section id="{sid}"{c}>\n{html.strip()}\n</section>\n')

def S(sid, eyebrow, title, body, notes, src, cls=""):
    return (sid, cls, f'<p class="eyebrow">{eyebrow}</p>\n<h2 class="title">{title}</h2>\n{body}\n'
            f'<div class="footer"><span>Source: {src}</span><span>1 / 1</span></div>\n<aside>{notes}</aside>')

def cover(eyebrow, display, lead, meta, notes):
    return ("cover", "cover", f'<div class="cover-bar"></div>\n<p class="eyebrow">{eyebrow}</p>\n<h1 class="display">{display}</h1>\n'
            f'<p class="lead">{lead}</p>\n<div class="spacer"></div>\n<p class="meta">{meta}</p>\n<aside>{notes}</aside>')

def items(cls, its):
    out = [f'<div class="{cls}">']
    for i, it in enumerate(its, 1):
        h, desc = it[0], it[1]
        kw = f'<p class="kw">{it[2]}</p>' if len(it) > 2 else ""
        out.append(f'<div class="item"><span class="num">{i}</span><h3>{h}</h3><p class="desc">{desc}</p>{kw}</div>')
    return "".join(out) + "</div>"

def plain_items(cls, its):
    out = [f'<div class="{cls}">']
    for it in its:
        kw = f'<p class="kw">{it[2]}</p>' if len(it) > 2 else ""
        out.append(f'<div class="item"><h3>{it[0]}</h3><p class="desc">{it[1]}</p>{kw}</div>')
    return "".join(out) + "</div>"

def table(head, rows, widths=None, style="", mono_first=False, hl=None):
    th = "".join(f'<th{(" style=%s" % chr(34) + "width:" + str(widths[i]) + "px" + chr(34)) if widths and widths[i] else ""}>{h}</th>' for i, h in enumerate(head))
    trs = []
    for r_i, r in enumerate(rows):
        tds = "".join(f'<td{" class=\"m\"" if (mono_first and i == 0) else (" class=\"s\"" if i == len(r) - 1 and len(r) > 2 else "")}>{c}</td>' for i, c in enumerate(r))
        trs.append(f'<tr{" class=\"hl\"" if hl is not None and r_i in hl else ""}>{tds}</tr>')
    st = f' style="{style}"' if style else ""
    return f'<table class="tt"{st}><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table>'

def rows(pairs, style=""):
    st = f' style="{style}"' if style else ""
    return f'<div class="rows"{st}>' + "".join(f'<div class="row"><span class="k">{k}</span><span class="v">{v}</span></div>' for k, v in pairs) + "</div>"

FIG = '<svg class="fig" style="margin-top:56px"></svg>'
def fig(caption, mt=56):
    return f'<svg class="fig" style="margin-top:{mt}px"></svg>\n<p class="kw" style="margin-top:24px">{caption}</p>'

# ============================================================ WEB GUI
W = "Web GUI Basics doc"
deck("webgui", "Web GUI Basics", [
 cover("Web GUI basics · AGV simulator", "How the simulator's web GUI works",
       "Client and server, HTTP and ports, the browser versus a runtime, and the tools that build the React app.",
       "Cylos · December 2026 · Based on the doc “Web GUI Basics”",
       "This deck is the slide version of the Web GUI Basics doc. The doc stays as the detailed reference; the slides give the picture in order: two programs, how they talk, where they listen, which tools build the page, and what happens when you open it."),
 S("split", "01 Client and server", "Two programs: the C# server thinks, the browser draws",
   fig("The server owns the simulation. The browser only shows it and sends buttons."),
   "Server: src/AgvSim.Server, a C# ASP.NET Core program. It owns the simulation, steps it on a clock, answers control requests and streams the state. Client: the web/ folder, a React + TypeScript app. It draws the grid, AGVs, routes and collisions, and sends Play, Pause, Step, speed and scenario changes. Neither can do the other's job: the browser cannot run the C# engine, and the server has no screen.", W),
 S("http", "02 How they talk", "They talk with HTTP requests that carry JSON",
   '<div class="cols2">'
   '<div><p class="label">Request: a method and a path</p><pre class="code">GET /api/state</pre>'
   '<p class="kw" style="margin-top:24px">GET reads something. POST asks the server to do something.</p></div>'
   '<div><p class="label">Response: a status and a JSON body</p><pre class="code">200 OK\n{ "tick": 42,\n  "agvs": [ ... ] }</pre>'
   '<p class="kw" style="margin-top:24px">JSON is plain text that both C# and TypeScript can read.</p></div></div>',
   "HTTP is the request-and-reply language of the web. Every request names a method (GET to read, POST to act) and a path. The reply has a status code (200 means OK) and a body. Here the body is JSON, a plain-text format for objects and lists. A set of such URLs is called a REST API.", W),
 S("url", "03 Addresses", "A URL has four parts",
   fig("Every API call in the project uses this shape; only the path changes."),
   "http is the protocol. localhost means this same computer. 5080 is the port, set in src/AgvSim.Server/Properties/launchSettings.json. /api/state is the path, mapped to code in Program.cs. Change the port in launchSettings.json and the browser must use the new number too.", W),
 S("ports", "04 Ports", "You open port 5173; Vite forwards /api to port 5080",
   fig("A port is a numbered door on one computer. Only one program can listen at each door."),
   "Port 5173 belongs to Vite, the dev server (set in web/vite.config.ts). This is the one you open in the browser. Port 5080 belongs to the C# server. Vite forwards every request that starts with /api to 5080, so the page only ever talks to one address. If you see “address already in use”, another program (often an old copy of the server) still holds that port: close it and start again.", W),
 S("runtime", "05 Browser versus runtime", "The browser is a sandbox; a runtime is not",
   table(["", "Browser", "Runtime (.NET, Node.js)"],
         [["Runs code", "JavaScript inside a page", "A program on your computer"],
          ["Reads your files", "Only through a file dialog", "Yes"],
          ["Listens on a port", "No", "Yes"],
          ["In AGV-FMS", "Runs the React GUI", ".NET runs the server; Node.js runs Vite"]],
         [420, 560, None], "margin-top:56px"),
   "The browser deliberately limits what page code can do, so a web page cannot read your disk or open a port. A runtime runs programs with normal computer access. That is why the server and Vite need a runtime, and the GUI needs a browser.", W),
 S("node", "06 Node.js", "Node.js is the browser's JavaScript engine, without the sandbox",
   items("cols3", [("V8 engine", "The same engine that runs JavaScript in Chrome, packaged as a program.", "node"),
                   ("No sandbox", "It can read files and open ports, like any program.", "fs, http"),
                   ("Runs the tools", "npm and Vite are JavaScript programs, so they need Node.js.", "npm, Vite")]),
   "Node.js lets JavaScript run outside a browser. In this project you never write Node.js code yourself: it only runs the build tools (npm and Vite). The app's own code runs in the browser.", W),
 S("tools", "07 The tool chain", "Four tools, four jobs",
   table(["Tool", "Job", "In AGV-FMS"],
         [["Node.js", "Runs JavaScript programs on your computer", "Runs npm and Vite"],
          ["npm", "Downloads packages", "npm install fills web/node_modules from npmjs.com"],
          ["Vite", "Dev server", "npm run dev: translates .tsx, serves 5173, reloads, forwards /api"],
          ["React", "Draws the page from data", "App.tsx and GridView.tsx turn a snapshot into an SVG grid"]],
         [260, 620, None], "margin-top:56px"),
   "Order of use: install Node.js once; npm install once per clone (and when packages change); npm run dev each time you work. React is a library, not a program: it is one of the packages npm downloads, and Vite serves the code that uses it.", W),
 S("build", "08 Develop and ship", "Develop with npm run dev, ship with npm run build",
   plain_items("cols2", [("npm run dev", "A live server on port 5173. Save a file and the page reloads at once.", "For daily work"),
                         ("npm run build", "Writes plain, optimized files to web/dist. No Vite needed to serve them.", "For a finished version")]),
   "During development Vite translates TypeScript on the fly. A build does the translation once and writes static files, which any web server (including the C# server) can hand out.", W),
 S("flow", "09 Opening the page", "Opening the page, step by step",
   fig("Red: the live stream. The server pushes every new snapshot; control replies carry no state.", 40),
   "1. Open the page: the browser loads the app from Vite on 5173. 2. Load setup: GET /api/options, /api/scenario and /api/map fill the menus and draw the grid. 3. Open the live stream: GET /api/stream with EventSource. The connection stays open and SimulationHost.cs writes a snapshot to it after every change. 4. Control: POST /api/play, /pause, /step, /speed/{n} and /reset. Their replies carry no state; the change shows up in the next snapshot on the stream.", W),
 S("clock", "10 Who keeps time", "The server keeps time; the browser only watches",
   items("cols3", [("Clock on the server", "SimulationHost.ExecuteAsync calls Simulation.Step() 1 to 60 times a second.", "SimulationHost.cs"),
                   ("Push, not poll", "After each step the server writes a snapshot to the open stream.", "Server-Sent Events"),
                   ("Draw on arrival", "React redraws the grid whenever a new snapshot arrives.", "EventSource, React state")]),
   "Keeping the clock on the server means the simulation speed does not depend on how fast the browser draws. Server-Sent Events are one-way, server to browser, which is all the GUI needs; buttons use ordinary POST requests.", W),
 S("glossary", "11 Glossary", "Words to know",
   rows([("HTTP", "The request-and-reply language of the web"),
         ("GET / POST", "Read something / ask the server to do something"),
         ("JSON", "Plain-text objects and lists"),
         ("REST API", "A set of URLs a program answers"),
         ("SSE", "Server-Sent Events: a stream the server keeps writing to"),
         ("EventSource", "The browser's built-in SSE reader"),
         ("Proxy", "A program that forwards requests (Vite forwards /api)"),
         ("Dev server", "Serves the app while you code and reloads on save")], "margin-top:48px"),
   "Each of these appears in the code: EventSource in the web app, SSE and REST in Program.cs, the proxy in vite.config.ts.", W),
])

# ============================================================ SIM PLAN
P = "Path-Planning Simulator: Plan doc"
deck("simplan", "Path-Planning Simulator: Plan", [
 cover("Plan · AGV path-planning simulator", "A test bench for AGV traffic algorithms",
       "What the simulator covers, how it is built, which algorithms come in which order, and how runs are measured.",
       "Cylos · December 2026 · Based on the doc “Path-Planning Simulator: Plan”",
       "Slide version of the simulator plan doc. The doc stays as the detailed reference, including the code sketch and the open-questions history."),
 S("scope", "01 Goal and scope", "Compare traffic algorithms on one grid, one small file each",
   plain_items("cols2", [("In scope", "A grid map with 10 to 20 AGVs and a steady task stream. Path planning and execution rules. An engine that checks collisions and deadlocks itself. Metrics, a batch runner and a web GUI."),
                         ("Out of scope for now", "Order assignment optimization: a fixed rule (oldest task to nearest idle AGV) keeps tasks flowing. Charging, VDA 5050 and the WMS interface.")]),
   "Each algorithm is one small, readable module, so its core idea can be studied and swapped on its own. The fixed assignment rule is a plug-in point for later optimization work.", P),
 S("arch", "02 Architecture", "The engine owns time and safety; algorithms only propose",
   fig("Red: the engine's own checks. A buggy planner shows up as a counted collision, not a hidden one."),
   "Each tick the engine hands the world state to three swappable slots, applies the approved moves, then checks the result itself. IPathPlanner: single-agent search (A*, space-time A*, SIPP). ITrafficPlanner: multi-agent coordination (Independent, Prioritized, Windowed, CBS, PIBT). IExecutor: run-time rules (plan follower, node reservation, ADG). The engine also decides when to replan: on a new task, every h ticks, or when an AGV falls behind. So the same planner can run once or windowed and repeated.", P),
 S("model", "03 Simulation model", "Start with textbook rules, add realism later",
   table(["Topic", "Version 1", "Later"],
         [["Map", "Warehouse grid, about 30 × 20 cells", "Benchmark maps, one-way lanes, graph roadmap"],
          ["Time", "Ticks: move, rotate 90° or wait = 1 tick", "Continuous time"],
          ["Vehicle", "One cell; rotation cost can be switched on", "Acceleration, multi-cell footprint"],
          ["Collisions", "Same cell or swap, checked every tick", "Swept area during moves and turns"],
          ["Tasks", "Seeded random stream with a priority field", "Real WMS patterns"],
          ["Delays", "Optional: pause with probability p", "Breakdowns, blocked cells"]],
         [280, 700, None], "margin-top:48px", hl=None),
   "Version 1 matches the standard setting of the multi-agent path-finding literature, so textbook algorithms map one to one onto the code. Assignment in v1: oldest task to nearest idle AGV; idle AGVs return to their own parking cell. Random delays matter: a perfect plan only shows its weakness when vehicles run late, which is what execution rules exist for. Every run takes a seed so results repeat exactly.", P),
 S("roadmap", "04 Algorithms roadmap", "Start from the industry baseline, add one idea at a time",
   fig("Red: the starting point, rolling node reservation as commonly used in industry."),
   "Stage 0: A*, shortest path ignoring others; shows collisions when nothing coordinates. Stage 1: rolling node reservation k nodes ahead (common industry baseline) plus a wait-for-graph deadlock detector; safe, but waits and jams in narrow aisles. Stage 2: space-time A* (waiting is a move) and prioritized planning with a reservation table; fast, can fail for low-priority AGVs. Stage 3: SIPP (search free time intervals, much faster), windowed RHCR-style planning (scales to a stream) and the ADG executor (keeps the planned passing order under delays). Stage 4: CBS (optimal, slow beyond a few AGVs) and PIBT (very fast, short-sighted).", P),
 S("mix", "05 Mix and match", "Any planner works with any executor",
   items("cols3", [("Baseline", "A* with rolling node reservation.", "Industry method"),
                   ("Planning ahead", "Prioritized planning with an ADG executor.", "Stage 2 + 3"),
                   ("Research pick", "Windowed planning with an ADG executor.", "Recommended stack")]),
   "Swapping is by name in the scenario file, for example \"planner\": \"Prioritized\", \"lowLevel\": \"Sipp\", \"executor\": \"Adg\". A small registry maps each name to its class, so adding an algorithm means one new file and one registry line. The research behind these picks is in the traffic-control layers doc.", P),
 S("metrics", "06 Metrics", "Throughput is the score; the rest explains it",
   table(["Metric", "Unit", "Why it matters"],
         [["Throughput", "tasks per 1,000 ticks", "Main objective"],
          ["Lead time, mean and p95", "ticks from creation to drop", "Do some tasks starve?"],
          ["Path stretch", "actual / shortest ticks", "Cost of detours and waiting"],
          ["Wait time", "ticks per AGV", "Where congestion happens"],
          ["Collisions", "count", "Must be 0"],
          ["Deadlocks", "count, ticks lost", "Weak spot of reservation-only"],
          ["Planning time", "ms per call", "Fast enough to replan live?"]],
         [440, 560, None], "margin-top:48px", hl=[0]),
   "Planning time is measured as mean and max per call; the target is live replanning every 1 to 5 seconds. Collisions must be zero for every combination that claims to be safe; the engine counts them independently of the algorithm.", P),
 S("experiments", "07 Experiments", "An experiment is one JSON file; results are one CSV row per run",
   '<div class="cols2 wide-left">'
   '<pre class="code">{\n  "map": "warehouse-30x20.map",\n  "agvCounts": [5, 10, 15, 20],\n  "combos": [ ... ],\n  "delayP": 0.05,\n  "ticks": 5000,\n  "seeds": 5\n}</pre>'
   '<div class="rows"><div class="row"><span class="k">Sweep</span><span class="v">AGV counts, combinations, delay</span></div>'
   '<div class="row"><span class="k">Repeat</span><span class="v">5 seeds per setting</span></div>'
   '<div class="row"><span class="k">Output</span><span class="v">CSV, then charts in the GUI</span></div></div></div>',
   "The batch runner (AgvSim.Cli) runs every combination for every AGV count and seed without the GUI, writes one CSV row per run, and the GUI's experiment page turns the CSV into comparison charts. The JSON on the slide is illustrative; field names will be fixed in milestone 5.", P),
 S("stack", "08 Tech stack", "C# engine, React GUI, one small API between them",
   table(["Part", "Choice"],
         [["Runtime", ".NET 10 (net10.0)"],
          ["Simulation core", "Plain C# libraries, no web dependency"],
          ["Back end", "ASP.NET Core minimal API + Server-Sent Events"],
          ["Front end", "React + TypeScript, Vite, grid drawn as SVG"],
          ["Charts and tests", "Hand-made SVG charts; xUnit"],
          ["Style", "Swiss minimal house style"]],
         [440, None], "margin-top:48px"),
   "The doc listed the .NET version as open (.NET 10 recommended, .NET 9 installed). Since then the project moved to .NET 10, which builds on Cylos's PC. The core has no web dependency, so the same code runs in the server, the batch runner and the tests. Front-end packages (react, react-dom, vite, @vitejs/plugin-react, typescript, React types) are each downloads, so each is listed and approved before installing.", P + "; project notes"),
 S("folders", "09 Folder layout", "One solution, one folder per job",
   '<pre class="code" style="margin-top:48px;font-size:26px">AGV-FMS/\n  src/AgvSim.Core/          <span class="c">map, agents, tasks, engine, metrics</span>\n  src/AgvSim.Algorithms/    <span class="c">PathPlanners/  TrafficPlanners/  Executors/</span>\n  src/AgvSim.Server/        <span class="c">REST API + live stream</span>\n  src/AgvSim.Cli/           <span class="c">headless batch runner</span>\n  web/                      <span class="c">React + TypeScript (Vite)</span>\n  tests/AgvSim.Tests/\n  maps/  scenarios/  docs/algorithms/</pre>',
   "maps/ holds MovingAI-style text maps; scenarios/ holds run and experiment JSON; docs/algorithms/ holds one short note per algorithm: idea, pseudocode, pros and cons. The solution file is AgvSim.slnx.", P),
 S("milestones", "10 Milestones", "Five milestones, each ending with a walkthrough",
   items("grid3x2", [("Skeleton", "Engine tick loop, collision checker, A*, GUI with play, pause, step."),
                     ("Baseline", "Task stream, rolling node reservation, deadlock detector, live metrics."),
                     ("Planning ahead", "Space-time A*, prioritized planning, plan follower, delays."),
                     ("Scaling to a stream", "SIPP, windowed replanning, ADG executor."),
                     ("Comparison", "CBS and PIBT, batch runner, comparison charts.")]),
   "Each milestone is written first, then walked through in the code together before the next one starts. Rotation, acceleration and larger footprints come after milestone 5, once the core ideas are clear.", P),
 S("decisions", "11 Decisions", "What is already decided",
   rows([("Code", "Private repo Cylos9/AGV-FMS"),
         ("GUI", "React with TypeScript"),
         ("Way of working", "Write each milestone, then walk through it together"),
         ("Baseline", "Reserve 3 nodes ahead; release a node when the AGV reaches the next"),
         ("Model v1", "Discrete ticks, one-cell AGVs"),
         (".NET", ".NET 10")], "margin-top:48px"),
   "The reservation depth (3) is a parameter, so the baseline can be tested with other values. The .NET line reflects the later move to .NET 10; the doc still lists it as open.", P + "; project notes"),
])

# ============================================================ TRAFFIC
T = "Traffic control layers doc"
deck("traffic", "AGV Traffic Control: Planning Layers", [
 cover("Research · AGV traffic control", "Planning layers and how to combine them",
       "Three layers of traffic control, what research and industry pair together, and the stack we recommend for our FMS.",
       "Cylos · December 2026 · Based on the doc “AGV Traffic Control: Planning Layers and How to Combine Them” (45 sources)",
       "Slide version of the traffic-control research doc. Numbers in the notes come from the doc's sources; the doc keeps the full source list and the evidence gaps."),
 S("layers", "01 The three layers", "Traffic control has three layers; the last one is never optional",
   fig("Red: execution rules, the only layer that keeps AGVs apart when timing slips."),
   "Layer 1, route planner: a full timed route for every vehicle. Layer 2, windowed planner: collision-free moves for the next few steps, repeated every few seconds. Layer 3, execution rules: whether each vehicle may enter the next node, edge or zone right now. The three-layer split is a working map used in the doc, not a standard taxonomy; the pieces themselves are standard.", T),
 S("route", "02 Layer 1", "Route planner: best routes, if vehicles keep time",
   plain_items("cols2", [("What it does", "Plans a complete, timed route for every AGV to its goal. Runs before a batch, on a new task, or on a timer.", "CBS, ECBS, PBS, prioritized, time windows"),
                         ("The catch", "Its guarantees hold only while AGVs keep their planned times. Full search tops out at a few hundred agents.", "“A small change in the schedule may destroy it”")]),
   "CBS finds the lowest-cost plan if one exists. ECBS/EECBS trade a bounded amount of quality for speed. PBS and plain prioritized planning route one vehicle at a time around routes already booked: fast, may miss solutions, but guaranteed in “valid infrastructures” where typical warehouse layouts qualify. Old industrial time-window routing is the same idea as prioritized planning. An Amazon Robotics study re-planned 50 robots in about 15 seconds.", T + " [1–5, 9, 14, 26]"),
 S("window", "03 Layer 2", "Windowed planner: plan a few steps, act, repeat",
   fig("Like model predictive control: resolve conflicts for w steps, execute h of them, then re-plan."),
   "RHCR is the standard form; WHCA* (2005) is an ancestor; PIBT is the extreme case with a one-step window. With 400 agents, a 5-step window lost only 1.56% throughput against an unlimited window and ran in 0.61 s instead of 1.83 s; the unlimited window failed above 700 agents while the 5-step window solved 1,000. Weak spot: short-sightedness, so congestion and deadlock beyond the window. Without parking surplus agents, WPPL lost 15.7–51.8% throughput on dense maps. PIBT-family planners won the League of Robot Runners; EPIBT plans 10,000 agents in under 100 ms, but that setting is an idealized grid with no safety layer.", T + " [6–12]"),
 S("execution", "04 Layer 3", "Execution rules: lock before entering, release after leaving",
   plain_items("cols2", [("Industry", "Zone control and segment reservation: one AGV per zone or segment, others wait.", "Kiva patent, Kollmorgen blockings, VDA 5050 base"),
                         ("Research", "Precedence graphs from a plan keep each cell's passing order and drop the timing.", "TPG, ADG")]) +
   '<div class="spacer"></div><p class="callout">Locks prevent collisions however late AGVs run. Deadlock-freedom needs good layout or a cycle check.</p>',
   "A precedence graph runs to completion without collisions exactly when it has no cycles and every delay is finite. Without disturbances, ADG execution cost almost nothing (347.99 s executed vs 347.38 s planned); one intruding obstacle added 5.6%. Letting the executor swap passing orders recovers waiting: BTPG cut unnecessary waits 8–20%, a switchable ADG cut completion time up to 25% in simulation. This layer is not a certified safety system; VDA 5050 says it is not a safety standard.", T + " [13–19, 26, 31, 36]"),
 S("compare", "05 Side by side", "Three layers, compared",
   table(["", "Route planner", "Windowed planner", "Execution rules"],
         [["Horizon", "To the goal", "w steps (5–20)", "Next few segments"],
          ["Runs", "Per batch or event", "Every few seconds", "On each progress report"],
          ["Safe when late?", "No", "No", "Yes"],
          ["Route quality", "Highest", "Within ~2–3%", "None on its own"],
          ["Compute", "High", "Low to moderate", "Very low"],
          ["Fails by", "Stale plans", "Short-sightedness", "Waiting chains"]],
         [330, 420, 440, None], "margin-top:48px"),
   "Route quality figures: a 5-step window within about 1.6–2.9% of full-route throughput. Rules-only control did about half the missions of a planner in one plant study. Deadlock-freedom for execution rules needs an acyclic order graph or a suitable layout.", T),
 S("research", "06 Research combinations", "Research pairs a planner with an executor",
   rows([("A · 1 + 3", "Route planner + precedence graph, for a fixed batch with reliable timing"),
         ("B · 1 + 3", "Periodic full re-plan while AGVs keep moving (50 robots, re-plan ~15 s)"),
         ("C · 2 + 3", "Windowed planner + ADG + fallback: today's research mainstream"),
         ("D · 2 only", "Benchmarks that assume perfect execution (LoRR)"),
         ("E · 3 only", "Rules and reservation alone; “no dominant strategy” for deadlocks")], "margin-top:48px"),
   "B: Hönig et al. with Amazon Robotics, zero collisions, station utilization 0.24 vs 0.09 for lockstep. C: a 50-robot physics simulation reached 0.305 jobs/s vs about 0.20 without windowing; LSMART (2026) simulates up to 2,000 robots through an ADG with PIBT fallback. D: LoRR added random delays and an execution track in 2026. Evidence gaps: physical tests use about 10 robots at most; no study compares pure reservation with windowed MAPF on the same map; no p95 lead times reported.", T + " [13–25]"),
 S("industry", "07 Industry combinations", "In industry, safety comes from locks; throughput from what sits on top",
   rows([("F", "Per-vehicle shortest path + rule-based locks (Kollmorgen: up to 120 vehicles)"),
         ("G", "Same locks + rolling-horizon fleet planner + deadlock check"),
         ("H", "Grid goods-to-person: central planning + server-granted reservations"),
         ("I", "Free-navigating robots: map rules + on-board planning")], "margin-top:48px") +
   '<div class="spacer"></div><p class="callout">G in one plant study: about 250 vs 130 missions with 6 AGVs, roughly 1.9 times as many.</p>',
   "F: rules are hand-defined at installation and redone after layout changes; vendor figures are claims. G: Pratissoli et al. 2024 compare their hierarchical horizon planner (100 s look-ahead, re-run every 10 s) against a company's rule-based software in one simulated plant; Kollmorgen's fleet-level mode needs no deadlock clusters but is capped at 20 vehicles; Bonetti et al. 2026 report up to 11% more throughput. H: Kiva/Amazon and Geek+ (vendor claims). I: OTTO, KUKA, MiR describe map rules but publish no reservation method.", T + " [26–42]"),
 S("vda", "08 Standards", "VDA 5050 releases a base; Open-RMF negotiates schedules",
   plain_items("cols2", [("VDA 5050", "The released base cannot be taken back; the horizon is a preview. So the master must reserve before it releases.", "v3.0 (2026) adds zones for free navigation"),
                         ("Open-RMF", "Mixed-vendor sites share predicted routes; a “judge” picks one proposal when routes conflict.", "No formal guarantees claimed")]),
   "VDA 5050 standardizes master-to-vehicle communication but leaves routing, priority, congestion and deadlock logic out. A vehicle must stop at the end of its base (the decision point) unless the base is extended, so base release is a look-ahead reservation layer. v3.0 zone types include BLOCKED, RELEASE, COORDINATED_REPLANNING, DIRECTED/BIDIRECTED, SPEED_LIMIT, PRIORITY and PENALTY; no shipping product was verified to implement them yet. Open-RMF is unnecessary unless other vendors' fleets share the floor.", T + " [36–39]"),
 S("guide", "09 Decision guide", "Which combination fits which situation",
   table(["Situation", "Use"],
         [["Up to ~20 AGVs, sparse, stable layout", "Rules + reservation (F), or periodic planner (B)"],
          ["Dense layout with dead ends", "Planner on reservation with a cycle check (G)"],
          ["About 20–100 AGVs on a roadmap", "Windowed planner + reservation executor (C, G)"],
          ["Hundreds to thousands on a grid", "PIBT family, guidance weights, LNS (H)"],
          ["Continuous order stream", "Windowed planner, re-plan every few seconds (C)"],
          ["Frequent delays, people nearby", "Reservation + switchable passing orders"]],
         [760, None], "margin-top:48px", hl=[4]),
   "Where rows disagree, the stricter safety need wins. Further rows in the doc: narrow two-way corridors (horizon covering the longest single-lane drive, one-way lanes, cycle check); free navigation (VDA 5050 v3.0 zones); known batch (route planner + TPG/ADG); reliable timing (k-robust planning + ADG); mixed vendors (VDA 5050 or Open-RMF); compute budget (tight: prioritized or PIBT; generous: windowed PBS or ECBS + LNS).", T),
 S("stack", "10 Recommendation", "Our stack: a windowed planner feeding a reservation executor",
   fig("Red: the two core pieces. The executor keeps safety independent of timing, so planners can be swapped freely.", 40),
   "Five parts: (1) task assignment scoring travel time, a congestion penalty and order age; (2) a central RHCR-style windowed planner, prioritized + SIPP or windowed PBS, window 10–20 steps or the longest single-lane stretch, re-plan every 1–5 s and on events within a hard time budget; (3) a reservation executor granting node and edge locks in the plan's passing order (ADG style), freeing a lock only on confirmed exit; (4) a deadlock detector with recovery; (5) one-way lanes or guidance weights in dense areas. Why: windowed planning matches full-route throughput for a stream at a fraction of compute; 100 vehicles rules out optimal full-route planners; planning above locks beat rules alone in two studies. This stack is proposed, not yet confirmed.", T),
 S("stages", "11 Build order", "Build the safety floor first, then add planning",
   items("cols3", [("Safety floor", "Shortest paths, lock 2–3 nodes ahead, one-way lanes, cycle check, random delays.", "Measure: throughput, p50/p95 lead time, deadlocks"),
                   ("Windowed planner", "Plans become passing orders for the same executor, with a PIBT fallback.", "Measure: gain over stage 1, planner p99 time"),
                   ("Roadmap, 100 AGVs", "Horizon covers corridors; model turning and acceleration.", "Measure: throughput vs fleet size")]),
   "Stage 1 uses greedy nearest-task assignment and a simple recovery where the lowest-priority vehicle backs off. In stage 2, if the planner overruns its budget, keep executing the last valid plan; cap re-assignments to avoid thrashing; sweep window length and re-plan period. Stage 3 adds switchable passing orders at chosen spots, parking of surplus vehicles and a VDA 5050-style base/horizon interface. Modeling rotation cut execution time 27–33% in one study, so turn and acceleration time belong in the planner early.", T),
 S("risks", "12 Risks", "Main risks and how we handle them",
   table(["Risk", "Mitigation"],
         [["Short windows can deadlock", "Deadlock detector; horizons as long as corridors"],
          ["Planning 100 AGVs may overrun the budget", "Anytime solver with a fallback"],
          ["Wrong motion model adds waiting at locks", "Model turning and acceleration"],
          ["Lock released on timeout, not on exit", "Release only on confirmed exit"],
          ["Too many AGVs lower throughput", "Find the saturation point; park the rest"]],
         [800, None], "margin-top:48px"),
   "Also: grid-tuned methods may struggle in narrow roadmap corridors, so re-test after moving to the roadmap. The literature has no p95 data and no head-to-head test of reservation against windowed planning, so our own measurements will be the main evidence.", T),
])
print("ok")
