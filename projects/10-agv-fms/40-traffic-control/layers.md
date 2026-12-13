# AGV Traffic Control: Planning Layers and How to Combine Them

Dec 5, 2026 · @Cylos

## Summary

Traffic control for a fleet of automated guided vehicles (AGVs) usually has three layers:

1. A **route planner (global planner)** works out each vehicle's whole route to its goal, once or whenever it re-plans.
2. A **windowed planner (local planner)** makes only the next few steps collision-free and repeats this every few seconds.
3. **Execution rules/policies** decide, while vehicles drive, whether each one may enter the next piece of floor. This is the only layer that keeps vehicles apart when real timing differs from the plan.

**Note on this split.** These three layers are a framing used in this doc, not a standard taxonomy. The pieces are standard: research separates planning from execution (for example, plans run through a TPG or ADG \[13\]\[14\]), and lifelong MAPF separates full-horizon from windowed planning \[7\]. Other sources group things differently, such as global vs local planning, offline vs online, or centralized vs decentralized, and industrial vendors rarely name layers at all. Treat the three layers as a working map for comparing methods, not as official terms.

Research systems and newer industrial systems pair a planner (layer 1 or 2) with execution rules (layer 3). Many older industrial systems run layer 3 alone, with simple shortest-path routing and hand-written rules.

**Recommendation for our FMS:** a central windowed planner that re-plans every few seconds, feeding a reservation-based execution layer that locks nodes and edges in the order the plan chose. Add a deadlock detector and congestion-aware task assignment. Build the execution layer first (it is the safety floor and a rules-only baseline), then add the planner, then move to the graph roadmap and scale toward 100 vehicles.

Numbers in brackets, such as \[7\], point to the Sources list at the end.

## The three layers

Some terms first. **Collision-free** means no two vehicles occupy the same place at the same time. A **deadlock** is a circle of vehicles each waiting for the next, so none can move. **Multi-agent path finding (MAPF)** is the academic name for planning collision-free paths for many robots on a shared grid or graph. **Lifelong MAPF** is the version where new tasks keep arriving, like our WMS order stream.

*Diagram (traffic control stack · assignment, two planning layers, execution rules): not included in this Markdown version.*

The planning layers decide how good the routes are. The execution layer decides whether driving is safe. Layer 3 is never optional; layers 1 and 2 are a choice.

### Layer 1: Route planner (full routes)

**What it decides:** a complete, timed route for every vehicle, from where it is to its goal, as a list of (place, time) steps that avoids every other route.&#32;

**When it runs:** offline before a batch of jobs, or again when tasks change or on a timer.

**Guarantees depend on the algorithm.** Conflict-Based Search (CBS) finds the lowest-cost plan and always finds one if it exists \[1\]. Enhanced CBS (ECBS) and Explicit Estimation CBS (EECBS) trade a little quality for speed, keeping cost within a set factor of the best \[2\]. Priority-Based Search (PBS) and plain prioritized planning route vehicles one at a time around routes already booked; they are fast but can miss solutions \[3\]\[4\]. Prioritized planning is guaranteed to succeed in "valid infrastructures", where every vehicle can reach its goal without crossing other vehicles' start and goal spots; typical warehouse layouts qualify \[4\]. The older industrial method of **time-window routing**, where each AGV books free time windows at nodes, is the same idea as prioritized planning \[5\].

**The catch:** all these guarantees hold only if vehicles keep to their planned times. A 2006 review warns that in time-window routing "a small change in the schedule may destroy it completely" \[26\].

**Scale:** full-route search planners top out at a few hundred agents with about 1 second of planning budget \[9\]. An Amazon Robotics study re-planned 50 robots in about 15 seconds \[14\].

### Layer 2: Windowed planner (run time)

**What it decides:** moves for all vehicles, but it only resolves conflicts for the next w steps. It carries out h steps (h no larger than w), then re-plans from the latest positions and goals. This is the same idea as model predictive control (MPC). Rolling-Horizon Collision Resolution (RHCR) is the standard form \[7\]. Windowed Hierarchical Cooperative A\* (WHCA\*) is a 2005 ancestor \[6\]. Priority Inheritance with Backtracking (PIBT) is the extreme case: a one-step window, re-planned every step. A vehicle that blocks a higher-priority one takes on its priority and moves aside \[8\].

**Guarantees are weaker.** RHCR can deadlock if the window is too short \[7\]. PIBT guarantees every vehicle eventually arrives only if every pair of neighboring nodes lies on a loop of three or more nodes, which in practice means no dead-end spurs \[8\]. Like layer 1, this layer assumes vehicles move on time.

**Quality is close to full-route planning.** With 400 agents, a 5-step window lost 1.56% throughput against an unlimited window, while running in 0.61 instead of 1.83 seconds. The unlimited window failed above 700 agents; the 5-step window solved 1,000 \[7\]. The authors' reasoning: far-future paths change anyway as new goals arrive \[7\].

**Competition evidence.** The League of Robot Runners (LoRR) is a competition sponsored by Amazon Robotics, with up to 10,000 agents and 1 second of planning per step. PIBT-family planners won its first two editions. The 2023 winner, WPPL (Windowed Parallel PIBT-LNS), added Large Neighborhood Search (LNS), which improves a plan by re-planning small groups of agents \[9\]. A team using EPIBT, an extended PIBT, won all 2024/25 categories according to its university's news release; we did not check the official leaderboards \[11\]. EPIBT plans 10,000 agents in under 100 milliseconds \[10\].

**Why aren't these winners standard in industry?** The competition setting is much easier than a real floor:

1. **Idealized world.** A uniform grid with unit moves and perfect timing. Real AGVs turn, accelerate, run late and share narrow two-way corridors, where PIBT is weak \[44\].
2. **No safety layer.** These planners need an execution layer underneath, which the competition did not test until 2026 \[12\].
3. **Different priorities.** Industry values predictable, certifiable, easy-to-debug behavior over a few percent of throughput, and many installations are small (under about 20 AGVs), where rules work well enough \[27\]\[30\].
4. **Unpublished practice.** Some large grid fleets (Amazon, Geek+) do claim planning of this kind, but their production systems are not published \[33\]\[35\].

So these methods are used, mostly in large grid warehouses, but they are not yet the norm in classic AGV plants. Points 1 and 3 are our reading of the evidence, not a finding of any single study.

**Main failure mode: short-sightedness.** The window cannot see congestion beyond it. Fixes include guidance graphs (edge weights that steer traffic, like soft one-way lanes) and temporarily parking some agents. Without parking, WPPL lost 15.7-51.8% of its throughput on dense maps \[9\].

### Layer 3: Execution rules (run time)

**What it decides:** moment to moment, whether a vehicle may enter the next node, edge, segment or zone. It keeps a lock table: a vehicle must get a lock before entering and releases it after leaving. It looks one to a few segments ahead and reacts to each progress report.

The League of Robot Runners 2026 execution track states the goal of this layer well \[12\]:

> Robots may not always execute their move on time due to simulated mechanical or communication delays. Your goal is not just to find a path, but to create a robust Execution Policy that keeps the fleet moving smoothly even when individual robots fall behind.

In other words, an execution policy has two jobs: stay safe when a robot is late (no collisions, no deadlocks), and keep everyone else moving instead of freezing the whole fleet behind one slow robot.

**Two families.** Industry uses **zone control** and **segment reservation**. In zone control, one vehicle at a time may be in a zone and others wait \[26\]. In the Kiva patent (Kiva is now Amazon Robotics), vehicles reserve path segments one at a time, may request the next before finishing the current one, and release on completion or timeout \[31\]. Research uses **precedence graphs** built from a plan, such as the Temporal Plan Graph (TPG) \[13\] and Action Dependency Graph (ADG) \[14\]. These keep the plan's passing order at each location but drop its timing, so a robot enters a cell only after the robot planned to go first has left.

**Guarantees.** Mutual exclusion (one vehicle per lock) prevents collisions however late vehicles run. Deadlock-freedom is not automatic. A precedence graph runs to completion without collisions exactly when it has no cycles and every delay is finite \[18\]. For zone control, deadlock-freedom proofs cover only restricted layouts \[24\]. In practice, deadlocks are handled by layout design (one-way lanes, bypasses, waiting spots) plus detection and recovery \[26\].

**The cost is waiting:** a delayed vehicle holds up everyone ordered behind it. Without disturbances, ADG execution added almost nothing (347.99 seconds executed against 347.38 planned); one intruding obstacle added 5.6% \[19\]. Letting the executor swap passing orders recovers some of the waiting: the bidirectional TPG (BTPG) cut unnecessary waits by 8-20% \[17\], and a switchable ADG cut route completion time by up to 25% in simulation \[16\].

**Not a safety system.** This layer does not replace certified on-board safety sensors. VDA 5050 states that it is not a safety standard \[36\].

## Side-by-side comparison

|  | (1) Route planner | (2) Windowed planner | (3) Execution rules |
| --- | --- | --- | --- |
| What it decides | Timed route for every vehicle to its goal | Collision-free moves for the next few steps | Whether a vehicle may enter the next node, edge or zone now |
| Horizon | To the goal | w steps, e.g. 5-20 \[7\]; PIBT uses 1 \[8\] | Next one to a few segments |
| When it runs | Before a batch, or on task change or timer | Every step or every few seconds | Continuously, on each progress report |
| Re-plan trigger | New task, blocked path, timer, or short action queue \[14\] | Fixed period h (no larger than w), plus new goals \[7\] | Does not plan; reacts to lock releases, delays, timeouts |
| Safety guarantee | Collision-free only if vehicles keep to planned times | Same, and only inside the window | Collision-free regardless of timing; deadlock-free only with an acyclic order graph or a suitable layout \[18\]\[24\] |
| Route quality | Highest: optimal (CBS) or bounded (ECBS) \[1\]\[2\] | Near full-route: a 5-step window within about 1.6-2.9% \[7\] | None on its own; rules-only control did about half the missions of a planner in one plant study \[27\] |
| Compute cost | High, grows fast with fleet size \[9\] | Low to moderate; EPIBT: 10,000 agents in under 100 ms \[10\] | Very low per decision |
| Main failure mode | Plans go stale; re-plans are slow | Short-sightedness: congestion and deadlock beyond the window \[7\]\[9\] | Chains of waiting; deadlock if rules are wrong; hand-tuning effort \[27\]\[28\] |
| Examples | CBS, ECBS, PBS, prioritized planning, time-window routing | WHCA\*, RHCR, PIBT, WPPL, EPIBT | Zone control, Kiva segment reservation, Kollmorgen blockings, VDA 5050 base release and zones, TPG/ADG |

## Common combinations in research

Most MAPF papers assume robots move in lockstep and follow plans perfectly \[14\]. Papers aimed at real robots add an execution layer. Five combinations recur.

### A. Route planner + precedence-graph executor (layers 1 + 3)

**When used:** a fixed batch of jobs with fairly reliable timing. **How:** the plan becomes a TPG or ADG, sometimes with run-time re-ordering of who passes first \[13\]\[16\]\[17\]\[18\]. Planners are often "k-robust", meaning the plan tolerates up to k delays per robot \[15\]. **Evidence:** MAPF-POST, which turns a grid plan into a schedule real robots can follow, ran with 20 and 100 simulated robots and 5 real ones; the 100-robot case took about 6 minutes to process \[13\]. A 2025 re-ordering search took 0.12-0.32 seconds for 110-200 agents \[18\]. k-robust planning did better with small, bounded delays; re-ordering did better with large ones \[16\].

### B. Periodic full re-plan + an executor that keeps robots moving (layers 1 + 3)

**When used:** tens of robots with continuous tasks. **Evidence:** Hönig and colleagues, with Amazon Robotics, re-planned with ECBS plus task assignment while robots kept carrying out already-committed actions. A 50-robot simulation had zero collisions and station utilization of 0.24, against 0.09 for lockstep execution. Each re-plan took about 15 seconds \[14\].

### C. Windowed planner + ADG executor + fallback (layers 2 + 3)

**When used:** continuous tasks; this is the current research mainstream. **Evidence:** in a 50-robot physics simulation, smaller windows generally raised throughput, and the best setup reached 0.305 jobs per second against about 0.20 without windowing \[20\]. The 2026 LSMART testbed runs planners through an ADG, can fall back to PIBT when planning fails, and simulates up to 2,000 robots. Its windowed setup "consistently achieves equal or highest throughput" \[21\].

### D. Windowed or one-step planner alone (layer 2 only)

**When used:** benchmarks that assume perfect execution, such as the LoRR competition \[9\]\[10\]. In 2026 LoRR added random delays and a separate execution track, a sign the field is moving toward combined layers \[12\].

### E. Rules and reservation alone, or trajectory coordination (layer 3 only)

**When used:** classical AGV research with hand-designed routing. **Evidence:** Fanti and colleagues proved deadlock-freedom only for a restricted class of layouts, tested on 9 simulated AGVs \[24\]. A 2020 study of 3-10 AGVs on 6 layouts found that preventing deadlock through rules always gave lower throughput than avoiding it through run-time checks; detection and recovery was about as good as avoidance, and the authors found "no dominant strategy" \[25\]. For free-ranging forklifts, Pecora and colleagues coordinate "critical sections" where paths overlap; this took under 0.5 seconds per cycle for 50 simulated robots and was shown on 2 real forklifts \[23\].

**Evidence gaps.** Physical tests involve about 10 robots at most. No study compares pure reservation with windowed MAPF on the same map. No published data shows how often commercial fleets are delayed, and no paper reports 95th-percentile (p95) lead times.

## Common combinations in industry

Public vendor material is thin and mostly marketing, so vendor claims are marked as such. In every combination, safety comes from a lock layer and throughput comes from what sits above it.

### F. Fixed roadmap, per-vehicle routing, rule-based locks (layer 3 + simple routing)

**What it is:** each vehicle takes its own shortest path; layout design and fixed traffic rules replace layer 1.

**Where used:** manufacturing and pallet handling with stable layouts.&#32;

**Evidence:** in Kollmorgen NDC's single-vehicle planning mode, each vehicle finds its own shortest path, "blockings" prevent collisions, and user-defined "occupied clusters" prevent deadlocks, for up to 120 vehicles (vendor claim) \[30\]. One-way layouts are "very popular in practice" in warehouses and distribution centers \[26\]. Rules are defined by hand at installation and redone after layout changes \[27\].&#32;

### G. The same locks with a rolling-horizon fleet planner on top (layers 2 + 3 + deadlock check)

**Where used:** dense plants with many dead ends, where engineering rules by hand is costly.&#32;

**Evidence:**

- Kollmorgen's fleet-level planning mode "doesn't need clusters or route-dependent rules" to stay deadlock-free, but is capped at 20 vehicles (vendor claim) \[30\].
- **Pratissoli et al. (2024)** compare the authors' hierarchical, horizon-based planner (with deadlock prevention) against a company's rule-based commercial software; it is not a MAPF-vs-rules study. The planner looks 100 seconds ahead, because the longest dead end takes about 80 seconds to drive. It rejects passing orders that form cycles and re-runs every 10 seconds, using about 7 seconds of compute. In an 8-hour simulated shift it completed over 340 missions with 8 AGVs; the commercial software completed about 130 and could coordinate only 6 AGVs. With 6 AGVs each, it was about 250 against 130, roughly 1.9 times as many. One simulated plant, at most 8 AGVs \[27\].
- **Bonetti et al. (2026, with Gruppo TecnoFerrari)** run RHCR with bounded-horizon CBS on continuous roadmaps, with longer horizons in narrow two-way corridors. A "path allocator" allows one vehicle per roadmap element and issues VDA 5050-compatible movement permissions; a deadlock detector triggers re-planning. They report up to 11% more throughput than a conventional rule-based system and other baselines, and a real-plant validation; we could not tell whether the 11% comes from the plant or from simulation \[28\].
- **Signorile et al. (2026, with E80 Group)** say most deployments plan each vehicle "as if it were alone", leaving conflicts to priority rules and segment reservation. On industrial roadmaps with installed fleets of up to 21 AGVs, an optimal CBS variant did not reliably reach the operating fleet size, while a priority-based solver solved most cases within 30 seconds \[29\].

### H. Grid goods-to-person: central planning + server-granted reservations (layer 1 or 2 + layer 3)

**Where used:** e-commerce distribution centers with hundreds to thousands of robots. **Evidence:** the Kiva patent describes central route planning with segment reservation \[31\]. The 2008 Kiva paper describes A\* on a grid weighted at design time, a central job manager, and 500 or more vehicles for a large site \[32\]. Amazon Robotics staff co-authored RHCR \[7\]. Amazon's DeepFleet paper forecasts congestion with learned models and assumes cell reservation in its simulator, but does not describe the production system \[33\]. Amazon says DeepFleet will cut fleet travel time by 10%, with no baseline given (vendor claim) \[34\]. Geek+ claims MAPF for up to 5,000 robots per system and over 15% more throughput (vendor claim) \[35\].

### I. Free-navigating robot fleets: map rules + on-board planning (weak layer 3)

**What it is:** autonomous mobile robots (AMRs) plan their own paths; the fleet manager adds map rules and central task assignment. **Where used:** existing sites shared with people.&#32;

**Evidence (vendor statements):** OTTO describes speed limits, stop signs, one-way zones and queueing points \[40\]. KUKA describes real-time re-planning and zone control \[41\]. MiR supports up to 100 robots with "dynamic prioritization" \[42\]. None publishes a reservation method.

### Interoperability layers: VDA 5050 and Open-RMF

**VDA 5050** standardizes communication between a master control and vehicles. It covers traffic-control mechanisms but explicitly leaves out routing, priority, congestion and deadlock logic \[36\]. Its main lever is the **base/horizon split**. The base is the nodes and edges already released: the vehicle may drive them and must stop at the last one (the "decision point") unless the base is extended. A released base cannot be taken back, while the horizon is an advisory preview that may change \[36\]. So the master control must reserve before releasing, which makes base release a look-ahead reservation layer.

Version 3.0, announced in April 2026, adds **zones** for free-navigating robots \[37\]. BLOCKED zones may not be entered. RELEASE zones need a granted, leased request; a robot must hold grants for all overlapping zones and must never enter without an answer. COORDINATED\_REPLANNING zones need approval for path changes. DIRECTED and BIDIRECTED zones set one-way or two-way travel, and SPEED\_LIMIT, PRIORITY and PENALTY zones shape speed and route costs. Robots also share their planned paths \[36\]. We found no shipping product verified to implement these zones yet.

**Open-RMF** (Open Robotics Middleware Framework) serves mixed-vendor sites and buildings such as hospitals. It keeps a shared schedule of each fleet's predicted routes. When it finds a conflict, fleets propose alternatives and a third-party "judge" picks one. Fleets connect with full control, "traffic light" control (pause and resume only) or read-only status; fleets with no interface make deadlocks likely \[38\]. No formal guarantees are claimed. In 2026 the maintainer said its motion models underestimate congestion delays and recommended one-way lanes and run-time lane closure; the discussion left open whether locks should be released on timeout or on confirmed clearance \[39\].

**Evidence gap.** We found no measured before-and-after field throughput and no market-share data for any of these combinations.

## Decision guide

Find the rows that match your situation. Where they disagree, the stricter safety need wins.

| Condition | Recommended combination | Why |
| --- | --- | --- |
| Up to about 20 vehicles, sparse and stable layout | Rules plus reservation (F), or periodic route planner plus reservation (B) | Compute is trivial; rules cope at low density |
| Dense layout with dead ends | Planner on top of reservation, with a cycle check (G) | Rules-only did about half the missions at equal fleet size \[27\] |
| About 20-100 vehicles on a roadmap | Windowed planner plus reservation executor (C, G) | With turning modeled, prioritized planning and LNS succeed only up to about 50-100 agents in 10 s \[44\]; vendor fleet-level planning stops at 20 \[30\] |
| Hundreds to thousands on a uniform grid | PIBT-family planner, guidance weights, LNS (H) | Only this family meets 1 s per step at 10,000 agents; guidance gave about 3-4 times the throughput on a dense map \[9\]\[10\] |
| Roadmap with narrow two-way corridors | Horizon covering the longest single-lane drive; one-way lanes; cycle check | Used by both industrial planners \[27\]\[28\]; PIBT is weak in one-cell-wide corridors \[44\] |
| Free navigation, no fixed paths | VDA 5050 v3.0 zones or critical-section coordination | Locks areas rather than edges \[36\]\[23\] |
| Batch of known jobs | Route planner plus TPG/ADG (A) | Plans stay valid, so optimality pays off \[13\]\[15\] |
| Continuous order stream | Windowed planner re-planning every few seconds (C) | A 5-step window is within about 3%, a 10-step window within 0.5%, of full-route throughput \[7\] |
| Reliable timing, small delays | k-robust planning plus ADG | Did better than re-ordering for small, bounded delays \[16\] |
| Frequent or long delays, humans nearby | Reservation executor plus switchable passing orders or event-triggered re-planning | Cut waiting or completion time by 8-25% in simulation \[16\]\[17\] |
| Mixed vendors | VDA 5050 master control, or Open-RMF at traffic-light level | Standard ways to control other vendors' fleets \[36\]\[38\] |
| Compute budget | Tight: prioritized planning or PIBT. Generous: windowed PBS or ECBS plus LNS | Trades speed against plan quality inside the window \[4\]\[7\]\[8\]\[9\] |

## Recommendation for our FMS

This uses the project specs Cylos confirmed on 2026-12-05: a continuous order stream measured by throughput, 10-20 AGVs to start (designed for 100), single pickup-and-drop orders with a priority field, a grid map, centralized control, and differential-drive AGVs that rotate in place, with acceleration and a load/body footprint. Because rotation and acceleration are in the vehicle model from the start, the planner should account for turn and acceleration time from stage 1, not only in stage 3 \[22\]\[44\]. Change the inputs and the decision guide above may point elsewhere.

**The stack, in five parts:**

1. **Task assignment** that scores travel time, a congestion penalty and order age.
2. **A central windowed planner** in the RHCR style. Solver: prioritized planning with Safe Interval Path Planning (SIPP, a single-vehicle search over free time intervals), or windowed PBS. Window of about 10-20 steps, or enough to cover the longest single-lane stretch. Re-plan every 1-5 seconds and on events, within a hard time budget.
3. **A reservation executor** that grants node and edge locks in the plan's passing order (ADG style), releases a few nodes ahead, and frees a lock only on confirmed exit.
4. **A deadlock detector** with a recovery rule.
5. **One-way lanes or guidance weights** in dense areas.

**Why this stack:**

- A continuous order stream makes far-future plans stale, and windowed planning matches full-route throughput at a fraction of the compute \[7\].
- The 100-vehicle target makes optimal full-route planners impractical on real roadmaps \[29\]\[44\].
- Planning above locks beats rules alone: about 1.9 times the missions at equal fleet size in one study \[27\], and up to 11% more throughput in another \[28\].
- The executor makes safety independent of timing, so the planner can be swapped and compared freely, which suits a learning project.
- It matches where industry \[27\]\[28\]\[30\] and research \[20\]\[21\] are heading. Open-RMF is unnecessary unless other vendors' fleets share the floor.

**About p95 lead time:** no source we found measured it (the time within which 95% of orders finish). Our inference is that long tails come from chains of waiting, deadlocks and orders being passed over. That is why the stack includes a deadlock detector and order age, and later adds switchable passing orders.

### Stage 1: safety floor and rules-only baseline

Simulate a grid with 10-20 AGVs. Each vehicle follows its own shortest path. The executor locks the next 2-3 nodes and edges, and a vehicle waits if one is held. Add one-way lanes and a wait-for-graph cycle check, with a simple recovery in which the lowest-priority vehicle backs off to a free cell. Use greedy nearest-task assignment and inject random delays.

**Measure:** throughput (orders per hour), median (p50) and p95 lead time from WMS release to completion, wait time per vehicle, deadlocks per hour, and lock hold times. The LoRR start kit is a useful grid testbed and has supported delays since 2026 \[45\]\[12\].

### Stage 2: add the windowed planner

The planner's output becomes passing orders for the same executor. If the planner overruns its budget, keep executing the last valid plan (LoRR's simulator freezes every agent when that happens \[45\]). Add a PIBT-style fallback, and congestion-aware assignment with a cap on re-assignments, since frequent task swaps caused thrashing in one study \[43\].

**Measure:** the gain over stage 1 on the same random seeds, 99th-percentile planner runtime, overruns, re-plans per minute, and results across a sweep of window length and re-plan period.

### Stage 3: graph roadmap and scaling to 100

Set the horizon to cover the longest single-lane corridor and add guidance weights. Model turning and acceleration; modeling rotation cut execution time by 27-33% in one study \[22\]. Allow switchable passing orders at chosen locations \[17\] and consider parking surplus vehicles \[9\]. Use a VDA 5050-style base/horizon interface for real vehicles \[36\].

**Measure:** throughput against fleet size (to find where adding vehicles stops helping), p95 at several delay levels, and planner time at 100 vehicles.

### Key risks

| Risk | Mitigation |
| --- | --- |
| Short windows can deadlock \[7\] | Deadlock detector; horizons as long as corridors |
| Planning 100 vehicles with realistic motion may overrun the budget \[20\]\[44\] | Anytime solver with a fallback |
| A wrong motion model causes extra waiting at locks \[22\] | Model turning and acceleration |
| Releasing a lock on timeout is not confirmed clearance \[39\] | Release only on confirmed exit |
| Grid-tuned methods may struggle in narrow roadmap corridors \[44\] | Re-test after moving to the roadmap |
| Too many active vehicles reduce throughput \[9\] | Find the saturation point; park surplus vehicles |

The literature offers no p95 data and no head-to-head test of reservation against windowed planning, so our own measurements will be the main evidence.

## Sources

Researched on 2026-12-05. Vendor material is marked as vendor claims in the text. Four formal titles (3, 4, 15, 32) were completed from background knowledge and are worth checking.

1. Sharon, Stern, Felner, Sturtevant. "Conflict-based search for optimal multi-agent pathfinding." Artificial Intelligence, 2015. [Link](https://people.engr.tamu.edu/guni/pistar/Papers/CBS-AIJ15.pdf)
2. Li, Ruml, Koenig. "EECBS: A bounded-suboptimal search for multi-agent path finding." AAAI, 2021. [Link](https://arxiv.org/abs/2010.01367v2)
3. Ma, Harabor, Stuckey, Li, Koenig. "Searching with consistent prioritization for multi-agent path finding" (PBS). AAAI, 2019. [Link](https://idm-lab.org/bib/abstracts/Koen19a.html)
4. Čáp, Novák, Kleiner, Selecký. "Prioritized planning algorithms for trajectory coordination of multiple mobile robots." IEEE T-ASE, 2015. [Link](https://ar5iv.labs.arxiv.org/html/1409.2399)
5. Kim, Tanchoco. "Conflict-free shortest-time bidirectional AGV routeing." Int. J. Production Research, 1991. [Link](https://scilit.com/publications/05c93949fa251464002cd37b13b166c3)
6. Silver. "Cooperative pathfinding." AIIDE, 2005. [Link](https://ojs.aaai.org/index.php/AIIDE/article/view/18726)
7. Li, Tinka, Kiesel, Durham, Kumar, Koenig. "Lifelong multi-agent path finding in large-scale warehouses" (RHCR). AAAI, 2021. [Link](https://arxiv.org/pdf/2005.07371v2.pdf)
8. Okumura, Machida, Défago, Tamura. "Priority inheritance with backtracking for iterative multi-agent path finding" (PIBT). IJCAI 2019 / AIJ 2022. [Link](https://arxiv.org/abs/1901.11282v5)
9. Jiang, Zhang, Veerapaneni, Li. "Scaling lifelong multi-agent path finding to more realistic settings: research challenges and opportunities." SoCS, 2024. [Link](https://arxiv.org/html/2404.16162v1)
10. Yukhnevich, Andreychuk. EPIBT (extended PIBT for lifelong MAPF with rotations). arXiv 2511.09193, 2025. [Link](https://arxiv.org/html/2511.09193v2)
11. HSE University. News release on its team's League of Robot Runners win. 2025. [Link](https://www.hse.ru/en/news/1027107039.html)
12. League of Robot Runners organizers. "LoRR 2026 call for participation." 2026. [Link](https://groups.google.com/g/ai-robotics/c/BSUwmuf42Po)
13. Hönig et al. "Multi-agent path finding with kinematic constraints" (TPG, MAPF-POST). ICAPS, 2016. [Link](https://ojs.aaai.org/index.php/ICAPS/article/download/13796/13645)
14. Hönig, Kiesel, Tinka, Durham, Ayanian. "Persistent and robust execution of MAPF schedules in warehouses" (ADG). IEEE RA-L, 2019. [Link](https://whoenig.github.io/publications/2019_RA-L_Hoenig.pdf)
15. Atzmon, Stern, Felner, Wagner, Barták, Zhou. "Robust multi-agent path finding and executing." JAIR, 2020. [Link](https://www.jair.org/index.php/jair/article/download/11734/26570/23144)
16. Berndt, van Duijkeren, Palmieri, Kleiner, Keviczky. "Receding horizon re-ordering of multi-agent execution schedules." arXiv 2312.04190, 2023. [Link](https://arxiv.org/pdf/2312.04190)
17. Su, Veerapaneni, Li. "Bidirectional temporal plan graph." AAAI, 2024. [Link](https://arxiv.org/html/2401.00315)
18. Jiang, Lin, Li. "Speedup techniques for switchable temporal plan graph optimization." AAAI, 2025. [Link](https://arxiv.org/html/2412.15908)
19. Zahrádka et al. "Should I replan?" arXiv 2604.25567, 2026. [Link](https://arxiv.org/pdf/2604.25567)
20. Varambally, Li, Koenig. "Which MAPF model works best for automated warehousing?" SoCS, 2022. [Link](https://par.nsf.gov//servlets/purl/10350625)
21. Yan et al. LSMART (lifelong MAPF testbed with realistic execution). AAAI, 2026. [Link](https://arxiv.org/html/2602.15721v1)
22. Yan et al. Planner trade-offs under realistic execution. arXiv 2512.09736, 2026. [Link](https://arxiv.org/html/2512.09736v2)
23. Pecora et al. "A loosely-coupled approach for multi-robot coordination, motion planning and control." ICAPS, 2018. [Link](https://ojs.aaai.org/index.php/ICAPS/article/download/13923/13772)
24. Fanti, Mangini, Pedroncelli, Ukovich. "A decentralized control strategy for the coordination of AGV systems." Control Engineering Practice, 2018. [Link](https://iris.poliba.it/retrieve/dd89f8a6-8270-ccdd-e053-6605fe0a1b87/Post_Print.pdf)
25. Müller, Lang, Ulrich, Reggelin, Reyes-Rubiano. Deadlock-handling strategies for AGV systems. Winter Simulation Conference, 2020. [Link](https://informs-sim.org/wsc20papers/149.pdf)
26. Le-Anh, De Koster. "A review of design and control of automated guided vehicle systems." EJOR, 2006 (working paper 2004). [Link](https://repub.eur.nl/pub/1323/ERS%202004%20030%20LIS.pdf)
27. Pratissoli, Brugioni, Battilani, Sabattini. "Hierarchical traffic management of multi-AGV systems with deadlock prevention applied to industrial environments." IEEE T-ASE, 2024. [Link](https://iris.unimore.it/bitstream/11380/1310366/1/Paper_Traffico_T_ASE.pdf)
28. Bonetti, Proia, Guidetti, Sabattini. "A traffic management system for large and heterogeneous vehicles in narrow industrial environments." IJRR / arXiv 2609.10400, 2026. [Link](https://arxiv.org/pdf/2609.10400)
29. Signorile et al. (Politecnico di Bari, E80 Group, UC Irvine). MAPF on industrial AGV roadmaps. arXiv 2611.30874, 2026. [Link](https://arxiv.org/pdf/2611.30874)
30. Kollmorgen. "System Manager NG datasheet." 2026. [Link](https://www.kollmorgen.com/en-us/products/autonomous-mobile-solutions/system-manager-ng-datasheet)
31. Kiva Systems (now Amazon). US Patent 7,873,469. 2011. [Link](https://patents.google.com/patent/US7873469)
32. Wurman, D'Andrea, Mountz. "Coordinating hundreds of cooperative, autonomous vehicles in warehouses." AI Magazine, 2008. [Link](https://www.dcsc.tudelft.nl/~sc4081/2018/assign/pap/robert_kiva_paper.pdf)
33. Amazon Robotics. DeepFleet. arXiv 2508.08574, 2025. [Link](https://arxiv.org/pdf/2508.08574v2)
34. Amazon. Announcement of its one-millionth robot and DeepFleet. About Amazon, 2025. [Link](https://www.aboutamazon.com/news/operations/amazon-million-robots-ai-foundation-model)
35. Geek+. "Advanced RMS" (blog). 2024. [Link](https://www.geekplus.com/resources/robotics-blogs/geekplus-advanced-rms)
36. VDA. VDA 5050 specification, version 3.0.x (GitHub). 2026. [Link](https://github.com/VDA5050/VDA5050/blob/main/VDA5050_EN.md)
37. VDA. Press release on VDA 5050 version 3.0. 2026. [Link](https://www.vda.de/en/press/press-releases/2026/260421_PM_VDA_5050_EN)
38. Open Robotics. "Programming multiple robots with ROS 2: RMF Core overview." Undated. [Link](https://osrf.github.io/ros2multirobotbook/rmf-core.html)
39. Open Robotics Discourse. "Congestion-aware traffic planning for dense and narrow industrial environments." 2026. [Link](https://discourse.openrobotics.org/t/congestion-aware-traffic-planning-for-dense-and-narrow-industrial-environments/57410)
40. OTTO Motors. "Keep traffic flowing" (blog). 2020. [Link](https://ottomotors.com/blog/keep-traffic-flowing)
41. KUKA. "KUKA.AMR Fleet" product page. 2026. [Link](https://www.kuka.com/amr-fleet)
42. Mobile Industrial Robots. "MiR Fleet" product page. 2026. [Link](https://mobile-industrial-robots.com/products/software/mir-fleet)
43. Zhang et al. Flow-based task assignment for lifelong MAPF. arXiv 2508.05890, 2025. [Link](https://arxiv.org/html/2508.05890v1)
44. Nagai, Okumura. "From gridworlds to warehouses: adapting lightweight one-shot MAPF for AGVs." arXiv 2605.15799, 2026. [Link](https://arxiv.org/pdf/2605.15799)
45. Chan et al. "League of Robot Runners" system demonstration. ICAPS, 2024. [Link](https://shchan13.github.io/files/ChanICAPS24.pdf)
