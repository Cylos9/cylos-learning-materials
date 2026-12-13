# AGV Parking Locations: A Reference

Dec 7, 2026 · @Cylos

A park location is where an AGV waits when it has no task. Where you put these spots sets how fast the fleet answers a new order, and whether a waiting vehicle blocks others. This doc covers the general idea, independent of any one system.

## What a park location is

When an AGV finishes a task and no new task is waiting, the fleet manager must decide where the vehicle waits. That place is its park location. The research literature calls the problem idle-vehicle positioning, and the waiting place a dwell point or home location ([Le-Anh & De Koster review](https://repub.eur.nl/pub/1323)).

The review states the goal plainly: parking locations should be chosen to minimise the vehicle's response time to new transport requests, or to spread idle vehicles over the layout. A second goal, stressed more in multi-robot planning, is that a waiting vehicle must not block anyone else's route ([Čáp et al. 2015](https://ojs.aaai.org/index.php/ICAPS/article/view/13696)).

Terms you will see:

| Term | Where it is used | Meaning |
| --- | --- | --- |
| Dwell point, home location | Operations research (AGV and AS/RS papers) | The point where an idle vehicle waits. |
| Parking spot, park station | Industry fleet managers, Open-RMF | A map node marked as a legal waiting place. |
| Staging area or staging position | MiR, Yokogawa, many sites | A zone near the work where ready vehicles wait, often with chargers. |
| Non-task endpoint | Multi-agent path finding (MAPF) | A node where an agent may rest forever and that is not a pickup or drop location. |
| Opportunity charging | AGV battery management | Charging during natural idle time, often at the park spot itself. |

Idle-vehicle positioning is a tactical decision. It sits between layout design (where the guide path runs) and real-time control (dispatching and routing), and the review notes it is one of the less studied areas ([Le-Anh thesis](https://repub.eur.nl/pub/6554/)).

## Parking policies

Four static rules are the classic set, from [Egbelu (1993)](https://ideas.repec.org/a/eee/ejores/v71y1993i1p32-44.html) and [Van der Meer (2000)](https://repub.eur.nl/pub/859/EPS-2000-001-LIS%209058920046%20VDMEER.pdf), as summarised by the [Le-Anh & De Koster review](https://repub.eur.nl/pub/1323). A fifth, dynamic positioning, updates the spots as demand changes.

| Policy | What the idle vehicle does | Good for | Watch out for |
| --- | --- | --- | --- |
| Central zone | Drives to one shared parking area, often beside the chargers or the busiest stations. | Simple layouts, charging at the same place, keeping vehicles out of the way. | Long empty trips to far stations; queueing at the zone entrance. |
| Distributed | Drives to one of several dwell points spread over the layout. | Lower and more even response time across the site. | Needs a rule to pick the spot; spots must not sit on through-routes. |
| Stay at drop-off (point of release) | Stops where it delivered and waits there. | No extra travel; good when the next pickup is often nearby. | Blocks the drop station and the aisle in front of it. |
| Circulatory loop | Keeps driving round a loop until it gets an order. | Old single-loop systems; a vehicle is always moving past stations. | Wastes energy, adds traffic; rarely used with modern AMRs. |
| Dynamic positioning | Dwell points are recomputed as the demand pattern shifts (shift change, peaks). | Demand that moves around during the day. | Extra empty moves; needs a demand estimate. |

What the evidence says about choosing among them:

- A good dwell point strategy cuts load waiting time considerably, especially when combined with advance notice of new loads ([Van der Meer 2000](https://repub.eur.nl/pub/859/EPS-2000-001-LIS%209058920046%20VDMEER.pdf)).
- In very busy systems the dwell point rule hardly matters, because vehicles are rarely idle (Chang & Egbelu 1996, in the [review](https://repub.eur.nl/pub/1323)). Parking pays off at low and medium utilisation.
- In a 9-AGV battery plant, spreading idle vehicles with a k-median rule instead of sending each to its nearest park spot cut average waiting time from 136 s to 113 s (about 17%) and delivery time by about 9% ([Lee, Park & Jang 2024](https://informs-sim.org/wsc24papers/cea122.pdf)). The cost was more charging time, from 17.2% to 20.9%, due to the extra driving.
- Placing idle vehicles at response-time-optimal dwell points beat the other positioning rules in simulation on loop layouts ([Lee & Ventura 2001](https://doi.org/10.1080/00207540110054605)).

## How to choose where

Pick spots that are close to where new orders appear, but off the routes other vehicles use. The first part is an optimisation problem; the second is a hard rule.

**Hard rules (a spot that breaks one is not a candidate):**

1. A vehicle parked there must not block any route between two other endpoints. This is the "well-formed" or "valid infrastructure" condition from multi-robot planning: any two parking places must be reachable without crossing another parking place ([Čáp, Vokřínek & Kleiner 2015](https://ojs.aaai.org/index.php/ICAPS/article/view/13696); [Ma et al. 2017](https://arxiv.org/abs/1705.10868)). In practice: side pockets, dead-end spurs or bays beside the aisle, not the aisle itself.
2. It must not be a pickup or drop location that a pending task needs. Ma et al. send an idle agent away from any delivery location of a pending task for exactly this reason.
3. The full vehicle footprint, including any load, must fit with safety clearance. Site safety standards such as ISO 3691-4 set space and escape-route needs ([MiR commissioning guide](https://mirsupport.netlify.app/manuals/guides/commissioning/mfe/plan_solution/evaluate_environment)).
4. The vehicle must be able to leave in the direction it needs. For a differential drive vehicle that can rotate in place, check there is room to turn with the load on.

**Soft criteria (rank the remaining spots):**

- Expected response time to the next pickup, weighted by how often each station requests a vehicle.
- Worst-case response time, if some stations have strict service limits.
- Spread: idle vehicles covering different regions rather than bunching up.
- Low traffic around the spot, so leaving and entering does not disturb flow.
- Closeness to a charger, so parking time can double as charging time.

**Models in the literature.** All of these place dwell points to minimise mean or maximum response time:

| Paper | Layout | Objective | Method |
| --- | --- | --- | --- |
| [Egbelu 1993](https://ideas.repec.org/a/eee/ejores/v71y1993i1p32-44.html) | Loop, one or many vehicles | Max response time | Analytical; best home is at a station (one-way loop) or an arc midpoint (two-way loop) |
| [Hu & Egbelu 2000](https://doi.org/10.1080/002075400189293) | General one-way network | Max or mean response time | Set covering (max), p-median by branch and bound (mean) |
| [Gademann & van de Velde 2000](https://ideas.repec.org/a/eee/ejores/v127y2000i3p565-573.html) | Loop, m vehicles, n stations | Max and mean response time | Polynomial-time algorithms |
| [Bruno, Ghiani & Improta 2000](https://hdl.handle.net/11588/131651) | General | Even coverage, dynamic | k-median heuristic that weights all nodes equally (as described by Lee et al. 2024) |
| [Lee & Ventura 2001](https://doi.org/10.1080/00207540110054605) | One- and two-way loop | Mean response time | Dynamic programming |
| [Ventura & Rieksts 2009](https://doi.org/10.1016/j.ejor.2007.09.014) | One-way loop with vehicle availability limits | Max response time | Dynamic programming |
| [Ventura, Pazhani & Mendoza 2015](https://doi.org/10.1016/j.ijpe.2015.03.007) | General guide paths, grids | Mean or max response time | MILP, plus a genetic algorithm for large cases |

The shared idea: treat stations as demand points weighted by request rate, treat candidate spots as facilities, and solve a facility location problem (p-median for average, p-center or set covering for worst case). On a grid this is cheap to compute with shortest-path distances.

**Static or dynamic.** Static spots are fixed at design time. Dynamic positioning recomputes the best spots when demand changes; Hu & Egbelu re-solve when the ratio of remaining pickups between areas shifts. The [review](https://repub.eur.nl/pub/1323) notes most models cover loop layouts only and ignore real constraints such as safety, congestion and charging, so treat model output as a starting point and check it in simulation.

## Priority: which spot to take

When a vehicle becomes idle, the fleet manager runs a short decision rule. The papers above give the objective; the order below is common engineering practice, combining the literature with how fleet managers such as Open-RMF and OTTO behave. Treat it as a default to test, not a published standard.

1. **Charge first if needed.** If the battery is below the charge threshold, send the vehicle to a free charger. Open-RMF does this with a `recharge_threshold` and a finishing request of `charge`, `park` or `nothing` ([Open-RMF book](https://osrf.github.io/ros2multirobotbook/task_types.html)).
2. **Stay if the current spot is a legal rest spot.** If the vehicle already stands on a parking-capable node that blocks nothing and is not needed by a pending task, staying costs nothing. OTTO lets AMRs park at work endpoints and claims up to 50% less dedicated parking space; a parked AMR that does not fit the next job moves off so another can take it ([OTTO Motors](https://ottomotors.com/blog/software-optimizes-floor-space/)).
3. **Otherwise go to the best free spot by coverage.** Score each free spot by how much it lowers expected response time given where the other idle vehicles already are (the k-median idea). The simplest fallback is the nearest free spot, which [Lee, Park & Jang (2024)](https://informs-sim.org/wsc24papers/cea122.pdf) showed is worse than spreading.
4. **Opportunistic charging as a tie-breaker.** Between two similar spots, prefer one with a charger, and give charger spots to the lowest-battery vehicles.
5. **Overflow last.** A remote overflow area takes vehicles only when all forward spots are full.

Two more priority rules matter when spots compete:

- **Reserve the spot at decision time.** Mark the target spot as taken the moment you assign it, not when the vehicle arrives. Open-RMF users saw two robots head for the same parking or charger waypoint and deadlock; the maintainers' fix was a unique spot per robot ([Open-RMF discussion #515](https://discourse.openrobotics.org/t/problems-with-parking-after-finishing-tasks-515/44674)).
- **Deep lanes are last in, first out.** In a dead-end lane holding several vehicles, only the front one can leave. Fill from the back, and when a task arrives prefer the vehicle that can exit without moving others. If a blocked vehicle must leave, the manager has to weigh moving the blocker against routing around it; a Yokogawa patent describes exactly this cost comparison for staging areas ([US 12,282,312](https://patents.justia.com/patent/12282312)).

## How many locations

Have at least one legal rest spot per vehicle, counting chargers and any work endpoints where parking is allowed. Then add a few spares.

- **Lower bound from planning theory.** Ma et al. prove their lifelong pickup-and-delivery planners always succeed on "well-formed" instances, which need no fewer non-task endpoints than agents, plus a path between any two endpoints that crosses no other endpoint ([Ma et al. 2017](https://arxiv.org/abs/1705.10868)). With fewer, some vehicle may have nowhere safe to wait and can block or deadlock others.
- **What counts.** Dedicated park spots, chargers that may be occupied while idle, and work endpoints that allow parking. Allowing parking at endpoints lowers the dedicated count, but each such vehicle must be moved when its endpoint is needed ([OTTO Motors](https://ottomotors.com/blog/software-optimizes-floor-space/)).
- **Spares.** Add room for vehicles out for maintenance, a vehicle stuck in an error state, and fleet growth. A margin of about 10 to 20% is a common engineering choice, not a published figure; check it in simulation.
- **How many distinct zones.** The models in the previous section place one dwell point per vehicle at most (m vehicles over n stations in [Gademann & van de Velde 2000](https://ideas.repec.org/a/eee/ejores/v127y2000i3p565-573.html)). Spots beyond the fleet size only help as spares or for spread.
- **Diminishing returns.** [Ventura & Rieksts (2009)](https://doi.org/10.1016/j.ejor.2007.09.014) study how maximum response time falls as vehicles are added; each extra idle vehicle covers less new ground. At high utilisation, extra spots barely matter because vehicles are rarely idle ([review](https://repub.eur.nl/pub/1323)).

## Parking and charging

Put chargers at or next to park spots, so idle time becomes charging time. Both Le-Anh's thesis and the review recommend this ([Le-Anh thesis](https://repub.eur.nl/pub/6554/); [review](https://repub.eur.nl/pub/1323)).

- **Opportunity charging** uses the natural idle time in a vehicle's cycle to top up the battery (McHaney 1995, in the [review](https://repub.eur.nl/pub/1323)). A charger spot is then also a park spot. The [Open-RMF](https://osrf.github.io/ros2multirobotbook/task_types.html) map editor marks chargers with the same `is_parking_spot` flag.
- **Battery capacity beats charger count.** Ebben (2001) found battery type and net capacity matter more than the number of battery stations; useful dispatching rules send a vehicle to the nearest charger or the charger closest to its next job (in the [review](https://repub.eur.nl/pub/1323)).
- **Parking moves cost energy.** Spreading idle vehicles raised charging time from 17.2% to 20.9% in [Lee, Park & Jang (2024)](https://informs-sim.org/wsc24papers/cea122.pdf). Every reposition trip should save more response time than the energy it costs.
- **Chargers are a contended resource.** Assign each robot a unique charger before it drives, or two robots meet at one charger and deadlock ([Open-RMF discussion #515](https://discourse.openrobotics.org/t/problems-with-parking-after-finishing-tasks-515/44674)). A small waiting spot beside the charger, off the main lane, keeps a queued robot out of traffic.
- **Staging areas often bundle everything.** Yokogawa's patent describes a staging area with charging, maintenance, storage and mission start stations, where a staging system sends each robot to a station based on battery, health and upcoming jobs ([US 12,282,312](https://patents.justia.com/patent/12282312)).

## How parking interacts with the rest of the system

Parking is not a separate module. Each layer of a fleet manager either uses park spots or is constrained by them, so the choice of spots should be checked against all four.

| Layer | How parking affects it | What follows for spot choice |
| --- | --- | --- |
| Task assignment (dispatching) | An idle vehicle's start point for the next task is its park spot, so park spots set empty travel and response time. A vehicle reaching its park spot is itself a dispatch trigger ([Le-Anh thesis](https://repub.eur.nl/pub/6554/)). The review says parking should be part of the scheduling problem, since many models wrongly assume vehicles can wait at stations ([review](https://repub.eur.nl/pub/1323)). | Place spots by demand. Treat a parking trip as low priority and interruptible: a vehicle on its way to park can be given a new task mid-way. Advance notice of loads lets a vehicle head toward the next pickup instead of parking ([Van der Meer 2000](https://repub.eur.nl/pub/859/EPS-2000-001-LIS%209058920046%20VDMEER.pdf)). |
| Path planner (MAPF) | A parked vehicle is either a fixed obstacle or an agent the planner may move. Planners such as token passing are only proven complete if agents rest at endpoints that block no one ([Ma et al. 2017](https://arxiv.org/abs/1705.10868); [Čáp et al. 2015](https://ojs.aaai.org/index.php/ICAPS/article/view/13696)). PIBT instead pushes idle agents aside each step, and guarantees each agent reaches its goal on graphs where every pair of neighbouring nodes lies on a cycle ([Okumura et al.](https://arxiv.org/abs/1901.11282)). | If the planner treats parked vehicles as obstacles, spots must be off-route (well-formed). If it can move idle vehicles, spots can be denser, but the planner must plan for them. |
| Executor (reservation-based) | A parked vehicle holds its node reservation with no end time. In rolling node reservation, any vehicle whose path needs that node waits forever unless someone moves the parked one. | Never let a vehicle rest on a node that is part of a through-route. If parking on a shared node is allowed, the fleet manager must push parked vehicles to another spot (see the next section). |
| Traffic control and deadlock handling | Two vehicles going to the same spot, or a vehicle that must leave a full dead-end lane, create circular waits ([Open-RMF #515](https://discourse.openrobotics.org/t/problems-with-parking-after-finishing-tasks-515/44674)). | Reserve the target spot when it is assigned. Keep parking lanes one-way or short. Include parked vehicles in the deadlock detector's wait-for graph. |

**Yield instead of park.** A recent line of work drops fixed parking for some vehicles: idle robots stay where they are and the planner moves them only when they are in the way. [Jin et al. (2026)](https://arxiv.org/abs/2611.24108) call this MAPF with unassigned agents. They argue that idle robots treated as static obstacles block narrow passages, while sending each to a park spot adds travel and uses floor space. In a 3-robot lab test, yielding as needed cut fleet travel by 40.8% and batch completion time by 14.7% versus a parking baseline. This needs a planner that can move idle agents; a simple reservation executor cannot do it alone.

**Grid warehouses.** In robotic mobile fulfilment simulators, idle robots wait at dwelling points in the middle of the storage area, so they do not block storage spots next to the pick stations ([Merschformann et al., RAWSim-O](https://arxiv.org/abs/1710.04726)).

## Pushing a parked AGV to another spot

Pushing means the fleet manager orders an idle AGV to move to another free park spot because it sits on a working AGV's planned route. Without it, the working AGV waits forever, since nothing else will ever make an idle AGV move. Research uses the same idea under other names: push, priority inheritance, responsive wait and yielding.

| Source | Name used | What it does | Lesson for pushing |
| --- | --- | --- | --- |
| [Ma et al. 2017](https://arxiv.org/abs/1705.10868) | Move to a non-task endpoint | An idle agent standing on the delivery spot of a pending task moves to a free non-task endpoint that no other agent's path ends at. | The closest academic match: push only to a free rest spot, never to a spot another plan needs. |
| [Luna & Bekris 2011](https://ijcai.org/proceedings/2011/59) | Push and Swap | Agents push toward their goals; a swap lets two agents exchange places without disturbing others. Complete with at most n−2 agents on n nodes. | Pushing only works if free nodes exist. |
| [de Wilde, ter Mors & Witteveen 2014](https://jair.org/index.php/jair/article/download/10913/26020) | Push and Rotate | To step forward, an agent clears the next node by pushing blocking agents along a path to an empty node; if that fails it swaps at a junction, and it rotates whole cycles. Complete when at least two nodes are empty. | Push along a path to a free node; plan a fallback when the push fails. |
| [Okumura et al. (PIBT)](https://arxiv.org/abs/1901.11282) | Priority inheritance | A blocking agent inherits the higher priority of the agent it blocks and is forced out of the way; if it cannot move, it reports back and the higher agent tries another cell. Agents at their goal get the lowest priority. | Give the pushed AGV the pusher's priority, and backtrack when the push chain fails. |
| [Open-RMF ResponsiveWait](https://github.com/osrf/rmf_core/pull/308) | Responsive wait | Idle robots wait on their waypoint but automatically move out of the way of other traffic through negotiation. Known issue: two idle robots whose areas overlap can negotiate with each other endlessly. | Do not let idle AGVs push each other. |
| [Open-RMF reservation node](https://index.ros.org/p/rmf_reservation_node/) | Parking reservations | Before a robot moves, it asks whether its destination is free; if not, it gets the closest free waiting spot, first come first served. The README recommends turning responsive wait off when this is on. | Reserve the push target the same way as any parking target. |
| [Jin et al. 2026](https://arxiv.org/abs/2611.24108) | Unassigned agents yield | Idle robots stay put and are routed aside only when needed; 40.8% less fleet travel than parking in a 3-robot test. | Pushing to any free node, not only park spots, saves travel if the planner supports it. |
| [Hirayama et al. 2026](https://arxiv.org/pdf/2608.26759) | Safe havens, retreat | In dense, dead-end layouts, each agent owns a protected haven; a busy agent always holds a valid path back to it. Letting retreating agents take new tasks mid-retreat mattered: turning it off raised service time 1.89× in the hardest case. | An idle AGV in the way may be better given the next order than pushed. |

Prevention comes first. Kiva's patent has the management module send units with no task to park "outside the anticipated traffic flow", so they do not become obstacles ([US 7,920,962](https://patents.google.com/patent/US7920962)). Pushing is the cure for the cases that prevention misses.

**Design rules for pushing** (combined from the sources above; a default to test, not a standard):

1. **Detect at planning time.** When a route is planned, check its nodes against parked AGVs and push then, so the working AGV never has to stop. Pushing only after a reservation is refused is the fallback.
2. **Pick the new spot carefully.** It must be free, reserved at once, and off the pusher's remaining route and every other active route. The pushed AGV should reach it without driving head-on into the pusher, so prefer spots ahead of the pusher or in a side branch.
3. **Lend priority.** The pushed AGV inherits the pusher's priority, so lower-priority traffic cannot stall the push (the PIBT idea).
4. **Limit chains.** If the pushed AGV is itself blocked by another parked AGV, push that one too, up to a small depth. If the chain fails, back off: re-plan the pusher around the blocker, or let it wait.
5. **Only working AGVs push.** Idle AGVs never push each other, which avoids endless push loops like the Open-RMF responsive-wait issue. A short cool-down stops the same AGV being pushed back and forth.
6. **Consider giving it the order.** If the blocking AGV is idle and suits a pending order, assigning it work clears the route and saves an empty move.
7. **Mind the battery.** A pushed AGV with low battery goes to a free charger instead.
8. **Keep free spots.** Pushing needs somewhere to go. Push and Rotate is complete only with at least two empty nodes, so the spare spots in "How many locations" are what make pushing possible.
9. **Treat the push as a normal order in the executor.** The pushed AGV reserves nodes like any other move. The pusher waits at its last granted node, and the deadlock detector must see that the pusher is waiting for the pushed AGV.
10. **Push before entering narrow places.** If the blocker is in a dead end or a single lane, the pusher waits outside until the lane is clear, because the blocker can only leave the way the pusher came in.

## Blocking and deadlock risks

Most parking failures come from a waiting vehicle standing where another needs to go. The table lists the common cases.

| Failure | How it happens | Fix |
| --- | --- | --- |
| Idle vehicle blocks a station | "Stay at drop-off" leaves the first robot on the waypoint in front of a station, so the next robot cannot reach it ([Open-RMF #515](https://discourse.openrobotics.org/t/problems-with-parking-after-finishing-tasks-515/44674)). | Only allow staying at spots marked parking-capable; otherwise send the vehicle to a park spot. |
| Idle vehicle on a delivery spot | A pending task needs to drop at the spot where an idle vehicle rests. Planners that ignore this can deadlock ([Ma et al. 2017](https://arxiv.org/abs/1705.10868), on the earlier COBRA method). | Move idle vehicles off any delivery location of a pending task. |
| Two vehicles, one spot | Both are sent to the same park or charger waypoint and wait on each other. | Reserve the spot at assignment; one unique spot per vehicle. |
| Parked vehicle on a through-route | In node reservation, the parked vehicle's node is never released; others wait forever. | Park spots off the main paths; push the parked vehicle to another spot when a route needs its node. |
| Trapped in a deep lane | A needed vehicle sits behind others in a dead-end lane. | Fill lanes from the back; dispatch the front vehicle; weigh moving blockers against detours. |
| Bunching at a central zone | Many vehicles return at once and queue at the entrance, blocking the aisle. | Several entrances, a short waiting pocket, or distributed spots. |

## A general starting recipe

For a centrally controlled fleet on a grid or roadmap, this is a reasonable first design, built from the sources above:

1. Mark candidate park nodes only in side pockets or spurs, so that the map stays well-formed: every pair of endpoints connected without crossing another.
2. Make at least as many park plus charger spots as vehicles, plus a margin for spares.
3. Estimate request rates per station, then pick the forward spots with a p-median on shortest-path distance. Keep the rest as overflow.
4. When a vehicle goes idle: charge if low; stay if legal; else take the best free spot by coverage; reserve it at once.
5. Make the parking trip interruptible, so a new order can claim the vehicle on the way.
6. Include parked vehicles in reservations and in deadlock detection, and push a parked vehicle to another free spot when a planned route needs its node.
7. Compare policies in simulation at low, medium and high load, measuring response time, throughput and energy. Expect the policy to matter most at low and medium load.

**Open questions worth testing:**

- When is dynamic re-positioning worth its extra empty travel?
- Should idle vehicles yield in place, as in MAPF with unassigned agents, instead of parking?
- How should parking and charging be scheduled together? The review notes charging was rarely built into scheduling models ([review](https://repub.eur.nl/pub/1323)).

## Sources

Academic

1. Le-Anh, T. & De Koster, R. (2004). [A review of design and control of automated guided vehicle systems](https://repub.eur.nl/pub/1323). ERIM report ERS-2004-030-LIS; journal version in European Journal of Operational Research 171(1), 2006. Section 4.2 covers idle-vehicle positioning.
2. Le-Anh, T. (2005). [Intelligent control of vehicle-based internal transport systems](https://repub.eur.nl/pub/6554/). PhD thesis, Erasmus University Rotterdam.
3. Van der Meer, J. R. (2000). [Operational control of internal transport](https://repub.eur.nl/pub/859/EPS-2000-001-LIS%209058920046%20VDMEER.pdf). PhD thesis, Erasmus University Rotterdam.
4. Egbelu, P. J. (1993). [Positioning of automated guided vehicles in a loop layout to improve response time](https://ideas.repec.org/a/eee/ejores/v71y1993i1p32-44.html). European Journal of Operational Research 71(1), 32–44.
5. Hu, C. H. & Egbelu, P. J. (2000). [A framework for the selection of idle vehicle home locations in an automated guided vehicle system](https://doi.org/10.1080/002075400189293). International Journal of Production Research 38(3), 543–562.
6. Gademann, A. J. R. M. & van de Velde, S. L. (2000). [Positioning automated guided vehicles in a loop layout](https://ideas.repec.org/a/eee/ejores/v127y2000i3p565-573.html). European Journal of Operational Research 127(3), 565–573.
7. Bruno, G., Ghiani, G. & Improta, G. (2000). [Dynamic positioning of idle automated guided vehicles](https://hdl.handle.net/11588/131651). Journal of Intelligent Manufacturing 11, 209–215.
8. Lee, C. & Ventura, J. A. (2001). [Optimal dwell point location of automated guided vehicles to minimize mean response time in a loop layout](https://doi.org/10.1080/00207540110054605). International Journal of Production Research 39(17), 4013–4031.
9. Ventura, J. A. & Rieksts, B. Q. (2009). [Optimal location of dwell points in a single loop AGV system with time restrictions on vehicle availability](https://doi.org/10.1016/j.ejor.2007.09.014). European Journal of Operational Research 192(1), 93–104.
10. Ventura, J. A., Pazhani, S. & Mendoza, A. (2015). [Finding optimal dwell points for automated guided vehicles in general guide-path layouts](https://doi.org/10.1016/j.ijpe.2015.03.007). International Journal of Production Economics 170, 850–861.
11. Lee, J., Park, J. & Jang, Y. J. (2024). [Idle vehicle allocation problem in automated material handling systems: a case study in rechargeable battery production](https://informs-sim.org/wsc24papers/cea122.pdf). Winter Simulation Conference 2024.
12. Ma, H., Li, J., Kumar, T. K. S. & Koenig, S. (2017). [Lifelong multi-agent path finding for online pickup and delivery tasks](https://arxiv.org/abs/1705.10868). AAMAS 2017.
13. Čáp, M., Vokřínek, J. & Kleiner, A. (2015). [Complete decentralized method for on-line multi-robot trajectory planning in well-formed infrastructures](https://ojs.aaai.org/index.php/ICAPS/article/view/13696). ICAPS 2015.
14. Okumura, K., Machida, M., Défago, X. & Tamura, Y. [Priority inheritance with backtracking for iterative multi-agent path finding](https://arxiv.org/abs/1901.11282). IJCAI 2019; extended version in Artificial Intelligence, 2022.
15. Jin, X. et al. (2026). [Asymmetric decomposition for multi-agent path finding with unassigned agents](https://arxiv.org/abs/2611.24108). arXiv preprint.
16. Merschformann, M., Xie, L. & Li, H. (2017). [RAWSim-O: a simulation framework for robotic mobile fulfillment systems](https://arxiv.org/abs/1710.04726). arXiv preprint.

Industry

17. [Open-RMF: task types, charging and finishing requests](https://osrf.github.io/ros2multirobotbook/task_types.html) (ROS 2 multi-robot book).
18. [Open-RMF discussion #515: problems with parking after finishing tasks](https://discourse.openrobotics.org/t/problems-with-parking-after-finishing-tasks-515/44674).
19. [OTTO Motors: how fleet software optimises floor space](https://ottomotors.com/blog/software-optimizes-floor-space/).
20. [MiR Fleet Enterprise commissioning guide: evaluate the environment](https://mirsupport.netlify.app/manuals/guides/commissioning/mfe/plan_solution/evaluate_environment).
21. Yokogawa Electric. [Robot staging area management](https://patents.justia.com/patent/12282312), US patent 12,282,312 (2025).

Pushing (added 7 Dec 2026)

22. Luna, R. & Bekris, K. E. (2011). [Push and Swap: fast cooperative path-finding with completeness guarantees](https://ijcai.org/proceedings/2011/59). IJCAI 2011.
23. de Wilde, B., ter Mors, A. W. & Witteveen, C. (2014). [Push and Rotate: a complete multi-agent pathfinding algorithm](https://jair.org/index.php/jair/article/download/10913/26020). Journal of Artificial Intelligence Research 51, 443–492.
24. Hirayama, T., Yoshida, K., Sakaji, H. & Noda, I. (2026). [Fixed-haven reservation for online multi-agent pickup and delivery in dense warehouses](https://arxiv.org/pdf/2608.26759). arXiv preprint.
25. [Open-RMF: introducing the ResponsiveWait task phase](https://github.com/osrf/rmf_core/pull/308) (pull request, rmf\_core #308).
26. [Open-RMF reservation node](https://index.ros.org/p/rmf_reservation_node/) (package README).
27. D'Andrea, R. et al. [System and method for coordinating movement of mobile drive units](https://patents.google.com/patent/US7920962), US patent 7,920,962 (Kiva Systems, 2011).

Papers cited only through the review (Chang & Egbelu 1996, Kim 1995, McHaney 1995, Ebben 2001) were not opened directly.
