"""Diagrams for the simulation clock control deck (Swiss profile, slide scale)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dd import *
OUT = pathlib.Path(__file__).parent.parent / "clock" / "dia"
OUT.mkdir(parents=True, exist_ok=True)
only = sys.argv[1:]
def want(k): return not only or k in only


def lifelines(d, xs, y0, y1):
    for x in xs:
        d.line([(x, y0), (x, y1)], color=SOFT, sw=3, dash="8,8")


def heads(d, items, y=0, w=300, h=90):
    for x, name, kind in items:
        d.node(x - w / 2, y, w, h, name, align="center", kind=kind)


# 1. Big picture: one time master
if want("bigpic"):
    d = Diagram("bigpic", 1664, 620, "AgvEmu owns sim time; everyone else follows its CLOCK message",
                "AgvEmu holds the sim clock and the physics loop. Every 20 ms of sim time it sends a CLOCK datagram to the FMS, to each AGV control program and to the SimRelay. The FMS and the AGV control programs still exchange their normal UDP messages; the relay records everything to an MCAP file. A control API on HTTP 5090 lets a person pause, step or change speed.")
    d.zone(0, 0, 540, 620, "AgvEmu.exe (time master)")
    # CLOCK fan-out
    for yc in (110, 300, 490):
        d.arrow([(500, 300), (580, 300), (580, yc), (800, yc)], kind="accent")
    d.on([(580, 110), (800, 110)], "CLOCK", color=ACC)
    # FMS <-> AGV normal traffic
    a = [(1130, 160), (1130, 250)]; d.arrow(a, start=True); d.on(a, "orders, status")
    a = [(1130, 350), (1130, 440)]; d.arrow(a); d.on(a, "all UDP goes via relay")
    d.node(24, 60, 476, 150, "Sim clock", subs=["simTimeNs, stepIndex, runId", "state: running or paused"], kind="focal")
    d.node(24, 240, 476, 120, "Physics loop", "one step = 20 ms of sim time")
    d.node(24, 390, 476, 100, "Control API", "HTTP :5090")
    d.text(24, 540, "pause, resume, step,", 24, SOFT)
    d.text(24, 572, "rate, run to time, reset", 24, SOFT)
    d.node(800, 60, 660, 100, "FMS.exe", "SimTimeProvider follows CLOCK")
    d.node(800, 250, 660, 100, "AGV control (C++)", "SimClock follows CLOCK")
    d.node(800, 440, 660, 100, "SimRelay", "records UDP + CLOCK to MCAP", kind="store")
    d.text(1490, 104, "reads time", 24, SOFT)
    d.text(1490, 294, "reads time", 24, SOFT)
    d.text(1490, 484, "stamps time", 24, SOFT)
    d.save(OUT / "bigpic.svg")

# 2. Three time models side by side
if want("modes"):
    d = Diagram("modes", 1664, 600, "Real time, scaled and lockstep: how sim time moves against wall time",
                "Three rows over the same wall-clock axis. Real time: one 20 ms step every 20 ms of wall time. Scaled 4x: four steps in the same 20 ms, paced by sleeping. Lockstep: a step starts only when every process has sent DONE; step lengths in wall time vary with the work.")
    x0, x1 = 300, 1640
    rows = [(60, "Real time 1x"), (230, "Scaled 4x"), (400, "Lockstep")]
    for y, name in rows:
        d.text(0, y + 52, name, 28, INK, 600)
    # real time: steps of 160 px
    for i in range(8):
        x = x0 + i * 165
        d.node(x, 60, 155, 80, f"step {i+1}", align="center", name_size=24)
    for i in range(32):
        x = x0 + i * 41.25
        if i < 32:
            d.raw(f'<rect x="{x:.1f}" y="230" width="35" height="80" rx="6" fill="{PAPER2}" stroke="{INK}" stroke-width="2"/>')
    d.text(x0, 175, "each step takes 20 ms of wall time", 24, SOFT)
    d.text(x0, 345, "4 steps per 20 ms of wall time, paced by short sleeps", 24, SOFT)
    widths = [120, 260, 90, 180, 140, 300, 110]
    x = x0
    for i, w in enumerate(widths):
        d.node(x, 400, w - 10, 80, f"{i+1}", align="center", name_size=24, kind="focal" if i == 1 else "backend")
        x += w
    d.text(x0, 515, "a step ends when all DONE acks arrive", 24, SOFT)
    d.line([(x0, 570), (x1, 570)], color=INK, sw=3)
    d.text(x1, 560, "wall time", 24, SOFT, anchor="end")
    d.save(OUT / "modes.svg")

# 3. CLOCK message layout
if want("clockmsg"):
    d = Diagram("clockmsg", 1664, 420, "The CLOCK datagram: normal 16-byte header, then 24 bytes of time",
                "Header (16 bytes, type = CLOCK), then body fields: simTimeNs (8 bytes), stepIndex (4), runId (4), state (1), mode (1), rateMilli (2), stepNs (4).")
    d.node(0, 70, 300, 130, "header", "16 B, type CLOCK", align="center", kind="store", name_size=28)
    fields = [("simTimeNs", "u64", 330, True), ("stepIndex", "u32", 210, False), ("runId", "u32", 180, False),
              ("state", "u8", 130, False), ("mode", "u8", 130, False), ("rateMilli", "u16", 190, False), ("stepNs", "u32", 194, False)]
    x = 300; off = 0
    for n, t, w, hot in fields:
        d.node(x, 70, w, 130, n, t, align="center", mono_sub=True, kind="focal" if hot else "backend", name_size=26)
        d.text(x + 4, 50, str(off), 22, SOFT, family=MONO)
        off += {"u64": 8, "u32": 4, "u16": 2, "u8": 1}[t]
        x += w
    d.text(x - 4, 50, str(off), 22, SOFT, family=MONO, anchor="end")
    d.line([(304, 236), (1660, 236)], color=INK, sw=3)
    d.text(982, 280, "body: byte offsets on top, little-endian", 26, INK, 600, anchor="middle")
    d.text(0, 350, "simTimeNs is the truth: absolute sim time since the run started, 0 = not started yet.", 24, MUTED)
    d.text(0, 390, "Because each CLOCK carries absolute time, a lost datagram costs one step of resolution and nothing adds up.", 24, MUTED)
    d.save(OUT / "clockmsg.svg")

# 4. Normal run timeline (scaled or real time)
if want("timeline"):
    d = Diagram("timeline", 1664, 700, "Normal run: one CLOCK per step, timers fire when sim time passes them",
                "AgvEmu sends CLOCK t=0, 20, 40 ... 100 ms to the FMS and the AGV. The AGV's 100 ms status timer fires when it receives CLOCK t=100 and sends Status stamped timeMs=100. The FMS restarts its comm-lost timer when the status arrives.")
    X = {"emu": 260, "fms": 830, "agv": 1400}
    lifelines(d, X.values(), 90, 690)
    heads(d, [(X["emu"], "AgvEmu", "focal"), (X["fms"], "FMS", "backend"), (X["agv"], "AGV control", "backend")])
    ys = [150, 230, 310, 390, 470, 550]
    for i, y in enumerate(ys):
        t = i * 20
        hot = (t == 100)
        a = [(X["emu"], y), (X["agv"] - 4, y)]
        d.arrow(a, kind="accent" if hot else "default", width=3 if not hot else None)
        d.on([(X["emu"], y), (X["fms"], y)], f"CLOCK t={t} ms", color=ACC if hot else MUTED)
        d.raw(f'<circle cx="{X["fms"]}" cy="{y}" r="7" fill="{ACC if hot else MUTED}"/>')
        d.text(X["emu"] - 20, y + 8, f"step {i}", 22, SOFT, anchor="end")
    a = [(X["agv"], 630), (X["fms"] + 4, 630)]; d.arrow(a); d.on(a, "Status, timeMs=100")
    d.text(X["agv"] + 20, 558, "status timer due", 22, INK, 600)
    d.text(X["agv"] + 20, 586, "at 100: fires now", 22, INK, 600)
    d.text(X["fms"] - 20, 680, "comm-lost timer restarts (1 s of sim time)", 22, SOFT, anchor="end")
    d.save(OUT / "timeline.svg")

# 5. Pause and resume timeline
if want("pause"):
    d = Diagram("pause", 1664, 640, "Pause: no CLOCK, no time passes, no timeout fires",
                "AgvEmu sends CLOCK t=200 with state running, then CLOCK t=220 with state paused and stops sending. Wall time passes for 30 s but sim time stays 220 ms in every process, so the FMS comm-lost timer and the AGV watchdog do not fire. On resume, CLOCK t=240 continues.")
    X = {"emu": 260, "fms": 830, "agv": 1400}
    lifelines(d, X.values(), 90, 270)
    lifelines(d, X.values(), 510, 630)
    heads(d, [(X["emu"], "AgvEmu", "focal"), (X["fms"], "FMS", "backend"), (X["agv"], "AGV control", "backend")])
    for y, lab, k in ((150, "CLOCK t=200 running", "default"), (230, "CLOCK t=220 paused", "accent")):
        d.arrow([(X["emu"], y), (X["agv"] - 4, y)], kind=k, width=3 if k == "default" else None)
        d.on([(X["emu"], y), (X["fms"], y)], lab, color=ACC if k == "accent" else MUTED)
        d.raw(f'<circle cx="{X["fms"]}" cy="{y}" r="7" fill="{ACC if k == "accent" else MUTED}"/>')
    d.raw(f'<rect x="40" y="280" width="1600" height="220" rx="12" fill="{TINT}"/>')
    d.text(80, 330, "paused: 30 s of wall time", 28, ACC, 600)
    d.text(80, 370, "sim time stays 220 ms everywhere", 24, INK)
    d.text(80, 405, "no timer is due, nothing times out", 24, INK)
    d.text(X["fms"], 450, "FMS comm-lost: waiting", 22, SOFT, anchor="middle")
    d.text(X["agv"], 450, "AGV watchdog: waiting", 22, SOFT, anchor="middle")
    y = 560
    d.arrow([(X["emu"], y), (X["agv"] - 4, y)], width=3)
    d.on([(X["emu"], y), (X["fms"], y)], "CLOCK t=240 running")
    d.raw(f'<circle cx="{X["fms"]}" cy="{y}" r="7" fill="{MUTED}"/>')
    d.text(X["emu"] - 20, 568, "resume", 22, INK, 600, anchor="end")
    d.text(X["emu"] - 20, 238, "pause", 22, ACC, 600, anchor="end")
    d.save(OUT / "pause.svg")

# 6. Lockstep timeline
if want("lockstep"):
    d = Diagram("lockstep", 1664, 720, "Lockstep: the next step waits for every DONE",
                "AgvEmu sends CLOCK step 7. The FMS and the AGV run all work due by then and each answers DONE 7. Only when both DONE messages are in does AgvEmu run physics and send CLOCK step 8. A slow AGV simply delays step 8.")
    X = {"emu": 260, "fms": 830, "agv": 1400}
    lifelines(d, X.values(), 90, 630)
    heads(d, [(X["emu"], "AgvEmu", "focal"), (X["fms"], "FMS", "backend"), (X["agv"], "AGV control", "backend")])
    y = 150
    d.arrow([(X["emu"], y), (X["agv"] - 4, y)], width=3)
    d.on([(X["emu"], y), (X["fms"], y)], "CLOCK step 7, t=140")
    d.raw(f'<circle cx="{X["fms"]}" cy="{y}" r="7" fill="{MUTED}"/>')
    d.raw(f'<rect x="{X["fms"]-14}" y="175" width="28" height="70" fill="{PAPER2}" stroke="{INK}" stroke-width="2"/>')
    d.raw(f'<rect x="{X["agv"]-14}" y="175" width="28" height="200" fill="{PAPER2}" stroke="{INK}" stroke-width="2"/>')
    d.text(X["fms"] + 30, 220, "work due by 140", 22, SOFT)
    d.text(X["agv"] - 30, 280, "work due by 140", 22, SOFT, anchor="end")
    d.text(X["agv"] - 30, 308, "(slower)", 22, SOFT, anchor="end")
    a = [(X["fms"], 280), (X["emu"] + 4, 280)]; d.arrow(a); d.on(a, "DONE 7")
    a = [(X["agv"], 420), (X["emu"] + 4, 420)]; d.arrow(a); d.on([(X["agv"], 420), (X["fms"], 420)], "DONE 7")
    d.raw(f'<rect x="{X["emu"]-14}" y="440" width="28" height="80" fill="{PAPER2}" stroke="{INK}" stroke-width="2"/>')
    d.text(X["emu"] - 30, 470, "all DONE in:", 22, INK, 600, anchor="end")
    d.text(X["emu"] - 30, 498, "physics step", 22, INK, 600, anchor="end")
    y = 580
    d.arrow([(X["emu"], y), (X["agv"] - 4, y)], kind="accent")
    d.on([(X["emu"], y), (X["fms"], y)], "CLOCK step 8, t=160", color=ACC)
    d.raw(f'<circle cx="{X["fms"]}" cy="{y}" r="7" fill="{ACC}"/>')
    d.text(X["emu"] - 30, 300, "waiting", 22, SOFT, anchor="end")
    d.text(0, 690, "Pause = do not send step 8. Single step = send exactly one. Faster = no sleep between steps.", 24, INK, 600)
    d.save(OUT / "lockstep.svg")

# 7. Start and reset
if want("startup"):
    d = Diagram("startup", 1664, 600, "Start and reset: wait for the first CLOCK, drop messages from an old run",
                "At start every process reads sim time 0 and blocks until the first CLOCK arrives. A reset sends CLOCK with a new runId and t=0; receivers that see a new runId reset their timers and drop any message still carrying the old runId.")
    a = [(360, 140), (580, 140)]; d.arrow(a); d.on(a, "first CLOCK")
    a = [(940, 140), (1160, 140)]; d.arrow(a, kind="accent"); d.on(a, "reset", color=ACC)
    d.node(0, 60, 360, 170, "Waiting", subs=["sim time = 0", "means not started", "timers do not run"], kind="optional")
    d.node(580, 60, 360, 170, "Running, run 1", subs=["time from CLOCK", "timers fire on CLOCK"])
    d.node(1160, 60, 480, 170, "Running, run 2", subs=["CLOCK runId=2, t=0", "timers cleared", "run 1 messages dropped"], kind="focal")
    d.text(0, 330, "Why runId", 28, INK, 600)
    d.text(0, 372, "After a reset, sim time goes back to 0. A late datagram from run 1 can carry timeMs=5000", 24, MUTED)
    d.text(0, 408, "and look like the future. The runId lets every receiver throw it away.", 24, MUTED)
    d.text(0, 480, "Simplest policy for unchanged code", 28, INK, 600)
    d.text(0, 522, "Restart the FMS and the AGV programs on reset, so no code ever sees time go backwards.", 24, MUTED)
    d.save(OUT / "startup.svg")

# 8. C++ seam
if want("cppseam"):
    d = Diagram("cppseam", 1664, 660, "The C++ control code talks to one clock interface; the build picks real or sim",
                "Control code calls IClock for now, sleep_until and wait_until. os_time_real.cpp implements it with steady_clock and normal waits for the real AGV. os_time_sim.cpp implements it with SimClock, which a receiver thread updates from CLOCK datagrams and which wakes sleepers when sim time passes their deadline.")
    a = [(820, 170), (820, 250)]; d.arrow(a); d.on(a, "calls")
    a = [(820, 350), (820, 420), (420, 420), (420, 480)]; d.arrow(a); d.on(a, "real build", seg=1, at=330)
    a = [(820, 350), (820, 420), (1240, 420), (1240, 480)]; d.arrow(a, kind="accent"); d.on(a, "sim build", seg=1, at=1310, color=ACC)
    d.node(320, 40, 1000, 130, "AGV control code (unchanged logic)", subs=["control loop, watchdog, timeouts, status timer"])
    d.node(520, 250, 600, 100, "IClock", "now_ns, sleep_until, wait_until", kind="focal", mono_sub=True)
    d.node(120, 480, 600, 150, "os_time_real.cpp", subs=["steady_clock", "normal sleeps and waits"])
    d.node(940, 480, 600, 150, "os_time_sim.cpp", subs=["SimClock: simNow + condition variable", "receiver thread reads CLOCK"])
    d.save(OUT / "cppseam.svg")

# 9. C# provider
if want("csprovider"):
    d = Diagram("csprovider", 1664, 560, "In the FMS, one SimTimeProvider feeds every timer",
                "The UDP receiver gets a CLOCK datagram and calls SimTimeProvider.OnClock with the sim time. OnClock stores the time and fires every timer in its queue whose due time has passed. Task.Delay, PeriodicTimer and CancellationTokenSource created with the provider all sit in that queue, as does the comm-lost check.")
    a = [(320, 120), (560, 120)]; d.arrow(a); d.on(a, "OnClock(t)")
    a = [(1100, 120), (1200, 120)]; d.arrow(a)
    d.node(0, 50, 320, 140, "UDP receiver", subs=["CLOCK datagram", "on the clock port"])
    d.node(560, 50, 540, 140, "SimTimeProvider", subs=["GetTimestamp = sim time", "fires due timers in order"], kind="focal")
    d.node(1200, 50, 440, 140, "Timer queue", subs=["sorted by due sim time"], kind="store")
    for i, (n, s) in enumerate([("Task.Delay", "(ts, provider)"), ("PeriodicTimer", "(ts, provider)"),
                                ("CancellationTokenSource", "(ts, provider)"), ("Comm-lost check", "1 s of sim time")]):
        x = i * 424
        d.node(x, 330, 392, 130, n, s, mono_sub=(i < 3), kind="backend")
        d.line([(x + 196, 330), (x + 196, 280)], color=SOFT, sw=3)
    d.line([(196, 280), (1468, 280)], color=SOFT, sw=3)
    d.line([(1420, 280), (1420, 190)], color=SOFT, sw=3)
    d.text(0, 530, "All of them are built on provider.CreateTimer, so they follow sim time without further work.", 24, INK, 600)
    d.save(OUT / "csprovider.svg")

# 10. Recording relay
if want("relay"):
    d = Diagram("relay", 1664, 600, "SimRelay sits in the middle, forwards every datagram and records it with sim time",
                "The FMS and the AGV control programs send to the SimRelay instead of to each other. The relay forwards each datagram, stamps it with the current sim time from CLOCK and a sequence number, and writes it to an MCAP file together with CLOCK messages, control commands, seeds and config.")
    a = [(300, 150), (560, 150)]; d.arrow(a, start=True); d.on(a, "UDP")
    a = [(1100, 150), (1360, 150)]; d.arrow(a, start=True); d.on(a, "UDP")
    a = [(830, 260), (830, 360)]; d.arrow(a); d.on(a, "write")
    a = [(830, 560), (830, 480)]
    d.node(0, 90, 300, 120, "FMS.exe", kind="backend")
    d.node(1360, 90, 304, 120, "AGV control", kind="backend")
    d.node(560, 60, 540, 200, "SimRelay", subs=["forward each datagram", "stamp: sim time + seq", "replay: inject recorded"], kind="focal")
    d.node(560, 360, 540, 160, "run.mcap", subs=["UDP, CLOCK, control commands", "seeds, config, versions"], kind="store", mono_sub=False)
    d.text(1160, 400, "log_time = sim time", 24, SOFT, family=MONO)
    d.text(1160, 440, "publish_time = sender timeMs", 24, SOFT, family=MONO)
    d.save(OUT / "relay.svg")

# 11. Playback vs re-simulation
if want("replay"):
    d = Diagram("replay", 1664, 560, "Playback redraws a recording; re-simulation runs the programs again",
                "Left: playback reads run.mcap and draws it in a viewer; no other program runs, and speed, step and seek are instant. Right: re-simulation restarts AgvEmu, the FMS and the AGV programs in lockstep, feeds only recorded external inputs, and compares new traffic with the recording to find the first step that differs.")
    d.zone(0, 0, 780, 560, "Playback")
    d.zone(860, 0, 804, 560, "Re-simulation")
    a = [(390, 190), (390, 290)]; d.arrow(a); d.on(a, "read")
    d.node(40, 70, 700, 120, "run.mcap", "the recording", kind="store")
    d.node(40, 290, 700, 130, "Viewer", subs=["speed, step, seek: instant", "no other program runs"])
    d.text(40, 500, "Needs: nothing. Shows what happened.", 24, INK, 600)
    a = [(1262, 190), (1262, 270)]; d.arrow(a); d.on(a, "inputs only")
    d.node(900, 70, 724, 120, "run.mcap", "orders, faults, seeds", kind="store")
    d.node(900, 270, 724, 150, "AgvEmu + FMS + AGV", subs=["lockstep, from t = 0", "compare with recording"], kind="focal")
    d.text(900, 500, "Needs: determinism. Finds the bug again.", 24, INK, 600)
    d.save(OUT / "replay.svg")

# 12. Staged path
if want("stages"):
    d = Diagram("stages", 1664, 360, "Four stages, each useful on its own",
                "Stage 0: real time plus recording. Stage 1: CLOCK message and clock seams, giving pause and scaled speed. Stage 2: DONE acks and lockstep, giving single step and maximum speed. Stage 3: seeds, ordered delivery and per-step hashes, giving re-simulation.")
    names = [("0  Record", ["1x only", "SimRelay + MCAP", "playback"]),
             ("1  Clock", ["CLOCK + seams", "pause, 0.1x to 10x", "timeouts on sim time"]),
             ("2  Lockstep", ["DONE acks", "single step", "as fast as possible"]),
             ("3  Re-sim", ["seeds, ordered relay", "per-step hashes", "reproduce bugs"])]
    for i, (n, subs) in enumerate(names):
        x = i * 424
        d.node(x, 60, 360, 220, n, subs=subs, kind="focal" if i == 1 else "backend")
        if i < 3:
            d.arrow([(x + 360, 170), (x + 424, 170)])
    d.text(0, 340, "Stage 1 is the big step: every wall-clock call in both programs must go through the seam.", 24, INK, 600)
    d.save(OUT / "stages.svg")
