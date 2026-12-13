# AGV Fleet Management: Understanding the Problem

Dec 5, 2026 · @Cylos

## TL;DR

A fleet management system (FMS) sits between the warehouse's business software and the vehicles. It turns "move this load from A to B" into "vehicle 7, drive this exact route, and wait at node 12 until vehicle 3 has passed."

The FMS solves two coupled problems, again and again, while the warehouse keeps running:

1. **Task allocation:** which vehicle does which order, and in what sequence. In the research literature this is *multi-robot task allocation* (MRTA), a cousin of the assignment and vehicle routing problems.
2. **Traffic management:** how every vehicle reaches its goal quickly without collisions or deadlocks. In the literature this is *multi-agent path finding* (MAPF) for planning, plus *robust execution* for when reality drifts from the plan.

Neither is solved once. Orders keep arriving and vehicles get delayed, so a real FMS is an *online, lifelong* system that re-decides continuously. Most of the engineering is about doing that fast enough and safely enough, not optimally.

*Picture (The FMS problem in four panels: tasks keep arriving, assign robots, plan collision-free paths, handle delays): not included in this Markdown version.*

The whole problem in four panels: orders keep arriving, the FMS picks which robot does which task, plans collision-free paths for the fleet, and must cope with delays. Image: [League of Robot Runners](https://www.leagueofrobotrunners.org/).

## Role and boundaries

The FMS owns *vehicles and space*; the WMS owns *inventory and orders*; the vehicle owns *its own motion and safety*. Getting these boundaries right early prevents most integration pain.

| Layer | Owns | Typical messages | Does NOT do |
| --- | --- | --- | --- |
| WMS (Warehouse Management System) | Inventory, orders, priorities, due times | "Transport pallet P from dock 3 to rack B-12, priority high, due 10:30" | Choose a vehicle or a route |
| FMS (this project) | Task allocation, routing, traffic control, charging, fleet state, map | Order accepted / assigned / in progress / done / failed back to WMS; route segments and actions to AGVs | Low-level motor control or safety stops |
| AGV (vehicle controller) | Localization, motion control, load handling, safety scanners | State reports: position, battery, errors, action status | Know about other vehicles' plans |
| External devices | Light Curtains, Power Sliders, Shutters, Doors, lifts, conveyors, chargers, fire alarms, other IO sensor devices | "Open door D2", "door open" | Plan routes |

Key ideas at the FMS ↔ AGV boundary:

- **Vehicle orders as graphs.** The FMS *tells an AGV what to do with a vehicle order: a sequence of nodes (points) and edges (paths between them), each with optional actions (pick, drop, charge). Watch the word "order": VDA 5050 uses it for this FMS-to-AGV driving command, while the WMS uses it for the business request (a transport order, "move pallet P to B-12"). One transport order usually becomes one or more vehicle orders. In this doc, "order" alone means the WMS transport order; other systems also call the vehicle-level command a mission, job or task*.
- **Base and horizon.** Only the first part of the route is *released* (the base); the rest is a tentative *horizon*. The FMS extends the base step by step. This is the main lever for runtime traffic control: a vehicle physically cannot enter a segment that has not been released to it.&#32;
- **State feedback.** The vehicle reports its position, last node passed, battery and errors, typically every second or on change. The FMS's view of the world is only as good as this feedback.

**VDA 5050** is the de facto open standard for this boundary.

**VDA 5050** is a standardized communication interface that lets automated guided vehicles (AGVs) and autonomous mobile robots (AMRs) from different manufacturers talk to a single central fleet management system. Developed by the German Association of the Automotive Industry (VDA) and the machinery federation VDMA (with support from Karlsruhe Institute of Technology), it reduces vendor lock-in in factory and warehouse logistics.

&#32;It uses MQTT with JSON messages, and is open source on GitHub. Its core topics are `order`, `instantActions`, `state`, `connection`, `visualization` and `factsheet`. [Version 3.0 was released on 20 April 2026](https://www.vda.de/en/press/press-releases/2026/260421_PM_VDA_5050_EN). It adds zones for free-navigating robots, on-vehicle route planning between waypoints, and path sharing back to the master controller, while keeping the classic node/edge model. Using VDA 5050 message shapes from day one, even with simulated vehicles, keeps the project realistic and swappable.

The WMS ↔ FMS boundary has no equally dominant standard. It is usually a vendor-specific REST, message-queue or database interface. For this project you can define a small one yourself.

## Problem decomposition

An FMS breaks into six sub-problems. Each has its own research field, and the hard part is that they constrain each other.

| Sub-problem | Question it answers | Research field | When it runs |
| --- | --- | --- | --- |
| Task allocation | Which AGV takes which order, in what sequence? | MRTA, assignment, vehicle routing (VRP), pickup and delivery (PDP) | When orders arrive or AGVs become free |
| Routing | What is the best path for one AGV, ignoring others? | Shortest path (Dijkstra, A\*) on a graph | Per assignment |
| Multi-agent path finding ( | What collision-free paths and timings for all AGVs together? | MAPF, cooperative pathfinding, time-window routing | Pre-run planning, and periodic re-planning |
| Conflict and deadlock handling | How do we prevent or escape situations where AGVs block each other forever? | Deadlock avoidance, resource reservation, supervisory control | Planning and run time |
| Execution under delays | The plan assumed AGV 3 is at node 12 at t=40 s; it is late. Now what? | Robust plan execution, temporal plan graphs, action dependency graphs | Run time, every state update |
| Charging and parking | When does an AGV charge, and where does an idle AGV wait without blocking traffic? | Energy-aware scheduling, idle-vehicle positioning | Continuously |

*Diagram (sub-problems by AGV state · order lifecycle): not included in this Markdown version.*

Grouped by what the AGV is doing, traffic problems live in the driving states, while allocation acts at the transitions: whether an AGV takes the next order, parks or goes to charge.

A useful mental model is the **lifecycle of one order**:

1. The WMS sends an order (pick location, drop location, priority, due time).
2. **Allocation** picks an AGV and inserts the order into its task queue.
3. **Routing and MAPF** plan a path that does not conflict with other AGVs' plans.
4. **Execution control** releases the path piece by piece and watches progress.
5. When reality diverges (delay, blocked aisle, new urgent order), the FMS **repairs** the plan locally or **re-plans**.
6. On completion the FMS reports to the WMS; the AGV gets its next task, or goes to charge or park.

A practical classic survey of how these parts fit together for AGV systems is [Vis (2006)](https://ideas.repec.org/a/eee/ejores/v171y2006i1p1-23.html). It covers fleet sizing, dispatching, routing, scheduling, idle-vehicle positioning and battery management.

## Environment models

Almost every FMS models the floor as a **graph** (a *roadmap*): nodes are places an AGV can stop, edges are paths between them. All algorithms below operate on this graph, so its design matters as much as the algorithms.

| Representation | What it looks like | Good for | Watch out for |
| --- | --- | --- | --- |
| Grid (4- or 8-connected cells) | Floor split into equal squares, one AGV per cell | Learning, MAPF benchmarks, Kiva-style robots | Unrealistic geometry for forklifts and large AGVs |
| Guide-path graph | Nodes at stations and junctions, edges follow fixed lanes (often one-way) | Classic AGVs on magnetic tape or virtual lanes; most industrial FMSs | Edges have length, speed limits and direction |
| Free navigation with zones | Robots plan locally; the FMS controls zones, corridors or waypoints | Autonomous mobile robots (AMRs), VDA 5050 v3 | Harder to guarantee no conflicts centrally |

Three modelling details decide what "collision" means:

- **Time.** Two paths that cross are only a problem if both AGVs are at the crossing at the same moment. So a planner either reasons about when each AGV is where, or ignores time and sorts out conflicts while driving. Example: AGV A and AGV B both need junction J. A reaches J in 8 s, B in 20 s, and each needs 3 s to cross. Here is how three approaches handle it:
  - **Discrete time (most MAPF papers):** the clock moves in equal ticks, say 1 tick = 4 s, and every AGV moves one edge or waits per tick. A is at J on tick 2 and B on tick 5. Different ticks means no conflict. It is simple to compute, but real edges are not all the same length, so the ticks are only an approximation.
  - **Continuous time (time windows):** each AGV books J for a real interval: A from 8 to 11 s, B from 20 to 23 s. The intervals do not overlap, so both drive without stopping. If B were due at 9 s, the planner would make B wait about 2 s before J. This is the most accurate approach, but it costs more to compute and goes stale as soon as an AGV is delayed.
  - **No time at all (rules and locking):** each AGV gets its plain shortest path, ignoring the others. While driving, an AGV must lock J (and the segments around it) before entering. If J is locked, it stops and waits. This is cheap and robust to delays, but AGVs stop more often, and deadlocks must be prevented by layout rules or a supervisor.

  The third approach is common in practice. Many industrial systems use traffic rules defined by hand at installation, give each AGV its shortest path, and resolve conflicts by stopping AGVs at run time ([Pratissoli et al., 2024](https://iris.unimore.it/bitstream/11380/1310366/1/Paper_Traffico_T_ASE.pdf)). The trade-off is throughput. In that paper's 8-hour factory test, a time-aware planner completed more than 340 missions, versus about 130 for the company's rule-based software, which could coordinate only six AGVs. A common middle ground is to plan with time only a short window ahead and replan often, as RHCR does (see Lifelong MAPF below).
- **Footprint.** A point robot occupies one node or edge. A real AGV with a load has a footprint, so two edges that cross or pass close together can conflict. FMSs handle this with **conflict sets**: groups of nodes and edges that only one AGV may hold at a time.
- **Resources.** Treating nodes, edges and zones as lockable *resources* with *time windows* ("AGV 3 holds edge 12→13 from 40 s to 46 s") is the bridge between graph theory and real traffic control.

## Task allocation: formal models

AGV transport is usually the easiest MRTA class in theory and still NP-hard in practice: each AGV carries one load at a time, each order needs one AGV, and AGVs get queues of future orders.

### The MRTA taxonomy

[Gerkey and Matarić (2004)](https://cse-robotics.engr.tamu.edu/dshell/cs689/papers/gerkey04formal.pdf) classify allocation problems on three axes:

| Axis | Option A | Option B | Typical AGV case |
| --- | --- | --- | --- |
| Robot capacity | **ST**: single-task robots (one task at a time) | **MT**: multi-task robots | ST (one pallet), MT for multi-tote robots |
| Task needs | **SR**: single-robot tasks | **MR**: multi-robot tasks (team lifts) | SR |
| Planning horizon | **IA**: instantaneous assignment (match free robots to open tasks now) | **TA**: time-extended assignment (build a schedule or queue per robot) | IA for simple dispatching, TA for optimization |

ST-SR-IA is a linear assignment problem, solvable exactly in polynomial time with the Hungarian algorithm. ST-SR-TA is a scheduling or vehicle routing problem and is NP-hard. [Korsah, Stentz and Dias (2013)](https://www.ri.cmu.edu/publications/a-comprehensive-taxonomy-for-multi-robot-task-allocation) add a fourth axis, *interrelated utilities*: whether one robot's task cost depends on others' (for example, two AGVs competing for the same narrow aisle). AGV allocation is honestly in that coupled class, because traffic makes travel times depend on everyone else.

### Equivalent operations research models

- **Pickup and delivery problem with time windows (PDPTW):** each order is a pickup node and a delivery node; vehicles have capacity; orders may have due times. This is the closest classic model to AGV dispatching.
- **Dynamic / online PDP:** orders are revealed over time, so you re-solve on a rolling horizon.

### Objectives

Your stated goal, "clear orders as soon as possible", has two standard readings:

```latex
\text{Makespan} = \max_{o \in \text{Orders}} C_o \qquad \text{Total flow time} = \sum_{o \in \text{Orders}} (C_o - r_o)
```

Here C is an order's completion time and r its release (arrival) time. Makespan fits a batch ("finish this wave"). In a continuous stream it never ends, so *throughput* (orders per hour) and *average or tail order lead time* are the usual measures. Choosing between them is one of the first decisions (see Open questions).

### Solution methods, from simple to strong

1. **Dispatching rules:** nearest idle vehicle, first-come-first-served, earliest due date. Instant, robust and easy to explain. They are the baseline every smarter method must beat.
2. **Instantaneous matching:** Hungarian algorithm on a cost matrix (estimated travel time) every time a batch of AGVs or orders is ready.
3. **Market-based / auctions:** AGVs bid their marginal cost for each order. Natural for decentralised designs.
4. **Insertion heuristics and local search:** insert each new order at the cheapest position in some AGV's queue, then improve with swaps or large neighbourhood search (LNS).
5. **Exact optimisation:** mixed-integer programming or constraint programming. Good for small fleets and as a benchmark for heuristics.

## Traffic management: formal models

Traffic management splits into *planning* (find conflict-free paths with timing) and *execution* (keep AGVs safe and moving when timing slips). Most academic work is on planning; most industrial pain is in execution.

**Three layers of traffic control.** In practice the two halves become three layers, and a real system usually stacks two of them:

- **Route planner (layer 1):** plans full timed routes to the goal, before a batch or when re-planning. Best route quality, but plans go stale when timing slips. Examples: CBS, prioritized planning, time-window routing.
- **Windowed planner (layer 2):** plans only the next few steps for all AGVs and repeats every few seconds, like MPC. Near full-route quality at a fraction of the compute. Examples: RHCR, PIBT.
- **Execution rules (layer 3):** lock the next nodes and edges and free them after the AGV passes, so AGVs never collide even when late. Always needed. Examples: TPG/ADG, zone control, node reservation.

Research typically pairs a planner with a TPG/ADG executor; most industrial systems run layer 3 alone with shortest-path routing and hand-written rules, and newer ones add a windowed planner on top. For a continuous order stream, the recommended stack is a windowed planner on top of a reservation executor. Full comparison, evidence and a decision guide: [AGV Traffic Control: Planning Layers and How to Combine Them](../40-traffic-control/layers.md).

### Multi-agent path finding (MAPF)

[Stern et al. (2019)](https://arxiv.org/pdf/1906.08291) is the standard reference for definitions. Classic MAPF: given a graph, and a start and goal node for each of k agents, find a path per agent so no two agents conflict. Time is discrete; each step an agent moves along one edge or waits.

Conflict types you will need:

- **Vertex conflict:** two agents at the same node at the same time.
- **Edge (swap) conflict:** two agents traverse the same edge in opposite directions at the same time. Head-on on a narrow aisle.
- **Following conflict:** an agent enters a node another agent is just leaving. Often forbidden for real vehicles because of braking distance.

Objectives are **sum of costs** (total of all agents' arrival times) or **makespan** (latest arrival). Optimal MAPF is NP-hard for both.

### MAPF solver families

| Family | Idea | Optimality | Scale | Key reference |
| --- | --- | --- | --- | --- |
| Prioritized planning | Plan agents one by one in priority order; each avoids the reserved space-time of higher-priority agents (a *reservation table*) | None; can fail to find a solution | Hundreds to thousands of agents, fast | [Silver (2005), Cooperative Pathfinding (HCA\*, WHCA\*)](https://ojs.aaai.org/index.php/AIIDE/article/view/18726) |
| Conflict-Based Search (CBS) | Plan each agent alone; when two collide, branch: forbid one or the other from that place-time; repeat | Optimal (bounded-suboptimal variants such as ECBS trade quality for speed) | Tens of agents optimal, more with variants | [Sharon et al. (2015)](https://people.engr.tamu.edu/guni/pistar/Papers/CBS-AIJ15.pdf) |
| Rule-based / one-step | Decide only the next move for every agent each tick, with priority inheritance to avoid getting stuck | None, but guarantees every agent eventually reaches its goal on suitable graphs | Thousands of agents in milliseconds | [Okumura et al., PIBT](https://arxiv.org/abs/1901.11282v5) |
| Time-window routing | Each node and edge keeps a list of free time windows; an AGV's route is a shortest path through free windows (prioritized planning in continuous time) | None | Industrial standard for guide-path AGVs | [Vis (2006)](https://ideas.repec.org/a/eee/ejores/v171y2006i1p1-23.html) surveys this line of work |

*Diagram (four MAPF solver families on one example): not included in this Markdown version.*

The four families differ in *when* and *how* a collision gets resolved:

- **Prioritized planning** plans full paths one AGV at a time. Whoever plans later simply works around the earlier plans. It never reconsiders: if the order is bad, a later AGV may find no path at all.
- **CBS** plans all AGVs alone first, then fixes each clash by trying both ways (A yields, or B yields) and searching for the cheapest overall result. It is the only one of the four that guarantees the best plan, which is why it is slow.
- **PIBT** makes no full plan. Every tick it decides only the next move for each AGV, and priorities change so that a waiting AGV eventually gets through. It is very fast but short-sighted.
- **Time-window routing** is prioritized planning with real-time intervals instead of ticks. It is what most industrial AGV systems use.

**Planning ahead vs deciding live.** These methods sit on a scale from "plan every path before anyone moves" to "decide one step at a time while moving", and the same algorithm can often be used either way. If you know model predictive control (MPC), the idea is the same: plan over a horizon, carry out the first part, then plan again from the new state.

- **PIBT** has a horizon of one step. Online, it runs live every tick, like an MPC controller that looks one step ahead. Offline, you simulate the ticks until every AGV arrives and keep the recorded steps as a full plan; research papers often use it this way. Either way it is fast but not optimal, because no step looks further ahead.
- **Time-window routing** makes a full route to the goal for each AGV, but it makes them one at a time as orders arrive, around the time windows already reserved. So each plan is complete, yet the planning happens live, and a delay usually forces the affected routes to be re-planned.
- **Rolling-horizon planning** (RHCR, Li et al. 2021) is the closest match to MPC: plan collision-free paths for the next few steps, carry out only the first ones, then re-plan. A longer horizon gives better plans but costs more computation, the same trade-off as choosing an MPC horizon.

### Lifelong MAPF: the warehouse version

In a warehouse an AGV that reaches its goal immediately gets a new one. This is **lifelong MAPF**, and it is the model that matches your FMS.

- [Ma et al. (2017)](https://arxiv.org/pdf/1705.10868) define **multi-agent pickup and delivery (MAPD)**, which couples task assignment and path finding online, and give decentralised *token passing* algorithms.
- [Li et al. (2021), Rolling-Horizon Collision Resolution (RHCR)](https://arxiv.org/pdf/2005.07371) plan collisions only for the next few time steps and replan every few steps. This scales to roughly 1,000 agents in their warehouse simulations.

### Execution under delays

A MAPF plan assumes perfect timing. Real AGVs accelerate, stop for people and lose Wi-Fi. Executing the plan by *clock time* then causes collisions. Executing it by *order of events* does not.

> Robots may not always execute their move on time due to simulated mechanical or communication delays. Your goal is not just to find a path, but to create a robust Execution Policy that keeps the fleet moving smoothly even when individual robots fall behind.

That is how the [League of Robot Runners](https://www.leagueofrobotrunners.org/) 2026 execution track puts it: a good execution policy stays safe when a robot is late and keeps the rest of the fleet moving.

**Keeping AGVs apart at run time.** All three methods below work while the AGVs drive, and none of them chooses routes. The difference is who decides which AGV passes a shared node first: a planner, ahead of time (TPG, ADG), or whoever reserves it first (zone control).

- **Temporal plan graph (TPG):** [Hönig et al. (2016)](https://ojs.aaai.org/index.php/ICAPS/article/view/13796) turn a MAPF plan into a graph of precedence constraints: "AGV 2 may enter node 12 only after AGV 5 has left it." Any delay is then safe, because the *ordering* of agents at each place is preserved. The planner (for example CBS) has already chosen the routes and the order at each shared node, free of collisions and deadlocks; the TPG only enforces that order.
- **Action dependency graph (ADG):** [Hönig et al. (2019)](https://act.usc.edu/publications/Hoenig_RAL2019.pdf) apply the same idea to persistent warehouse execution with feedback from the robots, staying collision- and deadlock-free under delays. [Berndt et al. (2020)](https://arxiv.org/abs/2010.05254) go further and re-order the ADG online, so a delayed AGV can yield instead of holding everyone up.
- **Rolling node reservation (zone control):** common in industrial FMSs. Each AGV reserves the next few nodes and edges on its route and releases each node once it has passed; only one AGV can hold a node at a time. Unlike TPG/ADG, the order at each node is first come, first served. With a timed plan on top, a delay can let the "wrong" AGV reserve first, so the planned order flips and the plan's deadlock-freedom can be lost; this is the problem TPG was invented to solve. Many zone-control systems have no higher planner at all, only shortest routes. Then there is no plan to break, but deadlock-freedom must come from the locking rule itself, for example never granting a reservation that would close a cycle of AGVs waiting on each other. VDA 5050's base (the released part of a route) plays the same role as the reservation window.

The practical upshot: plan with timing, execute with ordering. In VDA 5050 terms, the FMS releases the next node to an AGV (extends its base) only when the ADG dependencies for that node are satisfied.

### Deadlocks

A deadlock is a cycle of AGVs each waiting for a resource another holds, such as two AGVs head-on in a one-lane aisle. There are three strategies:

1. **Prevent by design:** one-way lanes, enough passing places, and keeping parking off main routes.
2. **Avoid by planning:** only release a route if the AGV can reach a safe spot afterwards; TPG/ADG execution of a conflict-free plan preserves this.
3. **Detect and recover:** detect cycles in the wait-for graph and back one AGV out. It is a last resort, and real FMSs still need it for failures.

## How the two core features interact

Allocation needs travel times, but travel times depend on traffic, and traffic depends on allocation. This circular dependency is the central design problem of an FMS.

A concrete example: the nearest idle AGV to an order is 20 m away, but the only route passes through a congested aisle; a second AGV 40 m away has a clear path and arrives sooner. An allocator using straight-line or empty-floor distance picks the wrong vehicle.

There are three common ways to handle the loop, from loosely to tightly coupled:

| Approach | How it works | Pros | Cons |
| --- | --- | --- | --- |
| **Sequential (decoupled)** | Allocate using empty-floor shortest-path times; then plan traffic for the chosen assignment | Simple; each module testable alone; industry default | Allocation ignores congestion, so makespan suffers in dense fleets |
| **Iterative feedback** | Allocate, plan traffic, feed realised or predicted delays back into the cost matrix (for example congestion-weighted edges), re-allocate | Moderate complexity; captures most of the benefit | No optimality guarantee; needs tuning |
| **Joint optimisation** | Search over assignments and paths together | Best quality on small instances | Hard to scale; complex to implement |

Joint methods to know: [CBS-TA (Hönig et al., 2018)](https://act.usc.edu/publications/Hoenig_AAMAS2018b.pdf) extends CBS to also search over task assignments optimally, and MAPD token passing ([Ma et al., 2017](https://arxiv.org/pdf/1705.10868)) lets each agent pick a task only if it can also plan a conflict-free path to it.

Two more interactions matter at run time:

- **Reassignment.** If an AGV is delayed, it may be better to give its not-yet-started order to another AGV. Allowing this improves throughput but complicates execution and WMS status reporting.
- **Idle AGVs are traffic.** An AGV without a task still occupies a node. Parking and charging decisions belong to allocation, but their main effect is on traffic.

## Key trade-offs

Every FMS design sits somewhere on three axes. For a learning project, the left column is the safer starting point; the right column is where interesting experiments live.

| Axis | Option A | Option B | What decides it |
| --- | --- | --- | --- |
| Control | **Centralized:** one planner sees everything and decides for all AGVs | **Decentralized:** AGVs negotiate (auctions, token passing, local rules) | Centralized gives better plans and easier guarantees; decentralized tolerates network loss and scales further. Most industrial FMSs are centralized with some on-vehicle autonomy. |
| Timing | **Offline:** plan a whole batch of known orders before running | **Online:** decide as orders arrive, replanning continuously | Warehouses are online. Offline solvers are still useful as an upper bound and for wave-based picking. |
| Solution quality | **Optimal / bounded-suboptimal:** CBS, MILP | **Fast and scalable:** prioritized planning, PIBT, dispatching rules | A plan computed in 5 s for a world that changes every 1 s is already stale. Real systems prefer good answers fast, with replanning. |

Two smaller trade-offs recur everywhere:

- **Planning horizon length.** Planning further ahead finds better routes but costs more compute and is wrong more often. RHCR's answer is to resolve conflicts only for a short window, then replan.
- **Release length (base length in VDA 5050).** Releasing long route segments gives smooth, fast driving; short segments give the FMS more control and safety, at the cost of more stops.

## Reference architecture and learning path

A small, modular architecture lets you swap algorithms one at a time and measure the difference. It also mirrors how commercial FMSs are built.

*Diagram (reference FMS architecture · 6 modules, 2 feedback loops): not included in this Markdown version.*

The allocator and planner exchange travel-time estimates (the two-way arrow), and everything reads live fleet state, so both core features see delays as they happen.

A suggested build order, where each step produces something you can run and measure:

1. **Map and simulator.** A grid or small graph, discrete time, AGVs that move one edge per tick. Single-AGV A\* routing.
2. **Many AGVs, simple everything.** Nearest-idle-vehicle dispatching plus prioritized planning with a reservation table. Measure throughput and count deadlocks.
3. **Robust execution.** Inject random delays; add an action dependency graph so the plan stays safe. Compare against clock-based execution.
4. **Better allocation.** Hungarian matching, then insertion heuristics with congestion-aware travel times. Measure the throughput gain over step 2.
5. **Lifelong traffic.** Continuous order stream, rolling-horizon replanning; implement CBS or PIBT and compare against prioritized planning.
6. **Realism.** Continuous time, vehicle footprints and conflict sets, charging, and a VDA 5050 interface to the simulator.

## Open questions to decide next

These decisions shape everything after them. The first three matter most; a reasonable default is given for each so you can disagree with something concrete.

**Scope and objective**

- [ ] **What does "clear orders ASAP" mean?** Makespan of a batch, throughput of a continuous stream, or average/tail order lead time? Default: continuous stream, measure throughput and 95th-percentile lead time.
- [ ] **Fleet and floor size to target?** For example 10 AGVs on a 30×30 grid versus 100 AGVs on a real warehouse layout. Default: start around 10–20, design for 100.
- [ ] **Order types?** Single pickup-and-drop only, or also multi-stop, team lifts, priorities and due times? Default: single pickup-and-drop with a priority field.

**World model**

- [ ] **Map representation?** Grid with discrete time, or a guide-path graph with continuous time and footprints? Default: grid first, graph later.
- [ ] **Vehicle model?** Point robots that rotate in place, or vehicles with acceleration, turning radius and a load footprint?
- [ ] **Charging and parking in scope for version 1?**

**Architecture**

- [ ] **Centralized or decentralized control?** Default: centralized.
- [ ] **Allocation and traffic coupling?** Sequential, iterative feedback or joint? Default: sequential first, then iterative feedback as an experiment.
- [ ] **Interface standard?** Adopt VDA 5050 message shapes for the FMS ↔ AGV link from the start, or a simplified internal protocol?

**Tooling and evaluation**

- [ ] **Simulation:** build a custom simulator, or use an existing one? How will experiments be reproduced (seeds, scenarios)?
- [ ] **GUI:** a 2D live map of AGVs and reservations, a metrics dashboard, or both?
- [ ] **Language and stack:** for example Python for fast experiments, or Rust, C++ or Go for performance.
- [ ] **Non-functional requirements:** replanning time budget (for example under 1 s), fault handling when an AGV drops offline, logging and replay.

## References

If you read only three, start with Stern et al. (MAPF vocabulary), Gerkey and Matarić (allocation vocabulary) and Hönig et al. 2019 (robust execution in warehouses).

**Interfaces and industry**

- [VDA 5050 Version 3.0 release (VDA, April 2026)](https://www.vda.de/en/press/press-releases/2026/260421_PM_VDA_5050_EN)
- [Wurman, D'Andrea and Mountz (2008), Coordinating Hundreds of Cooperative, Autonomous Vehicles in Warehouses (Kiva Systems)](https://ojs.aaai.org/index.php/aimagazine/article/view/2082)
- [Vis (2006), Survey of research in the design and control of automated guided vehicle systems](https://ideas.repec.org/a/eee/ejores/v171y2006i1p1-23.html)

* [Pratissoli et al. (2024), Hierarchical Traffic Management of Multi-AGV Systems with Deadlock Prevention Applied to Industrial Environments](https://iris.unimore.it/bitstream/11380/1310366/1/Paper_Traffico_T_ASE.pdf)

**Task allocation**

- [Gerkey and Matarić (2004), A formal analysis and taxonomy of task allocation in multi-robot systems](https://cse-robotics.engr.tamu.edu/dshell/cs689/papers/gerkey04formal.pdf)
- [Korsah, Stentz and Dias (2013), A comprehensive taxonomy for multi-robot task allocation](https://www.ri.cmu.edu/publications/a-comprehensive-taxonomy-for-multi-robot-task-allocation)

**Multi-agent path finding**

- [Stern et al. (2019), Multi-Agent Pathfinding: Definitions, Variants, and Benchmarks](https://arxiv.org/pdf/1906.08291)
- [Silver (2005), Cooperative Pathfinding](https://ojs.aaai.org/index.php/AIIDE/article/view/18726)
- [Sharon et al. (2015), Conflict-based search for optimal multi-agent pathfinding](https://people.engr.tamu.edu/guni/pistar/Papers/CBS-AIJ15.pdf)
- [Okumura et al., Priority Inheritance with Backtracking (PIBT)](https://arxiv.org/abs/1901.11282v5)
- [Ma et al. (2017), Lifelong Multi-Agent Path Finding for Online Pickup and Delivery Tasks](https://arxiv.org/pdf/1705.10868)
- [Li et al. (2021), Lifelong Multi-Agent Path Finding in Large-Scale Warehouses](https://arxiv.org/pdf/2005.07371)
- [Hönig et al. (2018), Conflict-Based Search with Optimal Task Assignment](https://act.usc.edu/publications/Hoenig_AAMAS2018b.pdf)

**Execution under delays**

- [Hönig et al. (2019), Persistent and Robust Execution of MAPF Schedules in Warehouses](https://act.usc.edu/publications/Hoenig_RAL2019.pdf)

* [Hönig et al. (2016), Multi-Agent Path Finding with Kinematic Constraints](https://ojs.aaai.org/index.php/ICAPS/article/view/13796)
* [Berndt et al. (2020), A Feedback Scheme to Reorder a Multi-Agent Execution Schedule by Persistently Optimizing a Switchable Action Dependency Graph](https://arxiv.org/abs/2010.05254)
