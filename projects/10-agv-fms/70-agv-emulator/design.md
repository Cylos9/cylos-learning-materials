# AGV emulator: simulated AGVs as a separate process

Dec 13, 2026 · @Cylos

## Purpose and goals

Simulated AGVs run in their own program and talk to the FMS over UDP with exactly the same messages as real AGVs. The FMS cannot tell a simulated AGV from a real one, so the FMS is tested as it will run, and the simulator can be designed on its own.

Working name for the new program: **AgvEmu.exe** (AGV emulator). The repo already uses `AgvSim` for the path-planning bench, so a different name avoids confusion. "Emulator" also says what it does: it stands in for the real vehicles on the network.

Goals:

- **Same code path as production.** The FMS uses its real UDP layer, real timers and real retry logic. Switching from simulated to real AGVs is a config change only.
- **Independent design.** The two programs share only the protocol library. Either side can be rewritten, restarted or run on another PC.
- **Realistic behaviour.** Continuous motion with acceleration, rotation in place, battery, loading time and faults.
- **Bad days on demand.** The emulator can drop, delay or duplicate packets and inject vehicle faults, so FMS error handling can be tested without hardware.

Non-goals: fast batch comparison of algorithms (the existing bench does that, see the section on fit with the path-planning simulator), and physics beyond what the FMS can observe.

## System overview

Three pieces: the FMS, the emulator, and a small shared library that defines the messages. Nothing else is shared, not even the map object in memory.

```mermaid
flowchart LR
    FMS["FMS.exe<br/>orders, assignment, traffic<br/>one UDP socket :41000<br/>AGV addresses from config"]
    subgraph EMU["AgvEmu.exe"]
        IMP["Network impairment<br/>drop, delay, duplicate, link down"]
        A1["AGV 1 :41001"]
        A2["AGV 2 :41002"]
        AN["AGV n :410nn"]
        W["World<br/>map, motion, battery, faults"]
        IMP <--> A1
        IMP <--> A2
        IMP <--> AN
        A1 --- W
        A2 --- W
        AN --- W
    end
    P["Agv.Protocol<br/>the only contract"]
    FMS <-- "UDP on 127.0.0.1, same bytes as real AGVs" --> IMP
    P -. referenced by .-> FMS
    P -. referenced by .-> EMU
```

| Piece | Type | Owns | Knows nothing about |
| --- | --- | --- | --- |
| `Agv.Protocol` | class library (.NET 10) | message types, byte layout, encode/decode, sequence-number helpers | sockets, threads, maps |
| `FMS.exe` | console app now, Windows service later | orders, assignment, planning, reservations, the AGV table | how the vehicles move |
| `AgvEmu.exe` | console app | the world: map, vehicle motion, battery, loads, faults, network impairment | orders, planning, other AGVs' plans |

Each virtual AGV inside the emulator is an independent object with its own UDP socket, its own state machine and its own clock-driven loop, like a real vehicle's controller. The emulator is the ground truth: it knows where every vehicle really is and can report collisions the FMS failed to prevent.

## Agv.Protocol: the shared contract

`Agv.Protocol` is a small class library with no dependencies. It holds the message records, the byte layout, and the code that turns a record into a UDP payload and back. Both programs reference it; neither references the other.

What goes in:

- One C# `record` per message type, plus a `MessageType` enum.
- `ProtocolCodec.Encode(message) -> byte[]` and `ProtocolCodec.TryDecode(bytes, out message, out error)`. Decoding never throws on bad input: a malformed packet is counted and dropped.
- `SeqNo` helpers for comparing 32-bit sequence numbers across wrap-around.
- Protocol constants: version number, default ports, default periods and timeouts.

What stays out: sockets, threads, timers, maps, and any FMS or emulator logic. If a change to the library is needed for one side only, it is in the wrong place.

### Envelope

Every datagram is one message: a fixed 16-byte header followed by the payload. Binary, little-endian (the native order of x86 PCs and most AGV controllers; write it down because the other side cannot guess it). One message per datagram means no framing problem: UDP keeps message boundaries.

| Offset | Size (bytes) | Field | Meaning |
| --- | --- | --- | --- |
| 0 | 2 | `magic` | Fixed `0x4147` ("AG"). Drops stray packets from other programs. |
| 2 | 1 | `version` | Protocol version. A receiver rejects versions it does not know. |
| 3 | 1 | `type` | Message type (next section). |
| 4 | 2 | `agvId` | Vehicle id, 1 to 65535. Same in both directions. |
| 6 | 4 | `seq` | Sender's sequence number for this message. |
| 10 | 4 | `timeMs` | Sender's monotonic clock in ms (wraps after 49 days). For latency and ordering checks, not for wall time. |
| 14 | 2 | `length` | Payload length in bytes. Must equal datagram size minus 16. |

Payloads stay under 1,200 bytes so a datagram never needs IP fragmentation on Ethernet or Wi-Fi. UDP already has a checksum, so no extra CRC is needed.

Why binary and not JSON: real AGV controllers usually speak fixed binary layouts, and copying that habit keeps the emulator honest. JSON would be easier to read in Wireshark; that trade-off is an open question.

## Message types

There are three kinds of traffic, and each gets different delivery rules: **status** (AGV to FMS, periodic, losing one is fine), **commands** (FMS to AGV, must arrive exactly once in effect), and **events** (AGV to FMS, must not be missed). Commands and events are acknowledged; status is not.

| Type | Direction | Sent when | Acked | Payload (main fields) |
| --- | --- | --- | --- | --- |
| `Hello` | AGV to FMS | AGV starts or restarts, then every 1 s until `Welcome` | by `Welcome` | `bootId` (random per start), model, firmware version |
| `Welcome` | FMS to AGV | reply to `Hello` | no | FMS `bootId`, status period to use |
| `Status` | AGV to FMS | every 100 ms | no | pose x, y, heading; last node id; next node id; speed; mode; battery %; load state; current order id; last released node reached; active fault codes |
| `Ping` | FMS to AGV | every 500 ms if no other command was sent | no | none (keeps the AGV's watchdog fed) |
| `Move` | FMS to AGV | new route | yes | order id; list of nodes (id, x, y); index of the last node the AGV may enter (the released end) |
| `Extend` | FMS to AGV | more nodes reserved | yes | order id; new released end index |
| `Action` | FMS to AGV | at a node | yes | order id; node id; action (load, unload, charge, wait) |
| `Pause` / `Resume` | FMS to AGV | traffic hold, operator | yes | reason code |
| `Cancel` | FMS to AGV | order dropped | yes | order id; stop at next node or immediately |
| `Ack` | both | on every command or event | no | acked seq; result (accepted, rejected, duplicate); reason code |
| `Event` | AGV to FMS | node reached, action done, fault raised or cleared | yes | event code; order id; node id; fault code |

### Moves and the rolling reservation

`Move` and `Extend` map directly onto rolling node reservation. The FMS sends the whole route, but marks only the nodes it has reserved as **released**. The AGV may drive up to the released end and must be able to stop there. Each time the FMS reserves more nodes, it sends `Extend` with a larger released end. When the AGV reports it has reached the next node, the FMS frees the node behind it.

With the baseline of 3 nodes reserved ahead, a 20-node route is one `Move` (released end = 3) followed by about 17 `Extend` messages. This is the same idea as the base and horizon split in the industry standard [VDA 5050](https://github.com/VDA5050/VDA5050), which uses MQTT and JSON rather than UDP but solves the same problem.

### Status doubles as heartbeat

The 100 ms `Status` is also the AGV's heartbeat, so no separate heartbeat message is needed from the AGV. In the other direction, `Ping` keeps the AGV's watchdog fed while the FMS has nothing else to say.

## Sequence numbers, retries and timeouts

UDP can lose, duplicate and reorder datagrams. Sequence numbers plus acks and resends turn that into: every command takes effect exactly once, and the newest status always wins.

### Sequence numbers

- Each sender keeps its own counter per AGV and per direction, starting at a random value after boot. It increments by 1 for every message, status included.
- A resend reuses the **same** seq. That is how the receiver spots a duplicate.
- Compare with wrap-around in mind: `a` is newer than `b` when `(int)(a - b) > 0`. `SeqNo.IsNewer(a, b)` in `Agv.Protocol` does this once, for both sides.
- **Status:** the FMS keeps the highest seq seen per AGV and drops any older status that arrives late.
- **Commands:** the AGV remembers the last 64 command seqs it handled. A repeat gets the same `Ack` again with result `duplicate` and is not executed again.
- **Restart:** a new `bootId` in `Hello` means the other side restarted. Both sides reset their seq tracking for that AGV and the FMS resyncs: it reads the AGV's status, then resends the current route.

```mermaid
sequenceDiagram
    participant F as FMS
    participant A as AGV 3
    F-xA: Move, seq 41 (lost)
    Note left of F: no ack in 200 ms
    F->>A: Move, seq 41 (resend)
    Note right of A: new seq: execute
    A-xF: Ack 41, accepted (lost)
    Note left of F: no ack in 200 ms
    F->>A: Move, seq 41 (resend)
    Note right of A: seen seq: ack again, do not execute twice
    A->>F: Ack 41, duplicate
    Note left of F: done, stop resending
```

The AGV makes commands safe to repeat by remembering seqs, so the FMS can resend freely without moving a vehicle twice.

### Timeouts (starting values, tune after tests)

| What | Value | What happens |
| --- | --- | --- |
| Status period | 100 ms | AGV sends `Status` |
| Command resend | 200 ms, up to 5 tries | FMS resends the same seq; after 5 tries the command fails and the AGV is marked degraded |
| Event resend | 200 ms, up to 5 tries | AGV resends until the FMS acks |
| FMS: AGV comm lost | 1 s without any message | AGV shown as lost. Its reserved nodes stay reserved; nothing is released for an AGV whose position is unknown |
| AGV: FMS watchdog | 2 s without any message | AGV makes a controlled stop and waits. It does not drive past its released end anyway |
| `Ping` period | 500 ms when idle | FMS keeps the AGV watchdog fed |

All timers use a monotonic clock (`Stopwatch` or `TimeProvider`), never `DateTime.Now`, which can jump when the PC clock is adjusted.

## Addressing and configuration

The FMS reads the list of AGVs and their addresses from a config file. Simulated and real fleets differ only in that file, so going from sim to real is a config change with no code change.

### Ports

- **Real fleet:** each AGV has its own IP address and every AGV listens on the same port.
- **Emulated fleet:** all AGVs share one IP address (127.0.0.1), so each gets its own port: AGV 1 on 41001, AGV 2 on 41002, and so on.
- **FMS:** one UDP socket bound to port 41000. It sends to each AGV's endpoint and tells incoming packets apart by the sender's endpoint, then checks that the header's `agvId` matches the config. A mismatch is logged and dropped.
- **Why 41000 and not 50000:** Windows uses 49152 to 65535 as its [dynamic port range](https://learn.microsoft.com/troubleshoot/windows-server/networking/default-dynamic-port-range-tcpip-chang) for temporary client ports, so a fixed port there can clash. Fixed ports stay below 49152.

### FMS config: emulated fleet (`agvs.emu.json`)

```json
{
  "FmsPort": 41000,
  "Agvs": [
    { "Id": 1, "Host": "127.0.0.1", "Port": 41001 },
    { "Id": 2, "Host": "127.0.0.1", "Port": 41002 },
    { "Id": 3, "Host": "127.0.0.1", "Port": 41003 }
  ]
}
```

### FMS config: real fleet (`agvs.real.json`)

```json
{
  "FmsPort": 41000,
  "Agvs": [
    { "Id": 1, "Host": "192.168.10.101", "Port": 41001 },
    { "Id": 2, "Host": "192.168.10.102", "Port": 41001 },
    { "Id": 3, "Host": "192.168.10.103", "Port": 41001 }
  ]
}
```

### Emulator config (`emu.json`)

The emulator has its own file, which the FMS never reads: which AGVs to create, where each starts, and its vehicle parameters.

```json
{
  "FmsEndpoint": "127.0.0.1:41000",
  "Map": "maps/warehouse-small.map",
  "CellSizeM": 1.0,
  "Vehicle": { "MaxSpeed": 1.2, "Accel": 0.5, "Decel": 0.8, "TurnRateDeg": 90, "LengthM": 0.9, "WidthM": 0.6 },
  "Agvs": [
    { "Id": 1, "Port": 41001, "StartNode": "H1", "Battery": 0.95 },
    { "Id": 2, "Port": 41002, "StartNode": "H2", "Battery": 0.80 }
  ],
  "Seed": 42
}
```

The emulator can also run on a second PC: set `FmsEndpoint` to the FMS PC's IP address and list that second PC's address in the FMS config. That also tests the Windows firewall and a real network between the two.

## Simulator internals

The emulator owns the world: the map, where every vehicle really is, how fast it moves, its battery and its faults. The FMS only learns about the world through `Status` and `Event` messages, exactly as it would with real vehicles.

### Structure

- **World:** loads the map (same text format as the repo's `maps/` files), turns cells into nodes (cell centres, `CellSizeM` apart) and holds every vehicle's true pose and footprint.
- **VirtualAgv** (one per vehicle): its own UDP socket, a command handler, a state machine and a motion model. It knows only its own state and the commands it received, like a real controller.
- **Physics loop:** one loop steps every vehicle at a fixed 20 ms (50 Hz) using a monotonic clock. Each vehicle sends its `Status` on its own 100 ms timer.
- **Referee:** after each physics step, checks whether any two footprints overlap. An overlap is logged as a collision with time, vehicles and positions. The FMS never sees this; it is for judging the FMS afterwards, like the `CollisionChecker` in the existing bench.
- **Control API:** a small local HTTP API (for example `127.0.0.1:5090`) to inject faults, change network impairment, pause the world and read ground truth. It is separate from the AGV protocol on purpose, because real vehicles have no such door.

### Vehicle states

| State | Meaning | Leaves when |
| --- | --- | --- |
| Idle | no route, standing on a node | `Move` accepted |
| Rotating | turning in place to the next segment's heading | heading reached |
| Driving | moving along released nodes | next node reached, released end reached, `Pause`, fault |
| Waiting | at the released end, route continues but not yet released | `Extend` arrives |
| Handling | load, unload or charge action running | action time done |
| Paused | held by `Pause` or the FMS watchdog | `Resume` or messages return |
| Fault | drive fault, obstacle stop, e-stop, localisation lost | fault cleared (by time or via the control API) |

### Motion model (differential drive)

- Moves node to node in straight lines on the grid. At a node where the heading changes, it stops and **rotates in place** at `TurnRateDeg`.
- Speed follows a trapezoid: accelerate at `Accel` up to `MaxSpeed`, cruise, then brake at `Decel`.
- **Safety rule:** the vehicle always plans its braking so it stops at or before the released end. It never enters a node the FMS has not released, even if an `Extend` arrives late. This is the rule that makes rolling reservation safe.
- Footprint is a rectangle (`LengthM` by `WidthM`), larger when loaded if the load overhangs.

### Battery and loads

- Battery drains per metre driven plus a small idle drain per second; charging at a charger node adds a fixed percentage per minute. Below a threshold the AGV raises a `Low battery` event. Charging and parking spots stay manual for now, as decided.
- Load and unload actions take a fixed time (for example 5 s) and change the load state in `Status`.

### Faults and network impairment

Both can be scripted (at time t, do x) or random with a seed, so a bad run can be repeated as closely as real time allows.

| Kind | Examples | What the FMS should do |
| --- | --- | --- |
| Vehicle fault | obstacle stop for 10 s; drive fault until reset; e-stop; localisation lost | keep reservations, replan or hold others, alert the operator |
| Packet loss | drop 5% or 20% of datagrams, per AGV and per direction | resends and seq handling keep working |
| Delay and jitter | add 50 ms plus or minus 30 ms | timeouts not too tight, late status dropped by seq |
| Duplication, reorder | send 2% twice; swap neighbours | duplicates acked, not executed twice |
| Link down | no traffic for 3 s (Wi-Fi roaming dead spot) | AGV marked lost, then recovers cleanly |

The impairment layer wraps each `VirtualAgv`'s socket send and receive, so neither the vehicle logic nor the FMS changes to use it.

## Time: real-time clocks and a sped-up mode

Both programs run in real time, each on its own monotonic clock. UDP carries no shared clock, and real vehicles do not wait for the FMS, so the emulator must not either.

- Each side measures time with its own clock. Neither trusts the other's `timeMs` for decisions; it is only used to estimate latency and to spot reordering.
- One emulated second takes one real second. A 20-node route takes as long as it would on the floor.
- Runs are therefore not bit-for-bit repeatable: thread scheduling and timer jitter differ each run. Repeat each experiment a few times and compare averages and spread.

### Sped-up mode (later)

Waiting 8 real hours for an 8-hour shift is slow. A time scale `k` (for example 5) can speed both sides up, but only if both agree on it:

- Inject .NET's `TimeProvider` into both programs instead of calling `Stopwatch` directly. A `ScaledTimeProvider(k)` makes every timer and timestamp run `k` times faster.
- The emulator's physics, status timer and action durations all speed up. The FMS's resend and comm-loss timeouts shrink by the same factor, so behaviour stays the same in emulated time.
- Both read `k` from config at start. The `Welcome` message carries the FMS's `k`, and the emulator refuses to run if they differ.
- Limits: at `k = 10` the 100 ms status becomes 10 ms per AGV, 2,000 packets per second for 20 AGVs. Fine on loopback, but Windows timer resolution (about 1 to 15 ms) starts to distort timing. Above about `k = 10`, use the existing tick-based bench instead.

The sped-up mode is a test convenience. Real AGVs always run at `k = 1`, so final checks of timeouts and comm-loss handling happen at `k = 1`.

A lockstep mode (emulator waits for the FMS each tick) is deliberately left out: it would hide exactly the timing problems this setup exists to find.

## Running both processes

Two terminals, one per program. Start order does not matter: the FMS shows each AGV as "not connected" until its first `Hello` arrives, and the emulator keeps sending `Hello` until the FMS answers.

### Proposed project layout

```
src/Agv.Protocol/          messages, codec, SeqNo (class library)
src/Fms/                   FMS host (console now, Windows service later)
src/AgvEmu/                emulator (console)
tests/Agv.Protocol.Tests/  encode/decode round trips, seq wrap, duplicates
config/agvs.emu.json       FMS: emulated fleet
config/agvs.real.json      FMS: real fleet
config/emu.json            emulator: vehicles, map, faults
```

### Commands (from the repo root)

```
# terminal 1: the emulator with the AGVs listed in emu.json
dotnet run --project src/AgvEmu -- --config config/emu.json

# terminal 2: the FMS, pointed at the emulated fleet
dotnet run --project src/Fms -- --agvs config/agvs.emu.json
```

For the real fleet, only terminal 2 changes: `--agvs config/agvs.real.json`.

### Watching the traffic

- Both programs log every message they send and receive at debug level: time, AGV, type, seq.
- Wireshark can capture loopback traffic on Windows through the Npcap loopback adapter. Filter: `udp.port >= 41000 && udp.port <= 41020`. A small Lua dissector for the 16-byte header would make packets readable; that is optional. (Installing Wireshark is a download, so it needs your go-ahead first.)
- The emulator's control API shows the ground truth (true poses, collisions) next to what the FMS believes.

## Fit with the existing path-planning simulator

The two simulators answer different questions and both stay. The existing bench in the repo (`AgvSim.*`, milestone 1) asks "which traffic algorithm is better?". The emulator asks "does the whole FMS program work with vehicles on a network?". Nothing in the repo needs to change for this design.

|  | Path-planning bench (`AgvSim`, in the repo) | AGV emulator (`AgvEmu`, this design) |
| --- | --- | --- |
| Question | which algorithm gives more throughput, fewer conflicts | does the FMS behave correctly in real conditions |
| Processes | one (engine and algorithms together) | two (FMS and emulator) over UDP |
| Time | discrete ticks, 1 cell per tick | real time, continuous motion |
| Vehicle model | 1-cell AGV, no acceleration | differential drive, acceleration, rotation, footprint |
| Repeatable | exactly (same seed, same run) | roughly (real-time jitter) |
| Speed | thousands of ticks per second, batch runs | 1x real time (up to about 10x later) |
| Faults and network | none yet (random delays planned in milestone 3) | vehicle faults, loss, delay, duplication, link down |
| Referee | `CollisionChecker` in the engine | footprint overlap check in the emulator |

### What carries over

- **Map format:** the emulator loads the same `maps/*.map` files (`H` parking, `P` pickup, `D` drop).
- **Algorithms:** the plug-in idea (`IPathPlanner`, `ITrafficPlanner`, `IExecutor`) moves into the FMS. A planner's `Route` of cells becomes the node list in a `Move`; the rolling reservation executor becomes the code that decides when to send `Extend`.
- **Referee idea:** the engine judges, the algorithms only propose. In the two-process setup the emulator is the judge and the FMS is what is being judged.

### Suggested path for a new algorithm

1. Try it in the bench: fast, exact, compare metrics against the baseline.
2. Move the winner into the FMS and run it against the emulator: real time, real messages, faults and packet loss.
3. Run the same FMS build against real AGVs: only the config file changes.

## Test and experiment workflow

Build confidence in layers, from the protocol up to a full fleet on a bad network. Each layer should pass before the next one starts.

1. **Protocol unit tests** (`tests/Agv.Protocol.Tests`): every message survives encode then decode; bad magic, wrong version and wrong length are rejected without exceptions; `SeqNo.IsNewer` works across the 32-bit wrap; the duplicate window ignores repeats.
2. **One AGV, clean network:** start the emulator with one AGV, send a `Move` by hand (a tiny test client or an FMS debug command), and watch `Status` and `Event` come back. Check that the AGV stops at the released end when no `Extend` comes.
3. **One AGV, bad network:** 20% loss and 100 ms delay. The route must still complete, no command may run twice, and the logs should show resends.
4. **Fleet, clean network:** 10 to 20 AGVs with a steady stream of orders from a fake WMS (a script posting orders to the FMS over HTTPS). Measure throughput (orders per hour), waiting time at released ends, and collisions from the referee, which must be 0.
5. **Fault and network matrix:** repeat step 4 across a grid of conditions, for example loss 0, 5, 20% by delay 0, 50, 200 ms, plus scripted vehicle faults. Record how throughput drops and whether any deadlock or collision appears.
6. **Soak test:** run 8 hours or more to catch memory leaks, counter wrap-around and slow drift.

### Recording a run

Each run is saved as a folder with everything needed to understand it later:

- the three config files, the seed and the git commit of both programs;
- the FMS log (what it believed and decided);
- the emulator's ground-truth log (true poses at 10 Hz, collisions, injected faults);
- a summary: throughput, mean and worst order time, resends, comm-loss events, collisions.

Because runs are real time, repeat each condition 3 to 5 times and compare the average and the spread, not single runs.

## Open questions

- **Name:** `AgvEmu` (proposed) or reuse `AgvSim` and rename the existing bench?
- **Message layout:** copy the layout of a real vehicle protocol you know, or keep this invented one? If the real fleet already has a fixed format, `Agv.Protocol` should mirror it byte for byte.
- **Binary or JSON:** binary matches typical controllers; JSON is easier to read and debug.
- **Status rate:** 100 ms for 20 AGVs is 200 packets per second, which is small. Is a slower rate closer to the real vehicles?
- **Where the code lives:** a new folder in Cylos9/AGV-FMS next to the bench, or a separate solution in the same repo.
- **Emulator viewer:** console and logs only at first, or reuse the web GUI to draw the ground truth?

## Sources

Illustrated companion deck with speaker notes: [deck.html](deck.html).

- [VDA 5050 on GitHub](https://github.com/VDA5050/VDA5050): open AGV-to-master-control interface (MQTT and JSON), for comparing message ideas such as base and horizon nodes.
- [VDA press release on VDA 5050 version 3.0](https://www.vda.de/en/press/press-releases/2026/260421_PM_VDA_5050_EN) (April 2026).
- Cylos9/AGV-FMS, branch `milestone-1-skeleton`: README, `src/AgvSim.Core`.
