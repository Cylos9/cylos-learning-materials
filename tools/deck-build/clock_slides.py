"""Slides for the simulation clock control deck.
The link to the research doc defaults to the repo-relative design.html; set DOC_URL to override it."""
import pathlib, html, json, os
ROOT = pathlib.Path(__file__).parent.parent / "clock"
D = ROOT / "slides"; D.mkdir(parents=True, exist_ok=True)
S = {}
DOC = os.environ.get("DOC_URL", "design.html")
EMU = os.environ.get("EMU_URL", "../70-agv-emulator/deck.html")
N = 26
def F(src): return f'<div class="footer"><span>Source: {src}</span><span>1 / {N}</span></div>'
def C(code, cls="code sm"): return f'<pre class="{cls}">' + html.escape(code.strip("\n")) + '</pre>'
def items(cls, its):
    return f'<div class="{cls}">' + "".join(
        f'<div class="item"><h3>{h}</h3><p class="desc">{t}</p><p class="kw">{k}</p></div>' for h, t, k in its) + '</div>'
def stack(its):
    return '<div class="stack">' + "".join(f'<div class="item"><h3>{h}</h3><p class="desc">{t}</p></div>' for h, t in its) + '</div>'
def table(head, rows, style="", hl=()):
    out = f'<table class="tt"{style} data-compact="1"><tbody><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>"
    for i, r in enumerate(rows):
        cls = ' class="hl"' if i in hl else ""
        out += f'<tr{cls}>' + "".join(
            f'<td class="m">{c[1:]}</td>' if c.startswith("`") else f'<td class="s">{c[1:]}</td>' if c.startswith("~") else f"<td>{c}</td>"
            for c in r) + "</tr>"
    return out + "</tbody></table>"
FH = {"bigpic": 600, "modes": 590, "timeline": 600, "pause": 600, "lockstep": 600, "startup": 590, "cppseam": 600, "relay": 590, "replay": 560, "clockmsg": 430, "csprovider": 560}
def fig(sid, eyebrow, title, src, note, mt=36):
    h = FH.get(sid)
    st = f"margin-top:{mt}px" + (f";height:{h}px;width:auto;align-self:flex-start" if h else "")
    S[sid] = f'<section>\n<p class="eyebrow">{eyebrow}</p>\n<h2 class="title">{title}</h2>\n<svg style="{st}"></svg>\n{F(src)}\n<aside>{note.strip()}</aside>\n</section>'
def slide(sid, eyebrow, title, body, src, note):
    S[sid] = f'<section>\n<p class="eyebrow">{eyebrow}</p>\n<h2 class="title">{title}</h2>\n{body}\n{F(src)}\n<aside>{note.strip()}</aside>\n</section>'

S["cover"] = f'''<section class="cover">
<div class="cover-bar"></div>
<p class="eyebrow">Learning · AGV fleet management</p>
<h1 class="display">One clock for a simulation split into programs</h1>
<p class="lead">How to pause, step, speed up, record and replay a simulation where the FMS, the real AGV control software and the emulator are separate programs talking UDP.</p>
<div class="spacer"></div>
<p class="meta">Cylos · December 2026 · Press N for detailed notes on every slide</p>
<aside>## What this deck is for
The AGV emulator design splits the system into separate programs: the FMS (C#), the AGV control software (C++, the real code, reused unchanged) and AgvEmu, which simulates only how the vehicle's state changes when the control software drives it. They talk UDP like real vehicles. That keeps each piece independent, but it raises one question: **whose clock is the simulation running on?** If you want to pause, slow down, speed up, step one tick at a time, record a run and play it back, all three programs must agree on the time.

This deck is the illustrated version of the research doc "Simulation clock control for a multi-process AGV simulator" ({DOC}). The doc has the full tables and every source. The deck explains the ideas with pictures, including the messages that keep the clock in step, and the notes explain each keyword in plain words.

## How the deck is organized
- **Slides 2 to 6**: the problem and how practitioners solve it: one owner of time, three ways to move time forward.
- **Slides 7 to 14**: the CLOCK message and the message timelines: a normal run, pause, speed, lockstep, the control commands, start and reset.
- **Slides 15 to 19**: how each program follows the clock: a clock seam in the C++ code and a custom TimeProvider in the C# FMS.
- **Slides 20 to 22**: recording, playback, re-simulation and determinism.
- **Slides 23 to 26**: how others test fleets, a staged plan, open questions and sources.

## A word on status
Everything here that is specific to our system (message fields, ports, stages) is a proposal for discussion, not a decision. The parts about other tools (ROS 2, Gazebo, CARLA, FMI, SIL Kit, .NET, C++) come from their documentation, listed on the last slide.</aside>
</section>'''

slide("problem", "The problem", "Three programs, three clocks, one simulation",
 items("cols3", [
  ("FMS (C#)", "Timeouts, resends, status checks. Reads the Windows clock today.", "comm-lost 1 s · resend 200 ms"),
  ("AGV control (C++)", "The real vehicle code, unchanged. Its own control loop, watchdog and status timer.", "status 100 ms · watchdog 2 s"),
  ("AgvEmu", "Moves the simulated vehicles in physics steps.", "one step = 20 ms")]) +
 '\n<div class="spacer"></div>\n<p class="callout">If AgvEmu pauses but the FMS keeps counting real seconds, every AGV looks lost after 1 s. The programs must share one notion of time.</p>',
 "research doc, The setup",
 """## The idea in plain words
Each program has timers: the FMS waits 1 s before it declares an AGV lost, the AGV control code sends a status every 100 ms and stops itself if it hears nothing for 2 s, and the emulator moves the world in 20 ms steps. Today each of them asks Windows for the time. That is fine at normal speed. It breaks the moment you want to control time: pause the emulator and the FMS still counts real seconds, so after 1 s it thinks every vehicle has vanished. Speed up only the emulator and the AGV control code still waits 100 real ms between status messages, so vehicles look slow and sluggish to the FMS.

So the goal is simple to state: one simulated time, and every program reads it instead of the PC clock.

## Key words on this slide
- **Wall time (wall-clock time)**: real time, as a clock on the wall would show. In code: `DateTime.UtcNow`, `Stopwatch`, `std::chrono::steady_clock`.
- **Sim time (simulated time)**: the time inside the simulation. It can stop, run slower or faster than wall time, or jump back to 0 on a reset.
- **Timeout**: "if nothing happens within X, do Y". A timeout is a time value, so it must be measured on the same clock as everything else.
- **Watchdog**: a timeout on the vehicle side: if the FMS goes quiet for 2 s, stop the vehicle for safety.
- **Physics step**: one update of the simulated world: move every vehicle forward by 20 ms of motion.

## Nearest C++ idea
A game loop with a fixed time step. If one part of the game used real time and another used game time, pausing the game would still let enemies move.""")

slide("onemaster", "How others do it", "Every framework gives time to exactly one owner",
 table(["Framework", "Who owns time", "How others follow", "Pause and step"], [
  ["ROS 2", "one <code>/clock</code> publisher", "~nodes with <code>use_sim_time</code> read the last <code>/clock</code>", "~stop publishing"],
  ["Gazebo", "the simulation server", "~<code>/clock</code> and <code>/stats</code> topics", "~WorldControl: pause, step, multi_step"],
  ["CARLA (sync mode)", "the one client that ticks", "~<code>world.tick()</code>, <code>wait_for_tick()</code>", "~stop ticking, tick once"],
  ["FMI co-simulation", "the master algorithm", "~<code>fmi3DoStep</code> per model", "~stop calling, call once"],
  ["HLA", "the RTI", "~Time Advance Request, then Grant", "~withhold grants"],
  ["Vector SIL Kit", "shared, step by step", "~step handler, <code>Now()</code>", "~Paused state for all"]], ' style="margin-top:48px"'),
 "ROS 2 design; gz-msgs; CARLA docs; FMI 3.0.1; Fujimoto HLA slides; Vector SIL Kit docs",
 """## The idea in plain words
Every serious simulation tool that spans several programs solves the clock problem the same way: exactly one place decides what time it is, and everyone else asks that place. They differ only in details: does the owner push time out (ROS 2 publishes a message), or do the others ask for permission to move forward (HLA)?

## Key words on this slide
- **ROS 2 `/clock` and `use_sim_time`**: ROS 2 is a robot software framework. When a node (a ROS program) sets the parameter `use_sim_time` to true, its clock stops reading the PC and instead takes the last value published on the `/clock` topic. Only one program may publish `/clock`. Before the first message, time reads 0, meaning "not started". Between messages, time does **not** move forward on its own.
- **Gazebo**: a robot simulator. Its server owns time and offers a `WorldControl` request with fields like `pause`, `step`, `multi_step` and `run_to_sim_time`. That is a good template for our control commands (slide 13).
- **CARLA synchronous mode**: a driving simulator. In synchronous mode the simulator waits until one chosen client calls `world.tick()`, then advances by a fixed step (`fixed_delta_seconds`). CARLA warns that only one client should tick.
- **FMI co-simulation**: a standard for connecting simulation models from different tools. A "master algorithm" calls `fmi3DoStep(currentTime, stepSize)` on each model, so the master owns time.
- **HLA (IEEE 1516)**: a standard for linking large simulations (often military or aviation). Each program asks "may I advance to time T?" (Time Advance Request), and the central runtime (the RTI) answers with a Time Advance Grant when it is safe.
- **Vector SIL Kit**: an open-source library for connecting automotive software-in-the-loop parts. Its virtual time only advances when every participant has finished its current step. No single owner; the rule itself keeps everyone in step.

## Why this matters for us
We have three programs and one of them, AgvEmu, already owns the physics. So the simple central-owner pattern (CARLA, FMI) fits best: AgvEmu owns time.""")

fig("bigpic", "The proposal", "AgvEmu owns sim time; the others follow CLOCK",
 "research doc, Recommended architecture",
 """## The idea in plain words
AgvEmu already runs the physics in 20 ms steps, so it is the natural owner of time. After each step it sends one small UDP datagram, the **CLOCK** message, to every other program: the FMS, each AGV control program and the recording relay. Each of them sets its clock to the time in that message. Nobody else moves time forward.

A person controls the simulation through AgvEmu's control API (HTTP on port 5090): pause, resume, step, change speed, run to a given time, reset. Because every other program only follows CLOCK, a pause or speed change in AgvEmu reaches all of them automatically.

## What is on the picture
- **Sim clock** (red): the current sim time in nanoseconds, the step counter, a run id and the state (running or paused).
- **Physics loop**: moves every simulated vehicle by one step, then sends CLOCK.
- **Control API**: the buttons: pause, step, speed and so on.
- **FMS.exe**: follows CLOCK through a custom `TimeProvider` (slide 17).
- **AGV control (C++)**: follows CLOCK through a small clock layer called `SimClock` (slide 15).
- **SimRelay**: forwards all UDP traffic between the FMS and the AGVs and records it, stamped with sim time (slide 20).

## Key words on this slide
- **Time master**: the one program that decides what time it is.
- **Fan-out**: one sender, many receivers. AgvEmu sends the same CLOCK to each program.
- **Datagram**: one UDP packet. One CLOCK message fits in one datagram.

## Nearest C++ idea
A single global "frame counter" in a game engine, which every subsystem reads instead of calling the OS clock.""")

fig("modes", "Three ways to move time", "Real time, scaled and lockstep",
 "research doc, Time models", """## The idea in plain words
Once one program owns time, it still has to decide **how fast** to move it. There are three common choices, shown against real (wall) time:
- **Real time (1x)**: one 20 ms step every 20 ms of real time. The simulation runs at normal speed. This is what you need when real hardware is in the loop.
- **Scaled (k times)**: the owner sleeps for 20/k ms between steps. At 4x it does four steps in 20 ms of real time. At 0.5x it does one step every 40 ms. Speed is set by how long the owner sleeps.
- **Lockstep**: the owner sends a step, then waits until every program says "done", then sends the next step. A step can take 2 ms or 200 ms of real time, depending on how much work there is. Sim time still moves exactly 20 ms per step.

A fourth mode, **free-running**, means every program runs as fast as it can with no shared pacing. CARLA calls this asynchronous mode. Results then depend on how busy the PC is, so it is not useful for us.

## Key words on this slide
- **Pacing**: deciding when the next step starts in real time.
- **DONE ack**: a short reply each program sends when it has finished all work for the current step (slide 12).
- **Deterministic**: the same inputs give the same results every time. Only lockstep can give this, because nothing depends on how fast the PC happens to be.

## Nearest C++ idea
Real time and scaled are like a game loop with `sleep_until(next_frame)`. Lockstep is like a turn-based game: the next turn starts only after every player has moved.""")

slide("modestable", "Choosing a mode", "Each mode is good for different work",
 table(["Mode", "AgvEmu loop", "Deterministic", "Single step", "Best for"], [
  ["Real time", "~step every 20 ms of wall time", "no", "no", "demos, operator screens, later hardware tests"],
  ["Scaled (k)", "~step every 20/k ms of wall time", "no", "no", "watching long scenarios faster or slower"],
  ["Lockstep", "~step when every DONE has arrived", "mostly", "yes", "tests, debugging, replay, maximum speed"]], ' style="margin-top:72px"', hl=(2,)) +
 '\n<div class="spacer"></div>\n<p class="callout">Scaled mode is lockstep without the DONE replies. Build the scaled loop first; lockstep adds one message.</p>',
 "research doc, Time models; Recommended architecture",
 """## The idea in plain words
You will want more than one mode. When you show the system to someone, or click around in the UI, real time or a modest speed-up feels natural. When you hunt a bug or run a regression test, you want lockstep: you can stop at any step, step one at a time, and run as fast as the PC allows without anything falling behind.

## Why "mostly" deterministic
Lockstep removes the biggest source of randomness (timing), but the unchanged C++ code may still use several threads whose order varies from run to run. Slide 22 lists the remaining sources and the fixes.

## Key words on this slide
- **Scaled (k)**: k is the speed factor. k = 2 is twice as fast, k = 0.5 half speed.
- **Maximum speed**: in lockstep there is no sleep between steps. If all three programs finish a step's work in 2 ms, the simulation runs at 10x; if they need 40 ms, it runs at 0.5x. Sim time stays exact either way.
- **Operator screens**: the FMS display UI. A person watching expects things to move at a believable speed.

## Why scaled first
The scaled loop is simple: step, send CLOCK, sleep 20/k ms. Lockstep is the same loop plus "wait for all DONE before the next step". So once the CLOCK message and the clock layers exist (stage 1, slide 24), lockstep is a small addition on the AgvEmu side. The harder part of lockstep is on the AGV side: knowing when the control code is done (slide 12).""")

fig("clockmsg", "The CLOCK message", "One small datagram carries the whole clock",
 "research doc, The clock message", """## The idea in plain words
CLOCK uses the same 16-byte header as every other message in the AgvEmu protocol (magic, version, type, agvId, seq, timeMs, length), with a new type value. After the header come 24 bytes:
- **simTimeNs** (red, 8 bytes): the sim time in nanoseconds since the run started. This is the one value that matters. 0 means "not started yet".
- **stepIndex** (4 bytes): the physics step counter. Lockstep DONE replies quote it.
- **runId** (4 bytes): changes on every reset, so a receiver can throw away messages from an old run (slide 14).
- **state** (1 byte): running, paused or stopping.
- **mode** (1 byte): real time, scaled or lockstep.
- **rateMilli** (2 bytes): the speed factor times 1000, for display only. Receivers never use it to compute time.
- **stepNs** (4 bytes): the step size, 20,000,000 ns, so receivers know what one step means.

## Why absolute time
Each CLOCK carries the full time, not "20 ms more than last time". If a datagram is lost, the next one still carries the right time. The receiver's clock is a little coarse for one step, and then correct again. Nothing accumulates.

## Key words on this slide
- **u64, u32, u16, u8**: unsigned integers of 64, 32, 16 and 8 bits. In C# `ulong`, `uint`, `ushort`, `byte`. In C++ `uint64_t` and friends.
- **Little-endian**: the lowest byte first, as on x86 PCs. Same as the rest of the protocol. In C# write it with `BinaryPrimitives.WriteUInt64LittleEndian`.
- **Nanoseconds**: 64 bits of nanoseconds last about 584 years, so there is no wrap problem. The header's 32-bit `timeMs` wraps after about 49.7 days; that is why the u64 in CLOCK is the source of truth.""")

slide("rules", "Rules for receivers", "Six rules for every program that follows CLOCK",
 '<div class="grid3x2">' + "".join(
  f'<div class="item"><span class="num">{n}</span><h3>{h}</h3><p class="desc">{t}</p></div>' for n, h, t in [
  ("1", "Jump, don't guess", "Set the clock to simTimeNs. Never move it forward between CLOCK messages."),
  ("2", "0 means not started", "Block until the first CLOCK arrives. No timer runs before it."),
  ("3", "Check the runId", "A new runId means reset: clear timers, drop old-run messages."),
  ("4", "Stamp with sim time", "Put sim time in the header timeMs of every message you send."),
  ("5", "Use a clock port", "Receive CLOCK on its own port, so the AGV protocol parser stays untouched."),
  ("6", "Wall time only for health", "One wall-clock check: no CLOCK for 5 s means the simulator died.")]) + '</div>',
 "ROS 2 design; research doc, The clock message",
 """## The idea in plain words
The CLOCK message is only useful if every program treats it the same way. These rules copy what ROS 2 does with `/clock`, plus two details for our UDP setup.

## Rule by rule
- **1. Jump, don't guess**: when CLOCK says 140 ms, the program's time is 140 ms, until the next CLOCK. It does not add the real time that has passed since. This is called **no extrapolation**, and it is what makes pause free: if no CLOCK arrives, time simply does not move. ROS 2 works the same way.
- **2. 0 means not started**: at start-up nobody knows the time yet. ROS 2 treats time 0 as "uninitialized". Our programs should wait for the first CLOCK before they start any timer, otherwise a 100 ms timer could fire immediately or never.
- **3. Check the runId**: after a reset, time goes back to 0. A datagram from the old run that arrives late would look like it came from the future. The run id lets the receiver drop it.
- **4. Stamp with sim time**: the header has a `timeMs` field. In simulation it must carry sim time, so logs and recordings from all programs line up on one time axis.
- **5. Use a clock port**: the AGV control code already parses the AGV protocol on its own port. Sending CLOCK to a separate port means that parser never sees a message type it doesn't know. Only the new clock layer listens there.
- **6. Wall time only for health**: one thing still needs real time: noticing that AgvEmu has crashed. If no CLOCK arrives for, say, 5 real seconds, show an error. This check must never trigger a vehicle action, only a warning.

## Nearest C++ idea
A shared `std::atomic<int64_t> sim_now` that a receiver thread writes and every other thread reads, plus a condition variable to wake sleepers (slide 15).""")

fig("timeline", "Message timeline: a normal run", "Normal run: one CLOCK per step",
 "research doc, The clock message; Recommended architecture", """## The idea in plain words
This is the message flow during a normal run, real time or scaled. Read it top to bottom.
- AgvEmu runs physics step 0 and sends **CLOCK t=0**. The FMS (dot on its line) and the AGV control program both receive it.
- Every 20 ms of sim time, another CLOCK: t=20, 40, 60, 80.
- At **t=100** (red), the AGV control program's status timer is due. It was set to fire at 100 ms. The CLOCK message is what makes it fire: the clock layer sees that sim time has reached 100 and wakes the waiting thread.
- The AGV sends **Status** with `timeMs=100` in the header.
- The FMS receives the status and restarts its comm-lost timer: 1 s of **sim** time from now.

In scaled mode at 4x, the same picture happens four times faster in real time. In real time mode, exactly as drawn: 20 real ms between CLOCK messages.

## Key words on this slide
- **Lifeline**: the dashed vertical line under each program. Time runs downwards.
- **Dot on the FMS line**: CLOCK is one datagram per receiver; the arrow passes through the FMS to show both receive the same time.
- **Due**: a timer is due when sim time is at or past its deadline.
- **Comm-lost timer**: the FMS's "this AGV has gone quiet" timer. On sim time it counts 1 s of simulated time, which may be 0.25 s real at 4x or forever while paused.

## Why the clock rate matters
A timer can only fire when a CLOCK arrives, so the CLOCK rate is the resolution of every timer. Gazebo classic publishes its clock at only 10 Hz by default; a 100 Hz timer under it fires in bursts of about ten. We send CLOCK every 20 ms step, which is finer than our fastest timer (100 ms).""")

fig("pause", "Message timeline: pause", "Pause: no CLOCK, so no time passes",
 "research doc, Pause, step, speed up, slow down, stop", """## The idea in plain words
Pausing is almost free with this design.
- AgvEmu sends CLOCK t=200, state running.
- A person presses pause. AgvEmu sends one more CLOCK, **t=220, state paused** (red), so the receivers can show "paused" on screen, and then sends nothing.
- For 30 real seconds nothing arrives. Every program's sim time stays at 220 ms. No timer is due, so the FMS does not declare anyone lost and the AGV watchdog does not stop anything.
- On resume, CLOCK t=240 arrives and everything continues as if no time had passed.

## The pitfall: anything still on wall time
Pause only pauses code that reads the sim clock. In ROS 2, anything that uses system or steady time keeps running during a pause and can time out. For us that means: the FMS comm-lost timer and the AGV 2 s watchdog **must** be on sim time. If even one of them still reads the PC clock, a pause longer than 1 s marks every vehicle as lost.

## Key words on this slide
- **State paused**: a field in CLOCK (slide 7), for display. Receivers do not need it to pause; the missing CLOCK messages do that.
- **Resume**: AgvEmu starts stepping again from where it stopped.

## Try it (later)
Start a run, pause for a minute, resume, and check the FMS log: there must be no comm-lost event during the pause. Then deliberately leave one timer on `Task.Delay(1000)` without a provider and watch it fire during the pause. That is the bug class to grep for (slide 18).""")

slide("speed", "Speed up and slow down", "Speed comes from AgvEmu alone",
 '<div class="cols2" style="margin-top:64px"><div><p class="label">How it works</p>' + stack([
  ("Scaled", "AgvEmu sleeps 20/k ms between steps. 4x: 5 ms. 0.5x: 40 ms."),
  ("Lockstep", "No sleep at all, or a sleep to cap the speed. Each step waits for DONE."),
  ("Others follow", "The FMS and AGV code never know the speed. They just see CLOCK arrive faster.")]) +
 '</div><div><p class="label">Pitfalls</p>' + stack([
  ("Speeding up one program", "If only AgvEmu or only the FMS scales, the programs disagree on how long 1 s is."),
  ("Windows timer resolution", "At 10x a step is 2 ms of wall time. Short sleeps on Windows are coarse and get worse when a window is minimized."),
  ("Falling behind", "If a step takes longer than its slot, scaled mode slips. Lockstep cannot slip.")]) + '</div></div>',
 "research doc, Pause, step, speed up; MS Learn timeBeginPeriod; openTCS user's guide",
 """## The idea in plain words
Speed is a setting in one place only: AgvEmu's loop. In scaled mode it sleeps a shorter or longer time between steps. The FMS and the AGV control code don't have a speed setting at all. They just receive CLOCK messages more often or less often, and their timers fire accordingly. That is why all three always agree.

## Pitfalls in detail
- **Speeding up only one program**: openTCS, an open-source fleet manager, has a "simulation time factor" that speeds up only its virtual vehicles while the fleet manager kernel stays on wall time. That works there because its vehicles are pure simulation. Ours run real control code. If AgvEmu ran at 4x but the AGV code still waited 100 real ms between status messages, the FMS would see vehicles that report four times too rarely. The earlier AgvEmu design proposed a self-scaled `TimeProvider` in the FMS; this deck replaces that idea with "follow CLOCK".
- **Windows timer resolution**: Windows wakes sleeping threads on a timer tick, about 15.6 ms by default. A program can ask for finer ticks with `timeBeginPeriod(1)`. Since Windows 10 version 2004 that request only affects the program that makes it, and on Windows 11 a program whose window is minimized or hidden is not guaranteed the finer resolution. So at 10x (2 ms per step), a minimized AgvEmu could quietly run slower than asked. Lockstep avoids the problem because it does not depend on short sleeps.
- **Falling behind**: if 20 vehicles of physics plus sending take longer than 5 ms, a 4x scaled run cannot keep up. The ns-3 network simulator offers two choices for this: catch up (BestEffort) or stop with an error (HardLimit). For us, simply showing the real achieved speed is enough.

## Key words on this slide
- **k**: the speed factor.
- **Cap the speed**: in lockstep you may still want "no faster than 2x" so a person can watch. Then AgvEmu sleeps if a step finished early.""")

fig("lockstep", "Message timeline: lockstep", "Lockstep: the next step waits for every DONE",
 "research doc, Modes; FMI 3.0.1; Vector SIL Kit docs", """## The idea in plain words
In lockstep each program answers every CLOCK with a **DONE** message once it has finished all work due by that time.
- AgvEmu sends **CLOCK step 7, t=140**.
- The FMS runs everything due by 140 ms (timers, message handling) and sends **DONE 7**.
- The AGV control code needs longer (the tall box), then sends **DONE 7**. Meanwhile AgvEmu just waits.
- Only when both DONE 7 messages are in does AgvEmu run the physics step and send **CLOCK step 8, t=160** (red).

Nothing can fall behind, because time doesn't advance until everyone has caught up. Pause, single step and speed become trivial:
- **Pause**: don't send step 8.
- **Single step**: send exactly one step, then stop.
- **Faster**: no sleep between steps; run as fast as the slowest program allows.

## Key words on this slide
- **DONE(stepIndex)**: a tiny message: "I have finished everything up to step 7". Quoting the step index lets AgvEmu ignore a stale or duplicate DONE.
- **Conservative synchronization**: the textbook name for "never move ahead until it is safe". FMI masters, HLA time grants and SIL Kit all work this way.
- **Lost DONE**: UDP can lose it. AgvEmu can resend CLOCK step 7 after a short wall-clock wait, and receivers answer again with DONE 7. Same idea as the command resend in the emulator deck.

## The hard part
How does the unchanged AGV control code know it is "done"? Proposal: the clock layer counts the control threads that are sleeping until a later sim time. When all of them are, the step's work is finished, and the layer sends DONE. A thread blocked forever in a socket receive would hide from this count, so receives need a timeout through the clock layer too. This is the main risk of stage 2 (slide 24).""")

slide("controls", "Control commands", "Gazebo-style buttons on AgvEmu's control API",
 table(["Command", "What AgvEmu does", "What receivers see"], [
  ["`POST /pause", "~send one CLOCK with state paused, then stop stepping", "~time stops"],
  ["`POST /resume", "~start stepping again", "~CLOCK continues"],
  ["`POST /step?n=5", "~run exactly 5 steps, then pause", "~5 CLOCK messages"],
  ["`POST /runTo?t=60s", "~run until sim time 60 s, then pause", "~CLOCK up to 60 s"],
  ["`POST /rate?k=4", "~sleep 20/k ms between steps", "~CLOCK arrives 4x as often"],
  ["`POST /mode?m=lockstep", "~wait for DONE before each step", "~must send DONE"],
  ["`POST /reset?seed=7", "~new runId, time back to 0, new random seed", "~reset rules (slide 14)"]], ' style="margin-top:64px"') +
 '\n<div class="spacer"></div>\n<p class="callout">Every command is something the time master does. No client ever moves time itself.</p>',
 "gz-msgs world_control.proto; research doc, Time master",
 """## The idea in plain words
AgvEmu already has a small HTTP control API on port 5090 (for faults and ground truth, in the emulator design). The clock controls go there too. Their names copy Gazebo's `WorldControl` message, which has fields `pause`, `step`, `multi_step`, `run_to_sim_time`, `reset` and `seed`.

## Command by command
- **pause / resume**: stop and restart the stepping loop.
- **step?n=5**: step a fixed number of times, then pause. With n=1 this is single-step debugging: one 20 ms step at a time while you look at the FMS state.
- **runTo?t=60s**: run until a given sim time and pause there. Useful to jump straight to the moment just before a known problem.
- **rate?k=4**: set the speed factor for scaled mode, or the speed cap for lockstep.
- **mode?m=lockstep**: switch between real time, scaled and lockstep.
- **reset?seed=7**: start a new run from time 0 with a given random seed, so the scenario (order times, random faults) can be repeated exactly.

## Key words on this slide
- **HTTP POST**: a request that changes something on the server. A simple web page or `curl` can send it.
- **Seed**: the starting number of a random number generator. The same seed gives the same "random" sequence, which is what makes runs repeatable.

## Try it (later)
`curl -X POST http://127.0.0.1:5090/pause` from a terminal, then `curl -X POST "http://127.0.0.1:5090/step?n=1"` a few times while watching the FMS log.""")

fig("startup", "Start and reset", "Wait for the first CLOCK, drop old runs",
 "ROS 2 design; research doc, The clock message", """## The idea in plain words
Two moments need care: the very start and a reset.
- **Start**: each program begins in **Waiting**. Its sim time is 0, which means "not started". It starts no timers yet. When the first CLOCK arrives, it moves to **Running** and its timers start counting from that time.
- **Reset** (red): AgvEmu starts a new run. It sends CLOCK with a new `runId` and t=0. Receivers clear their timers. Any message that still carries the old run id (for example a late status from before the reset) is dropped.

## Why time going backwards is dangerous
Code often computes "time since last status = now − last". After a reset, now is suddenly smaller than last, so the result is negative. Unchanged code may not expect that: a negative elapsed time might be treated as a huge positive number, or a timer may never fire. ROS 2 deliberately does not promise that time always increases, and offers "time jump" callbacks so code can react.

## The simple policy
For code you do not want to change, the safest reset is a restart: stop the FMS and the AGV programs and start them again with the new run. Then no code ever sees time go backwards. A small launcher script can do this. Reset-without-restart can come later, once the code handles it.

## Key words on this slide
- **runId**: a number that changes with every reset (slide 7).
- **Time jump**: any sudden change of sim time that is not a normal step: a reset, or a seek during replay.""")

fig("cppseam", "C++ control code", "One clock interface; the build picks real or sim",
 "research doc, Clock injection; Recommended architecture", """## The idea in plain words
The AGV control code is reused unchanged, but somewhere it asks the operating system for the time and sleeps until the next cycle. Those few places are the **seam**: a thin layer that the rest of the code calls instead of the OS. In the real vehicle the seam calls the OS as before. In simulation it follows CLOCK.

- **IClock** (red): the interface. Three functions: `now_ns()`, `sleep_until(t)` and `wait_until(lock, cv, t, pred)`.
- **os_time_real.cpp**: the real implementation: `std::chrono::steady_clock` and the normal sleeps and waits. Used on the vehicle.
- **os_time_sim.cpp**: the sim implementation, `SimClock`. It keeps `simNow`, updated by a small receiver thread that reads CLOCK datagrams on the clock port. Each update wakes any thread whose deadline has passed.

The build chooses which `.cpp` file to link. The control logic is compiled once and does not change.

## Key words on this slide
- **Seam**: a place where you can change behaviour without editing the code around it. Here: a link-time seam, chosen by which source file goes into the build.
- **Clock injection**: code receives its clock from outside instead of calling the OS directly. Same idea as `TimeProvider` in C# (slide 17).
- **Link time**: the step where the compiled object files are combined into the executable. Two builds, two `.cpp` files, same headers.

## Why not a hook instead?
On Linux, a tool called libfaketime can trick an unchanged program into seeing a shifted or scaled clock. It does not run on Windows. On Windows, Microsoft Detours can patch functions such as `QueryPerformanceCounter` and `Sleep` in a running program. That can shift or scale time, but making every wait follow a **paused** clock means re-implementing each kind of wait. If you can rebuild the code, the seam is simpler and safer.""")

slide("cpptrap", "C++ trap", "A custom clock type is not enough",
 '<div class="cols2 wide-left" style="margin-top:56px"><div><p class="label">Looks right, waits in wall time</p>' +
 C("""
auto t = sim_clock::now() + 100ms;
std::this_thread::sleep_until(t);
// converted to system_clock:
// sleeps 100 REAL ms
""") + '<p class="label" style="margin-top:28px">What to do instead</p>' +
 C("""
void SimClock::sleep_until(int64_t t) {
  std::unique_lock lk(m_);
  cv_.wait(lk, [&]{ return simNow_ >= t; });
}
// on each CLOCK: set simNow_, notify_all()
""") + '</div><div>' + stack([
  ("The library converts", "Real implementations turn a custom-clock deadline into a system_clock wait."),
  ("Own every wait", "The seam must own sleeps and timed waits, not only now()."),
  ("Asio has a hook", "basic_waitable_timer accepts a custom clock and wait traits.")]) + '</div></div>',
 "cppreference condition_variable::wait_until; Asio time_t_timer example",
 """## The idea in plain words
In C++ it is easy to write your own clock type for `std::chrono`: a struct with `rep`, `period`, `duration`, `time_point`, `is_steady` and a static `now()`. So it is tempting to think "make `now()` return sim time and I'm done". You are not.

cppreference explains that real standard library implementations of `condition_variable::wait_until` convert a deadline on a custom clock into a `system_clock` deadline and then wait in the operating system. The wait follows the system clock, not yours. `std::this_thread::sleep_until` behaves the same way. So with a paused simulation, the thread still wakes up after 100 real milliseconds.

## The fix
The seam must **own** the waiting, not only the reading. `SimClock::sleep_until` waits on its own condition variable until `simNow_` reaches the deadline. The receiver thread updates `simNow_` on every CLOCK and calls `notify_all()`. A paused simulation sends no CLOCK, so the thread keeps sleeping, which is exactly what we want. The `stopping_` flag lets the program shut down cleanly.

## Asio
If the control code uses Asio (or Boost.Asio) timers, there is a cleaner hook: `asio::basic_waitable_timer<Clock, WaitTraits>` takes a custom clock, and `WaitTraits::to_wait_duration` tells Asio how long to really sleep before it checks the custom clock again. The Asio examples include one (`time_t_timer`) that shows the pattern.

## Key words on this slide
- **condition_variable**: a C++ object a thread can sleep on until another thread notifies it.
- **Predicate (`pred`)**: the condition re-checked on every wake-up, which also protects against spurious wake-ups.
- **notify_all**: wake every thread sleeping on that condition variable; each re-checks its own deadline.

## Try it (later)
Write a ten-line test: a thread sleeps until sim time 100 ms; feed CLOCK values 0, 50, 100 from the test; check that it wakes only after 100.""")

fig("csprovider", "C# FMS", "One SimTimeProvider feeds every FMS timer",
 "MS Learn TimeProvider; research doc, Recommended architecture", """## The idea in plain words
.NET 8 and later have a built-in clock abstraction: `System.TimeProvider`. It is an abstract class, the C# version of a C++ base class with virtual functions. Code that takes a `TimeProvider` instead of calling `DateTime.UtcNow` can be given any clock.

In the FMS we write one subclass, `SimTimeProvider`:
- The **UDP receiver** gets a CLOCK datagram on the clock port and calls `OnClock(t)`.
- **SimTimeProvider** (red) stores t. Its `GetTimestamp()` and `GetUtcNow()` both come from t, so they always agree. Then it fires every timer whose due time has passed, in order.
- The **timer queue** holds all timers, sorted by due sim time.
- `Task.Delay(ts, provider)`, `new PeriodicTimer(ts, provider)` and `new CancellationTokenSource(ts, provider)` all create their timers through the provider's `CreateTimer`, so they all end up in this queue and follow sim time automatically. The comm-lost check is one more timer, or a `GetElapsedTime()` comparison.

Register it once with dependency injection as the app's `TimeProvider`; the real build registers `TimeProvider.System` instead.

## Key words on this slide
- **TimeProvider**: abstract class with `GetUtcNow()`, `GetTimestamp()`, `GetElapsedTime()`, `TimestampFrequency` and `CreateTimer()`, which returns an `ITimer`.
- **ITimer**: a timer object you can `Change` or `Dispose`.
- **Priority queue**: a collection that always gives you the smallest item first; here, the timer due soonest. .NET has `PriorityQueue<TElement, TPriority>`.
- **FakeTimeProvider**: Microsoft's test clock (package `Microsoft.Extensions.TimeProvider.Testing`) with `Advance()` and `SetUtcNow()`. Good for a first prototype: call `Advance` from the CLOCK handler. It was built for tests, so serialize calls to it and run timer callbacks off the UDP thread.

## Nearest C++ idea
An abstract `IClock` passed by reference into every class that needs time, plus a timer wheel driven by `OnClock`.""")

slide("csreplace", "C# trap", "These .NET calls ignore TimeProvider",
 table(["Ignores sim time", "Replace with"], [
  ["`Thread.Sleep(ms), Task.Delay(ms)", "`Task.Delay(ts, provider, ct)"],
  ["`System.Timers.Timer, new Threading.Timer", "`provider.CreateTimer(...) or PeriodicTimer(ts, provider)"],
  ["`DateTime.UtcNow, Stopwatch, Environment.TickCount64", "`provider.GetUtcNow(), GetTimestamp(), GetElapsedTime()"],
  ["`new CancellationTokenSource(ts), CancelAfter(ts)", "`new CancellationTokenSource(ts, provider)"],
  ["`Socket.ReceiveTimeout, Socket.Poll(µs)", "`ReceiveAsync(ct) with a provider-based token"],
  ["`SemaphoreSlim.Wait(timeout), WaitOne(timeout)", "`async waits with a provider-based token"]], ' style="margin-top:64px"') +
 '\n<div class="spacer"></div>\n<p class="callout">One leftover call brings real waiting back. Microsoft\'s own advice: avoid mixing real and fake time.</p>',
 "MS Learn TimeProvider overview and testing guide; research doc, Clock injection",
 """## The idea in plain words
`TimeProvider` only works for code that uses it. Many common .NET calls have no overload that takes a provider, so they always use real time. Microsoft does not publish a list; this table is worked out from which overloads exist. Before the FMS runs on sim time, search the code for the left column and replace each with the right column.

## Row by row
- **Thread.Sleep / Task.Delay(ms)**: the classic. `Task.Delay` has an overload with a `TimeProvider`; `Thread.Sleep` has none, so avoid it entirely.
- **Timers**: `System.Timers.Timer` and `System.Threading.Timer` run on real time. Use `provider.CreateTimer` or `PeriodicTimer(period, provider)`.
- **Reading the time**: `DateTime.UtcNow`, `Stopwatch` and `Environment.TickCount64` read the PC. Use the provider's `GetUtcNow()`, `GetTimestamp()` and `GetElapsedTime(start)`.
- **Cancellation timeouts**: `new CancellationTokenSource(TimeSpan)` and `CancelAfter` use real time. The constructor with a provider does not.
- **Socket timeouts**: `ReceiveTimeout` and `Poll` with microseconds are handled by Windows in real time. Use `ReceiveAsync` with a cancellation token whose timeout comes from the provider.
- **Synchronous waits with timeouts**: same idea: use the async version with a provider-based token.

## Key words on this slide
- **grep**: search the source text. In VS Code: Ctrl+Shift+F for `Thread.Sleep|Task.Delay\\(\\d|DateTime.UtcNow|Stopwatch`.
- **ct (CancellationToken)**: the .NET way to say "stop waiting" from outside.

## A practitioner's warning
A blog post on testing with fake time is titled "the test that slept and the test that never woke up": one stray `Task.Delay(5000)` makes a test wait real seconds; a timer created after time was advanced never fires. Both are the same bug as a stray wall-clock call in our FMS.""")

slide("timeouts", "Timeouts", "Every timeout moves to sim time but one",
 table(["Timer", "Program", "Clock", "Why"], [
  ["Status every 100 ms", "AGV control", "sim", "~must speed up and pause with the world"],
  ["Watchdog 2 s", "AGV control", "sim", "~a pause must not stop the vehicles"],
  ["Resend after 200 ms", "FMS and AGV", "sim", "~resend timing scales with the run"],
  ["Comm-lost 1 s", "FMS", "sim", "~a pause must not mark AGVs as lost"],
  ["No CLOCK for 5 s", "FMS and AGV", "wall", "~detects a dead simulator; warning only"]], ' style="margin-top:72px"', hl=(4,)) +
 '\n<div class="spacer"></div>\n<p class="callout">The wall-clock check may only warn. It must never move a vehicle or change a reservation.</p>',
 "research doc, Pause pitfall; Recommended architecture",
 """## The idea in plain words
The timeouts in the emulator design (status 100 ms, resend 200 ms, comm-lost 1 s, watchdog 2 s) all describe behaviour of the simulated system, so they all run on sim time. At 4x they happen four times faster in real time; while paused they stop.

There is exactly one thing that must use real time: noticing that the simulation itself has stopped working. If AgvEmu crashes, no CLOCK arrives, sim time freezes, and every sim-time timeout waits forever. That looks exactly like a pause. So each program keeps one wall-clock check: "no CLOCK for 5 real seconds and the last state was not paused: show an error". It only warns; it must not act like a real comm loss, because the vehicles are not really lost.

## Key words on this slide
- **Resend after 200 ms**: the emulator protocol resends a command with the same sequence number if no ack arrives (see the emulator deck, {EMU}).
- **Dead simulator**: AgvEmu crashed or hung. Different from a pause because the last CLOCK said "running".

## Try it (later)
Kill AgvEmu during a run. The FMS should show "simulator not responding" after about 5 s and do nothing else. Then start a new run.""".replace("{EMU}", EMU))

fig("relay", "Recording", "SimRelay forwards and records every datagram",
 "research doc, Record, playback and replay; MCAP specification", """## The idea in plain words
To record a run, put one small program in the middle. The FMS and the AGV control programs are configured to send to the **SimRelay** instead of directly to each other (only addresses change in config). The relay:
- forwards each datagram to its real destination,
- stamps it with the current sim time (from CLOCK) and a sequence number,
- writes it to a file.

It also records the CLOCK messages, the control commands (pause, step, reset), the seed, the config files and the versions of all programs. In replay mode (slide 21) the same relay can hold back a live sender and inject recorded datagrams instead.

## Why a relay and not logging in each program
Each program could log its own traffic, but then you need to change each program (including the C++ code) and merge the logs afterwards. A relay needs no code changes, sees every datagram in one order, and is the one place where delivery order can be fixed for determinism (slide 22). The cost is one extra hop and one more program to keep running.

## Key words on this slide
- **MCAP**: an open file format for timestamped messages, the default format of ROS 2 bag recordings. Each message has `log_time` and `publish_time` in nanoseconds since any epoch you choose, so sim time fits. It supports indexes for fast seeking, and the Foxglove viewer can play it with speed and seek controls.
- **log_time / publish_time**: we use log_time = sim time when the relay saw it, publish_time = the sender's `timeMs`.
- **No C# library**: official MCAP libraries exist for C++, Python, Go, Rust, TypeScript and Swift, not C#. So write the relay in C++, or write the simple unindexed format by hand.
- **Size**: 20 AGVs at 10 Hz plus commands is roughly 100 KB/s, about 360 MB per hour before compression. Not a problem.

## Why not just Wireshark?
A Wireshark capture (pcap) needs no code at all, but its timestamps are real capture times. Once the run is scaled or paused, those times mean nothing. Keep pcap for looking at bytes, not as the simulation log.""")

fig("replay", "Two kinds of replay", "Playback redraws; re-simulation runs again",
 "research doc, Two kinds of replay; Applied Intuition; rosbag2 README", """## The idea in plain words
"Replay" means two different things, and they need very different machinery.
- **Playback** (left): read the recording and draw it. No other program runs. Speed, single step and seek are instant, because it's just reading a file. This answers "what happened?". It needs nothing special.
- **Re-simulation** (right, red): start AgvEmu, the FMS and the AGV programs again, in lockstep from t=0, and feed them only the external inputs from the recording: orders, scheduled faults, the seed. Let them run and compare their new traffic with the recorded traffic. If they match, the run is reproduced; if not, report the **first step that differs**. This answers "can I make the bug happen again?" and gives regression tests. It needs determinism (slide 22).

## Why playback is not enough for testing
ROS 2's bag player replays recorded messages at a fixed rate and does not wait for anyone. On a slower machine, programs miss messages and results change. People in the ROS community propose a coordinator that advances only when every node is idle; that is lockstep. The autonomous-driving world calls the same split open-loop replay (play recorded inputs, the system cannot change what happens) and closed-loop re-simulation (the system reacts and the world reacts back).

## Seeking in re-simulation
The unchanged C++ code cannot save and restore its state, so "jump to minute 30" means re-running from 0 at full lockstep speed. Lockstep makes that fast, often many times faster than real time.

## Key words on this slide
- **Inputs only**: everything that comes from outside the three programs. Everything else is regenerated.
- **Divergence**: the point where the new run starts to differ from the recording.""")

slide("determinism", "Determinism", "Remove each source of randomness",
 table(["Source", "Where", "Fix"], [
  ["Wall-clock reads and sleeps", "~DateTime.UtcNow, Stopwatch, sleep_for, socket timeouts", "~TimeProvider in C#, IClock seam in C++"],
  ["Thread scheduling", "~C# thread pool, C++ worker threads", "~lockstep with DONE, so time moves only when all are idle"],
  ["UDP timing and order", "~interleaving of senders", "~relay delivers each step's datagrams in a fixed order"],
  ["Randomness", "~new Random(), std::random_device", "~seed everything, record the seeds"],
  ["Collection order", "~Dictionary, std::unordered_map", "~never depend on iteration order"],
  ["Start-up race", "~who sends first", "~coordinated start at t = 0"]], ' style="margin-top:48px"'),
 "martinfowler.com, Deterministic simulation testing; CARLA docs; research doc, Determinism",
 """## The idea in plain words
A run is deterministic when the same inputs and the same seed always give exactly the same result. An article on deterministic simulation testing names the usual sources of randomness: the system clock, thread scheduling, network timing and disk timing. Its fix is that nothing progresses on its own: time moves only when the test says so, the network delivers only on a tick, and randomness comes from a seed. FoundationDB, a database, runs its whole cluster this way in one thread.

We cannot rewrite the AGV control code to be single-threaded. So full determinism is not realistic. The table lists what we can do, and the goal is practical: re-simulation that reproduces a bug most of the time.

## Row by row
- **Wall-clock reads and sleeps**: covered by the clock seams.
- **Thread scheduling**: which thread runs first can vary. Lockstep reduces this to "within one step", because the step only ends when every thread is idle.
- **UDP order**: two programs sending in the same step may arrive in either order. The relay can buffer a step's datagrams and deliver them sorted (by sender, then sequence number).
- **Randomness**: seed every random generator from the run's seed and record it.
- **Collection order**: iterating a `Dictionary` or `std::unordered_map` gives an order that can change between runs or builds. Don't let decisions depend on it.
- **Start-up race**: start everyone, wait until all are ready, then send the first CLOCK.

## First-divergence detector
Each program hashes the messages it sends in each step. Compare the hashes of two runs step by step; the first step where they differ is where to look.

## Key words on this slide
- **Seed**: see slide 13.
- **Hash**: a short fingerprint of data; equal data gives equal hashes.""")

slide("vendors", "How others test fleets", "Real controllers need a virtual clock",
 table(["Tool or product", "Vehicles", "Time handling (as documented)"], [
  ["openTCS virtual vehicle", "~simulated inside the fleet manager", "~simulationTimeFactor; only the vehicle scales"],
  ["VDA 5050 simulators (open source)", "~N lightweight fake vehicles over MQTT", "~fixed speeds and rates; no sim clock"],
  ["Emulate3D (virtual commissioning)", "~emulated plant with real or emulated PLC", "~real time, or virtual time shared with partners"],
  ["Synopsys Silver (automotive SIL)", "~real ECU code on a PC", "~sandboxed from host time; real time or faster"],
  ["Vector SIL Kit (automotive SIL)", "~real software parts", "~lockstep virtual time"]], ' style="margin-top:56px"'),
 "openTCS user's guide; vda5050 simulators on GitHub; Rockwell device emulation; Synopsys blog; Vector SIL Kit docs",
 """## The idea in plain words
Public material from AGV and AMR vendors says little about how they handle time, but a pattern shows. Where the vehicles are pure simulation, speed-up is easy: openTCS has a simulation time factor in its virtual vehicle driver, and the open-source VDA 5050 vehicle simulators run lightweight fake vehicles at fixed rates. Where real control software is in the loop, tools either run at real time, or give every participant a virtual clock.

## Row by row
- **openTCS**: an open-source fleet manager. Its "virtual vehicle" driver has `simulationTimeFactor` (1.0 = real time). The fleet manager itself stays on wall time; only the fake vehicle runs faster.
- **VDA 5050 simulators**: VDA 5050 is the open standard for AGV-to-fleet-manager messages (over MQTT and JSON). Several open-source projects simulate N vehicles for testing. The ones checked have fixed speeds and publish rates and no shared sim clock.
- **Emulate3D**: a virtual commissioning tool. In "scheduled" mode it runs in real time against a real controller; in "synchronized" mode it uses virtual time locked to a co-simulation partner.
- **Synopsys Silver**: runs real car control-unit code as normal PC programs inside a sandbox that hides the PC's time and scheduling, so it can run deterministically at real time or faster.
- **Vector SIL Kit**: lockstep virtual time across all parts (slide 3).

## What this means for us
Our case is closest to automotive SIL: real controller code on a PC. Those tools solve time by virtualizing it for every participant. Our CLOCK message plus clock seams is a small, home-made version of the same idea.

## Key words on this slide
- **SIL (software in the loop)**: the real software runs on a PC against a simulated world.
- **HIL (hardware in the loop)**: the real controller hardware runs against a simulated world, always in real time.
- **Virtual commissioning**: testing control software against a simulated machine before the real machine exists.""")

fig("stages", "A staged plan", "Four stages, each useful on its own",
 "research doc, Staged path", """## The idea in plain words
You don't need everything at once. Each stage gives something useful and makes the next one possible.
- **Stage 0, Record**: run at real time only. Put sim time (here equal to real time since start) in `timeMs`, add the SimRelay and record to MCAP. You get playback and evidence when something goes wrong. No clock changes in any program.
- **Stage 1, Clock** (red): add the CLOCK message, the `IClock` seam in the C++ code and `SimTimeProvider` in the FMS, and move all timeouts to sim time. You get pause and scaled speed from 0.1x to 10x, with consistent timeouts. This is the big step: every wall-clock call in both programs must be found and routed through the seam.
- **Stage 2, Lockstep**: add DONE replies and the lockstep mode, plus step and run-to-time commands. You get single-step debugging, maximum speed and mostly repeatable runs. The risk is detecting "done" reliably in the multi-threaded C++ code.
- **Stage 3, Re-sim**: seed everything, deliver datagrams in a fixed order in the relay, hash each step, and write a small runner that re-simulates a recording. You get reproducible bugs and regression tests.

## If stage 2 is too hard
Scaled mode with sim-time timeouts (stage 1) is already a big improvement over real time only. Lockstep can wait.

## Key words on this slide
- **Regression test**: re-running a known scenario after every change to check that nothing that used to work is now broken.""")

slide("questions", "Open questions", "Choices to make before building it",
 '<div class="rows" style="margin-top:56px">' + "".join(
  f'<div class="row"><span class="k">{k}</span><span class="v">{v}</span></div>' for k, v in [
  ("Time calls", "How many places in the C++ control code read the clock, sleep or wait with a timeout?"),
  ("Rebuild", "Can the C++ code be rebuilt with a sim clock file, or must it stay a binary we cannot relink?"),
  ("Threads", "How many threads does the control code run, and can we tell when all are idle (for lockstep)?"),
  ("Clock port", "One clock port per host, or a CLOCK copy sent to each AGV program's own clock port?"),
  ("Relay language", "C++ with the official MCAP library, or C# with a hand-written MCAP writer?"),
  ("Viewer", "Foxglove for playback, or our own web GUI reading the recording?")]) + '</div>',
 "research doc, Recommended architecture; Open gaps",
 """## The idea in plain words
The design depends mostly on facts about the existing C++ control code. These questions decide how hard stage 1 and stage 2 will be.

## Question by question
- **Time calls**: count them. A handful of places (one control loop, one watchdog, one status timer) makes the seam a small job. Calls scattered everywhere make it bigger, and a helper that wraps them is the first step.
- **Rebuild**: the seam needs the code to be rebuilt with `os_time_sim.cpp`. If that is impossible, a Detours hook is the fallback, with only offset and scale, not pause or lockstep.
- **Threads**: lockstep needs "everyone is idle". A single control thread is easy; many threads with blocking receives are harder.
- **Clock port**: on one PC with several AGV programs, each program can listen on its own clock port (simplest), or they can share one port with a broadcast. Real vehicles never see this port.
- **Relay language**: C++ gets the official MCAP library; C# keeps everything in one language but needs a small hand-written writer.
- **Viewer**: Foxglove plays MCAP out of the box if we also record a decoded JSON channel of vehicle poses. Our web GUI could instead read the file and reuse the map drawing.

## What happens next
After these answers, the first milestone would be stage 0 (relay and recording), then the CLOCK message with the FMS `SimTimeProvider`, then the C++ seam.""")

S["sources"] = f'''<section>
<p class="eyebrow">Sources</p>
<h2 class="title">Where to read more</h2>
<div class="links">
<a href="{DOC}" target="_blank">Simulation clock control for a multi-process AGV simulator <span class="s">· research doc</span></a>
<a href="{EMU}" target="_blank">Simulated AGVs as a separate program <span class="s">· emulator deck</span></a>
<a href="https://design.ros2.org/articles/clock_and_time.html" target="_blank">ROS 2 design: Clock and Time <span class="s">· design.ros2.org</span></a>
<a href="https://carla.readthedocs.io/en/latest/adv_synchrony_timestep/" target="_blank">CARLA: synchrony and time-step <span class="s">· CARLA docs</span></a>
<a href="https://fmi-standard.org/docs/3.0.1/" target="_blank">FMI 3.0.1 specification <span class="s">· fmi-standard.org</span></a>
<a href="https://vectorgrp.github.io/sil-kit-docs/simulation/simulation.html" target="_blank">Vector SIL Kit: simulation concepts <span class="s">· GitHub Pages</span></a>
<a href="https://learn.microsoft.com/en-us/dotnet/standard/datetime/timeprovider-overview" target="_blank">What is TimeProvider? <span class="s">· Microsoft Learn</span></a>
<a href="https://en.cppreference.com/w/cpp/thread/condition_variable/wait_until" target="_blank">condition_variable::wait_until <span class="s">· cppreference</span></a>
<a href="https://github.com/ros2/rosbag2" target="_blank">rosbag2 (record and play) <span class="s">· GitHub</span></a>
<a href="https://mcap.dev/spec" target="_blank">MCAP file format specification <span class="s">· mcap.dev</span></a>
<a href="https://martinfowler.com/articles/deterministic-simulation-testing.html" target="_blank">Deterministic simulation testing <span class="s">· martinfowler.com</span></a>
<a href="https://opentcs.org/docs/6/user/opentcs-users-guide.html" target="_blank">openTCS user's guide (virtual vehicle) <span class="s">· opentcs.org</span></a>
</div>
{F("ROS 2; Gazebo; CARLA; FMI; Vector; Microsoft Learn; cppreference; MCAP; openTCS")}
<aside>## How to use these
- The research doc has the full comparison tables, every claim with its source, and the complete source list (more than 40 pages). Start there for details.
- The emulator deck explains the UDP protocol, the header with `timeMs`, resends and timeouts that this deck builds on.
- The ROS 2 "Clock and Time" design article is the clearest short explanation of a shared sim clock: `/clock`, `use_sim_time`, time 0 meaning uninitialized, and time jumps.
- The CARLA page explains synchronous mode and why only one client should tick.
- The FMI specification defines `fmi3DoStep` and the master algorithm idea.
- The SIL Kit page describes lockstep virtual time and the Paused state.
- The TimeProvider and wait_until pages are the two key references for the clock seams in C# and C++.
- rosbag2 and MCAP are the model for recording and playback; the deterministic simulation article explains the ideas behind re-simulation.
- openTCS shows the simpler case where only fake vehicles scale time.</aside>
</section>'''

order = ["cover", "problem", "onemaster", "bigpic", "modes", "modestable", "clockmsg", "rules", "timeline", "pause",
         "speed", "lockstep", "controls", "startup", "cppseam", "cpptrap", "csprovider", "csreplace", "timeouts",
         "relay", "replay", "determinism", "vendors", "stages", "questions", "sources"]
assert len(order) == N and set(order) == set(S), set(order) ^ set(S)
for k, v in S.items():
    (D / f"{k}.html").write_text(v)
(ROOT / "deck.json").write_text(json.dumps({"title": "One clock for a simulation split into programs: pause, step, speed up, record and replay", "order": order}))
print(len(order), "slides")
