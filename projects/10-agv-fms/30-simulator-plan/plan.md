# Path-Planning Simulator: Plan

Dec 5, 2026 · @Cylos

## Goal and scope

The simulator is a test bench for comparing traffic-planning approaches on a grid, one small readable module per algorithm, so each core idea can be studied and swapped in isolation.

In scope:

- A grid warehouse map with 10 to 20 AGVs and a continuous stream of pickup-and-drop tasks.
- Path planning (single agent and multi-agent) and execution rules (how plans are followed safely at run time).
- A simulation engine that checks every collision and deadlock independently of the algorithm under test.
- Metrics, a headless batch runner for experiments, and a web GUI to watch and compare runs.

Out of scope for now:

- Order assignment optimization. A fixed, simple rule hands tasks to AGVs (nearest idle AGV, oldest task first) so the stream keeps flowing. It is a plug-in point for later.
- Charging, real vehicle communication (VDA 5050), and the WMS interface.

## Architecture

The engine owns time and safety; algorithms only propose. Each tick it hands the world state to three swappable slots, then applies the approved moves and checks the result itself, so a buggy planner shows up as a counted collision instead of a hidden one.

*Diagram (simulator architecture · 3 swappable slots): not included in this Markdown version.*

The slots are C# interfaces. A first sketch, to be refined in milestone 1:

```csharp
// Single-agent search: A*, space-time A*, SIPP
public interface IPathPlanner
{
    Path? FindPath(GridMap map, AgentState start, Cell goal,
                   IReservationTable reserved, int startTick);
}

// Multi-agent coordination: Independent, Prioritized, Windowed, CBS, PIBT
public interface ITrafficPlanner
{
    PlanSet Plan(WorldSnapshot world, IReadOnlyList<AgentGoal> goals);
}

// Run-time rules: plan follower, node reservation, ADG
public interface IExecutor
{
    void OnNewPlans(PlanSet plans);
    IReadOnlyList<Move> ApproveMoves(WorldSnapshot world);
}
```

The engine also decides when to replan (on a new task, every h ticks, or when an AGV falls behind), so the same planner can run offline once or windowed and repeated.

## Simulation model

The first version uses discrete time steps on a 4-connected grid, the standard setting of the MAPF literature, so textbook algorithms map onto the code one to one. Realism is added in later steps without changing the interfaces.

| Topic | Version 1 (learn the core idea) | Later (more realistic) |
| --- | --- | --- |
| Map | Hand-made warehouse grid, about 30 x 20 cells: shelf blocks, aisles, pickup cells beside shelves, drop stations on one edge, one parking cell per AGV | MovingAI benchmark maps, one-way lanes, then a general graph roadmap |
| Time | Discrete ticks. Move one cell, rotate 90 degrees, or wait = 1 tick. Pickup or drop = a fixed number of ticks | Continuous time with real action durations |
| Vehicle | One cell footprint. Heading tracked, rotation costs ticks (on/off switch) | Acceleration profile, loaded/unloaded footprint covering several cells |
| Collisions | Vertex conflict (same cell, same tick) and edge conflict (swap) checked by the engine every tick | Swept area of the footprint during moves and turns |
| Tasks | Seeded generator: random pickup and drop, fixed arrival rate, priority field (stored, unused at first) | Arrival patterns from real WMS data, priority-aware rules |
| Assignment | Fixed rule: oldest task to nearest idle AGV | Pluggable optimizer (separate future work) |
| Idle AGVs | Return to their own parking cell | Smarter parking, charging |
| Disturbances | Optional random delays: an AGV pauses with probability p per tick | Breakdowns, blocked cells, manual vehicles |

Random delays matter for learning: a perfect plan only shows its weakness when vehicles run late, which is exactly what execution rules like node reservation and ADG exist to handle. Every run takes a seed so results repeat exactly.

## Algorithms roadmap

The roadmap starts from rolling node reservation, a common industry approach, as the baseline, then adds one idea at a time, so each step shows what the new idea fixes and what it costs. Each algorithm lives in one file with a short note on its core idea.

| Stage | Slot | Algorithm | Core idea to learn | What it should show |
| --- | --- | --- | --- | --- |
| 0 | Path planner | A\* on the grid | Shortest path for one AGV, ignoring others | Collisions when nothing coordinates |
| 1 | Executor | Rolling node reservation (k nodes ahead) | Common industry baseline: lock cells ahead, release passed cells | Safe, but waits and deadlocks in narrow aisles |
| 1 | Monitor | Deadlock detector (wait-for graph cycle) | Find circular waiting | How often the baseline jams |
| 2 | Path planner | Space-time A\* | Plan in (cell, time), so waiting is a move | Avoids planned conflicts in advance |
| 2 | Multi-agent planner | Prioritized planning with a reservation table | Plan AGVs one by one; later ones avoid earlier ones | Fast, good quality, can fail for low-priority AGVs |
| 3 | Path planner | SIPP (safe interval path planning) | Search over free time intervals instead of every tick | Same result as space-time A\*, much faster |
| 3 | Multi-agent planner | Windowed planning (RHCR style) | Resolve conflicts only for the next w ticks, replan every h ticks | Scales to a continuous task stream |
| 3 | Executor | ADG (action dependency graph) | Keep the planned passing order at each cell, whatever the delays | Plans stay collision-free and deadlock-free under delays |
| 4 | Multi-agent planner | CBS (conflict-based search) | Find the optimal joint plan by branching on conflicts | Best quality, slow beyond a few AGVs |
| 4 | Multi-agent planner | PIBT | Decide one step at a time with priority inheritance | Very fast and reactive, short-sighted |

Any planner can be combined with any executor, for example A\* with node reservation (the baseline), prioritized planning with ADG, or windowed planning with ADG (the research recommendation). The full research behind this list is in [AGV Traffic Control: Planning Layers and How to Combine Them](../40-traffic-control/layers.md).

## Metrics and experiments

Throughput is the main score, as agreed. The other metrics explain why one combination wins.

| Metric | Unit | Why it matters |
| --- | --- | --- |
| Throughput | tasks completed per 1,000 ticks | Main objective for a continuous stream |
| Task lead time, mean and p95 | ticks from task creation to drop | Shows whether some tasks starve |
| Path stretch | actual ticks / shortest-path ticks | Cost of detours and waiting |
| Wait time | ticks per AGV spent waiting | Where congestion happens |
| Collisions | count | Must be 0 for every safe combination |
| Deadlocks | count, ticks lost | Main weakness of reservation-only control |
| Planning time | ms per call, mean and max | Whether it can run live at 1 to 5 s replanning |

An experiment is a JSON file: map, AGV counts to sweep (for example 5, 10, 15, 20), combinations to compare, delay probability, run length, and seeds (5 per setting). The batch runner writes one CSV row per run, and the GUI shows the comparison as charts.

## Tech stack and folder layout

Decided: a C# back end on .NET and a React with TypeScript front end. They talk over a small REST API for control and Server-Sent Events for the live simulation stream. The .NET version is still open: .NET 10 is recommended, .NET 9 is what is installed now.

| Part | Choice | Reason |
| --- | --- | --- |
| Runtime | .NET 10 LTS recommended (.NET 9 installed) | .NET 9 support ended on November 10, 2026; .NET 10 is supported to November 2028 ([support policy](https://dotnet.microsoft.com/platform/support/policy)) |
| Simulation core | Plain C# class libraries, no web dependency | Same code runs in the server, the batch runner and the tests |
| Back end | ASP.NET Core minimal API + Server-Sent Events stream | REST to start, pause, step and configure; the stream pushes each tick's state; the browser reads it with built-in EventSource, so no extra package |
| Front end | React + TypeScript, built with Vite, grid drawn as SVG | Cylos's choice; common industry setup |
| Charts | Small hand-made SVG chart component first | No extra package; a chart library can come later |
| Tests | xUnit for the C# code | Standard in .NET, checks each algorithm on tiny maps |
| Style | Swiss minimal house style | Same look as the other project pages |

Running the front end needs Node.js (LTS) and a few npm packages: react, react-dom, vite, @vitejs/plugin-react, typescript and the React type definitions. Each is a download to Cylos's computer, so each is listed and approved before installing.

Folder layout:

```text
AGV-FMS/
  AgvSim.slnx
  src/
    AgvSim.Core/         map, agents, tasks, plans, interfaces, simulation engine, metrics
    AgvSim.Algorithms/
      PathPlanners/      AStar, SpaceTimeAStar, Sipp
      TrafficPlanners/   Independent, Prioritized, Windowed, Cbs, Pibt
      Executors/         PlanFollower, NodeReservation, Adg
    AgvSim.Server/       ASP.NET Core: REST API + live stream
    AgvSim.Cli/          headless batch runner for experiments
  web/                   React + TypeScript front end (Vite)
  tests/AgvSim.Tests/
  maps/                  .map files (MovingAI-style text)
  scenarios/             .json run and experiment settings
  docs/algorithms/       one short note per algorithm: idea, pseudocode, pros and cons
```

Switching is by name in the scenario file, for example `"planner": "Prioritized", "lowLevel": "Sipp", "executor": "Adg"`. A small registry maps each name to its class, so adding an algorithm means adding one file and one registry line.

## Milestones

Each milestone ends with a code walkthrough together before the next one starts.

1. **Skeleton.** Solution and folders, map loading, simulation engine tick loop, collision checker, A\* with no coordination, GUI showing the grid and moving AGVs with play, pause, step and speed.
2. **Baseline.** Task generator and assignment rule, rolling node reservation, deadlock detector, live metrics panel.
3. **Planning ahead.** Space-time A\*, prioritized planning with a reservation table, plan follower, random delays.
4. **Scaling to a stream.** SIPP, windowed (RHCR-style) planning with periodic replanning, ADG executor.
5. **Comparison.** CBS and PIBT, batch runner, experiment page with comparison charts.

Rotation, acceleration and larger footprints come after milestone 5, once the core ideas are clear.

## Open questions for Cylos

- [ ] Where should the code live: a new private GitHub repository (recommended: I write and push, you pull and run, every step has history), or a folder on your computer?
- [ ] Is .NET installed on your computer, and which version should the project use? Installing the .NET SDK is a download, so I will ask before any install.
- [ ] GUI: Blazor (recommended, C# only) or React with TypeScript?
- [ ] Is version 1 of the simulation model fine: discrete ticks, one-cell AGVs, rotation as an on/off switch?
- [ ] How do you want to work on the code: I write each milestone and we walk through it, or I write the frame and you write some algorithms yourself (for example A\* or the node reservation) with hints?
- [ ] Node reservation baseline: how many nodes ahead should be reserved, and is a node released as soon as the AGV leaves it?

## Decisions

| Topic | Decision |
| --- | --- |
| Code location | Private GitHub repo Cylos9/AGV-FMS |
| GUI | React with TypeScript |
| Way of working | Write each milestone, then walk through it together |
| Node reservation baseline | Reserve 3 nodes ahead (a parameter); a node is released when the AGV reaches the next node |
| Simulation model v1 | Discrete ticks, one-cell AGVs (proposed defaults, no objection raised) |
| .NET version | Open: .NET 10 recommended, .NET 9 installed |
