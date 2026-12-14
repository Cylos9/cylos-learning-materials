# AGV Parking Locations: A Reference

Dec 7, 2026 · Cylos. Runtime distribution of idle AGVs added Dec 14, 2026.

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

## Distributing idle AGVs at runtime

A target table built from burst chances, plus at most one short refill move per order, worked best in a simulation of the example below. It cut the mean response time from 21.5 s (nearest free spot) to 11.5 s with 0.85 extra moves per order. Re-solving k-means at every change reached 12.2 s but needed 2.1 extra moves per order.

When an AGV finishes an order, the fleet manager picks a free park spot for it, and may also move AGVs that are already parked. The aim is a short response time: from order creation until an AGV reaches the pick station. The AGV that takes an order usually starts from a park spot, so the parking plan sets this time.

**The example used below**

| Item | Value |
| --- | --- |
| AGVs | 50 |
| Pick stations | 20; every order starts at one of them |
| Park spots | 50, predefined, off the driving routes |
| Average busy share | 40%, so about 32 AGVs are idle (between 25 and 39 for 90% of the time) |
| Order mix (assumed) | 4 hot stations with 72 orders/h each, 6 medium with 36/h, 10 cold with 14/h; 648 orders/h in total |

**Three concerns about k-means in this case.** All three hold, as the next sections show.

1. With more idle AGVs than stations, the extra AGVs get no useful place.
2. A busy station keeps only one AGV, so a second order there at almost the same time waits for an AGV from farther away.
3. Re-solving every time an AGV becomes idle moves parked AGVs again and again.

### Approach A: clustering with k-means

k-means groups the demand into k clusters and parks one AGV at the centre of each. Here the demand points are the 20 stations, weighted by order rate, and k is the number of idle AGVs. The loop is Lloyd's algorithm ([Lloyd 1982](https://doi.org/10.1109/TIT.1982.1056489)); robot teams use the same loop for coverage control ([Cortés et al. 2004](https://arxiv.org/abs/math/0212212)).

1. Seed k centres at stations, picked at random with a chance proportional to weight × squared distance from the centres chosen so far (k-means++).
2. Assign each station to its nearest centre.
3. Move each centre to the weighted mean position of its stations.
4. Repeat steps 2 and 3 until no centre moves.
5. Snap each centre to the nearest park spot, heaviest cluster first, one centre per spot.
6. Match idle AGVs to these target spots so total travel is smallest (Hungarian method), then send every AGV whose spot changed.

k-median is the same idea with path distances and centres restricted to spots. [Bruno, Ghiani & Improta (2000)](https://hdl.handle.net/11588/131651) used it for idle AGVs. In a battery-plant study it cut waiting by 17% against nearest-spot parking, but the extra idle driving raised the time spent charging from 17.2% to 20.9% ([Lee, Park & Jang 2024](https://informs-sim.org/wsc24papers/cea122.pdf)).

**What it does in the example**

- Idle AGVs outnumber stations 99.7% of the time, so every station becomes its own cluster. Each station gets exactly one target, whatever its order rate (concern 2).
- Weights change where centres sit, not how many sit at one station. A single point never attracts two centres, so a hot station never holds two AGVs.
- The 21st to 32nd idle AGVs get no target (concern 1). They wait wherever they happen to park and help only as spares.
- Re-solving at every change refills each emptied station spot through chains of short moves: 2.1 extra moves per order at 40% busy. At 60% busy, idle counts fall below 20 for 27% of the time, the clusters change shape, and it reaches 6.1 moves per order (concern 3).
- Spreading AGVs evenly over the floor (k-means on all aisle cells, no demand weights) is worse: each change of k replaces about a quarter of the target spots, which cost 23 extra moves per order.

### Approach A in pseudocode

The usual version re-solves at every change. A milder version moves only the newly idle AGV: it goes to the nearest free target, or to the nearest free spot when every target is taken.

```text
// inputs: stations (pos, rate), spots (pos), travel(a, b) = driving time on the map

function KMeansTargets(k):                     // k = number of idle AGVs
    k = min(k, stations.count)                 // more centres than stations add nothing
    centres = SeedKMeansPlusPlus(stations, weight = rate, k)
    repeat
        for each station s: s.cluster = centre nearest to s.pos (straight line)
        for each centre c:
            c.pos = sum(s.rate * s.pos) / sum(s.rate)   over the stations in c
    until no centre moved
    targets = []
    for each centre c, largest cluster rate first:
        targets.add(spot nearest to c.pos that is not in targets)
    return targets

function OnChange(now):                        // an AGV became idle, or left for an order
    idle = all idle AGVs (parked or driving to a spot)
    targets = KMeansTargets(idle.count)
    cost[i][t] = travel(idle[i].positionAt(now), targets[t])
    match = Hungarian(cost)                    // one AGV per target, least total travel
    for each (agv, spot) in match where agv.spot != spot:
        SendToSpot(agv, spot)
    for each idle AGV with no match:
        if agv has no spot, or its spot is now another AGV's target:
            SendToSpot(agv, nearest free spot that is not a target)
```

### Approach B: a target table from burst chances

Approach B decides, for every possible number of idle AGVs n, how many should wait at each station. It adds AGVs one at a time, each where the next one is worth most. Ambulance services call such a precomputed plan a compliance table; B uses a worth that suits AGVs.

**Worth of the k-th AGV.** The k-th AGV waiting at a station is used only if k or more orders arrive there before a replacement can come. T is that replacement time, about one empty trip (60 s here); λ is the station's order rate.

```latex
\mathrm{worth}(s,k) = P(N_s \ge k), \qquad N_s \sim \mathrm{Poisson}(\lambda_s T)
```

| Station class | Orders per hour | Expected orders in 60 s | 1st AGV | 2nd AGV | 3rd AGV |
| --- | --- | --- | --- | --- | --- |
| Hot (4 stations) | 72 | 1.20 | 0.70 | 0.34 | 0.12 |
| Medium (6) | 36 | 0.60 | 0.45 | 0.12 | 0.02 |
| Cold (10) | 14 | 0.24 | 0.21 | 0.02 | 0.00 |

**The table.** Sorting these worths gives the order in which stations receive AGVs. Each added AGV takes the free spot nearest its station, and that spot's position in the order is its rank.

| Idle AGVs n | What the step adds | Per hot station | Per medium | Per cold |
| --- | --- | --- | --- | --- |
| 1–4 | 1st AGV at each hot station | 1 | 0 | 0 |
| 5–10 | 1st at each medium | 1 | 1 | 0 |
| 11–14 | 2nd at each hot | 2 | 1 | 0 |
| 15–24 | 1st at each cold | 2 | 1 | 1 |
| 25–30 | 2nd at each medium | 2 | 2 | 1 |
| 31–34 | 3rd at each hot | 3 | 2 | 1 |

With 30 idle AGVs, all 20 stations hold one AGV and the 10 extras wait at hot and medium stations, where bursts happen. Row n + 1 is row n plus one AGV (the table is nested), so a change of one idle AGV changes one target only. For many close stations, group them into zones and use each zone's total rate; the method stays the same.

**Runtime rules**

1. An AGV becomes idle: it takes the nearest of the three most valuable free targets among the first n ranks.
2. An order arrives: the nearest idle AGV takes it, parked or still driving to a spot.
3. Refill: after each order, at most one parked AGV moves into the most valuable empty target. It must be spare or hold a target ranked at least 8 places lower, have rested 60 s, and be at most 40 s away.

The exact worth formula matters little. P(N ≥ k), an Erlang loss model and Daskin's demand × (1 − q) × q^(k−1) with q = 0.4 gave mean response times within 0.3 s of each other, and T between 30 and 120 s changed the mean by less than 0.2 s.

### Approach B in pseudocode

The table is built offline and rebuilt when station rates change. Three short handlers run at runtime; they need no solver.

```text
// ---- offline: rebuild when station rates change (for example every 15 to 60 min) ----
T = 60 s                                       // about one empty trip

function Worth(s, k):                          // chance that a k-th AGV at station s is needed
    mu = s.rate * T                            // expected orders at s within T
    return 1 - sum(exp(-mu) * mu^i / i!  for i = 0 .. k-1)

function BuildTable():
    count[s] = 0 for every station;  taken = {}
    table = []                                 // table[r] = spot of rank r, 0 = most valuable
    repeat spots.count times:
        s = station with the largest Worth(s, count[s] + 1)
        spot = spot nearest to s (driving time) that is not in taken
        table.add(spot);  taken.add(spot);  count[s] += 1
    return table                               // targets for n idle AGVs = table[0 .. n-1]

// ---- runtime ----
function OnIdle(agv, now):                     // agv just finished an order
    n = number of idle AGVs, agv included
    gaps = spots in table[0 .. n-1] that are free, in rank order
    if gaps is empty:  spot = free spot nearest to agv
    else:              spot = the one nearest to agv among gaps[0 .. 2]
    Reserve(spot, agv);  SendToSpot(agv, spot)

function OnOrder(order, now):
    agv = idle AGV with the least driving time to order.station (parked or driving)
    if agv is none:  queue the order;  return  // the next AGV that finishes takes it
    Release(agv.spot);  Dispatch(agv, order)
    Refill(now)

function Refill(now):                          // at most one move per order
    n = number of idle AGVs
    gap = first spot in table[0 .. n-1] that is free;  if none: return
    donors = parked idle AGVs where now - agv.lastMove >= 60 s
             and (agv.spot not in table[0 .. n-1]  or  rank(agv.spot) >= rank(gap) + 8)
    donor = the donor with the least driving time to gap
    if donor exists and travel(donor.spot, gap) <= 40 s:
        Release(donor.spot);  Reserve(gap, donor);  SendToSpot(donor, gap)
        donor.lastMove = now
```

AGVs that need charge go to a charger instead and leave the count n. Spots near stations must still stay off the through-routes, as in the sections above.

### Test in a simulation of the example

How AGVs move toward their targets mattered more than which targets they get. With one refill move per order, both approaches came within 0.5 s of full re-solving, and B needed the fewest moves.

**Setup**

- Floor 96 m × 50 m on a 2 m grid. AGVs drive 1 m/s plus 3 s per trip for starting, stopping and turning; traffic delays are not modelled.
- 10 pick stations on each long wall. Park spots: 18 bays between stations, 16 wall pockets, 16 pockets beside a middle cross aisle.
- Orders arrive at random (Poisson), 648 per hour. Each order: drive to the station, 15 s load, drive to a random storage point, 15 s unload, then idle there.
- The nearest idle AGV takes each order. Each policy ran 10 times for 4 hours after 30 minutes of warm-up, on the same orders; run-to-run noise on the mean is 0.1 to 0.4 s.

**Results at 40% busy** (response = order created until the AGV reaches the station)

| Policy | Mean response (s) | 95% of orders within (s) | Hot stations, 95% within (s) | Extra moves per order | Empty driving to park (km/h) |
| --- | --- | --- | --- | --- | --- |
| Nearest free spot | 21.5 | 37.0 | 37.0 | 0 | 8.8 |
| A, re-solve at every change | 12.2 | 21.0 | 21.0 | 2.06 | 21.5 |
| A, only the new idle AGV moves | 15.7 | 32.8 | 33.6 | 0 | 16.2 |
| A + one refill move per order | 12.5 | 21.0 | 22.4 | 0.66 | 26.9 |
| B, only the new idle AGV moves | 14.4 | 29.0 | 30.4 | 0 | 27.7 |
| B + refill from spare AGVs only | 12.6 | 21.5 | 23.6 | 0.24 | 27.8 |
| B + refill, rank margin 8 | 11.5 | 19.6 | 20.2 | 0.85 | 35.2 |
| k-means spread evenly over the floor, re-solved | 14.4 | 28.8 | 30.0 | 23.3 | 27.1 |

- Every plan beat nearest-spot parking, whose nearest spots are mostly mid-floor pockets far from the stations.
- With no relocation at all, B beat A: 14.4 s against 15.7 s mean, and 30.4 s against 33.6 s at hot stations. B's extra AGVs already wait where bursts happen.
- A's refill needed 2.7 times as many moves as B's for the same response, because every order empties one of A's 20 station targets.
- B drove more empty kilometres, because new idle AGVs go to the most valuable gaps rather than the nearest ones.
- At 20% busy, B with rank margin 8 had 11.0 s mean and 1.0 move per order; A re-solved had 11.4 s and 1.2. At 60% busy: 13.5 s and 0.42 against 14.4 s and 6.1. B with rank margin 8 stayed the fastest at both loads, with far fewer moves than re-solving.

### Proven solutions from other fleets

Ambulance services face the same question, idle vehicles waiting for random calls, and have the most tested answers. Their lessons match the simulation: precompute nested targets, move mainly the vehicle that just became free, and cap the other moves.

| Field | Method | How it decides | Result or lesson |
| --- | --- | --- | --- |
| Ambulances | Maximum expected covering location ([Daskin 1983](https://ideas.repec.org/a/inm/ortrsc/v17y1983i1p48-70.html)) | The k-th vehicle that covers a point is worth demand × (1 − q) × q^(k−1), q = busy share | The worth-of-the-k-th-vehicle idea behind Approach B |
| Ambulances | Compliance tables ([Gendreau, Laporte & Semet 2006](https://ideas.repec.org/a/pal/jorsoc/v57y2006i1d10.1057_palgrave.jors.2601991.html); [van Barneveld 2016](https://ir.cwi.nl/pub/24609)) | A precomputed table lists the target bases for each number of free vehicles | Used in practice; van Barneveld's tables beat static plans and let you cap relocations |
| Ambulances | Nested compliance tables ([Sudtachat, Mayorga & McLay 2016](https://ideas.repec.org/a/eee/jomega/v58y2016icp154-168.html)) | Each row adds to the previous one, which limits simultaneous relocations | Beat a static plan in a simulation with real data |
| Ambulances | Dynamic MEXCLP ([Jagtenberg, Bhulai & van der Mei 2015](https://research.vu.nl/en/publications/an-efficient-heuristic-for-real-time-ambulance-redeployment/)) | Only the vehicle that just became free moves, to the base with the largest marginal coverage; vehicles on the way count at their destination | Late arrivals fell from 9.5% to 7.9% in an urban case, with no extra trips |
| Ambulances | Limiting relocations ([van Barneveld, Bhulai & van der Mei 2016](https://research.vu.nl/en/publications/the-effect-of-ambulance-relocations-on-the-performance-of-ambulan/)) | Varies how many relocations are allowed | A small number of relocations already gives near-optimal performance |
| Ambulances | Approximate dynamic programming ([Maxwell et al. 2010](https://portal.mardi4nfdi.de/wiki/Publication:2899060)) | Learns a value for each fleet state from simulation | Powerful but needs tuning; see the review by [Bélanger, Ruiz & Soriano 2019](https://ideas.repec.org/a/eee/ejores/v272y2019i1p1-23.html) |
| Robotaxis | Rebalancing by linear program ([Pavone et al. 2012](https://dspace.mit.edu/handle/1721.1/81451); [Zhang & Pavone 2016](https://arxiv.org/abs/1404.4391)) | Computes how many empty vehicles to send between stations | Fewest rebalancing trips that keep every station supplied; re-solved every 15 min in the case study |
| Robotaxis | Model predictive control with a demand forecast ([Iglesias et al. 2018](https://arxiv.org/abs/1709.07032)) | Forecasts demand per area and re-plans every 5 min | Mean wait 29 s against 283 s for purely reactive rebalancing |
| Ride-hailing | Deep reinforcement learning ([Jiao et al. 2021](https://arxiv.org/abs/2103.04555)) | A learned value per place and time guides where idle cars go | Tested with real drivers on a large platform |
| Bike sharing | Service-level ranges ([Schuijbroek, Hampshire & van Hoeve 2017](https://www.andrew.cmu.edu/user/vanhoeve/papers/bike_sharing_final_draft_EJOR.pdf)) | Each station gets a minimum–maximum range instead of one target; only stations outside it are fixed | Ranges cut rebalancing work, the same role as B's rank margin |
| Chip fabs | Zone-based rebalancing of overhead hoist vehicles by multi-agent learning ([Ahn & Park 2021](https://econpapers.repec.org/RePEc:taf:uiiexx:v:53:y:2021:i:10:p:1140-1156)) | Learns moves of idle vehicles between zones | Shorter retrieval times; needs training |
| Warehouse shuttles | Dwell-point queueing models ([Roy et al. 2015](https://ideas.repec.org/a/eee/ejores/v242y2015i1p72-87.html)) | Compares where idle vehicles should wait | A good dwell point cut storage cycle time by about 8% and retrieval by 4% |
| Factory AGVs | k-median ([Bruno, Ghiani & Improta 2000](https://hdl.handle.net/11588/131651)), tested by [Lee, Park & Jang 2024](https://informs-sim.org/wsc24papers/cea122.pdf) | Equal-weight k-median against nearest spot | Waiting 17% shorter, but more idle driving and charging time |

### Recommendation and starting parameters

For fixed pick stations with known rates, use Approach B and add its parts in steps, measuring after each one. Use k-means or k-median only when orders start at scattered places instead of fixed stations, and even then move only the newly idle AGV plus at most one refill per order.

1. Build the target table and use only the on-idle rule. In the example this cut the mean response by 33% against nearest-spot parking, with no extra moves.
2. Add the refill rule with spare AGVs only (0.24 extra moves per order in the example).
3. Lower the rank margin, for example from 15 to 8, only if response times still need it. Each step buys shorter waits with more moves.
4. Rebuild the table from measured station rates every 15 to 60 minutes. Keep using the old table until the new one is ready.
5. Log every order's response time and every relocation, then tune T, the margin and the move limits from the log.

| Parameter | Starting value | Effect seen in the example |
| --- | --- | --- |
| T, replacement time | about one empty trip (60 s) | 30 to 120 s changed the mean by less than 0.2 s |
| Choice for a new idle AGV | nearest of the 3 most valuable gaps | the most valuable gap only: slightly faster, more driving |
| Refill moves | at most 1 per order | full re-matching: 2 to 6 moves per order |
| Rank margin | 8 (spares only = no margin) | lower margin: shorter waits, more moves |
| Longest refill trip | 40 s | 20 s allowed almost no refills; 60 s: 0.1 to 0.4 s faster, 10 to 50% more moves |
| Rest before an AGV moves again | 60 s | 0 to 120 s changed little |
| Table rebuild | every 15 to 60 min | follows shifts in demand |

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

Runtime distribution (added 14 Dec 2026)

28. Lloyd, S. (1982). [Least squares quantization in PCM](https://doi.org/10.1109/TIT.1982.1056489). IEEE Transactions on Information Theory 28(2), 129–137. The k-means loop.
29. Cortés, J., Martínez, S., Karatas, T. & Bullo, F. [Coverage control for mobile sensing networks](https://arxiv.org/abs/math/0212212). IEEE Transactions on Robotics and Automation 20(2), 2004.
30. Daskin, M. S. (1983). [A maximum expected covering location model: formulation, properties and heuristic solution](https://ideas.repec.org/a/inm/ortrsc/v17y1983i1p48-70.html). Transportation Science 17(1), 48–70.
31. Gendreau, M., Laporte, G. & Semet, F. (2006). [The maximal expected coverage relocation problem for emergency vehicles](https://ideas.repec.org/a/pal/jorsoc/v57y2006i1d10.1057_palgrave.jors.2601991.html). Journal of the Operational Research Society 57(1), 22–28.
32. van Barneveld, T. C. (2016). [The minimum expected penalty relocation problem for the computation of compliance tables for ambulance vehicles](https://ir.cwi.nl/pub/24609). INFORMS Journal on Computing 28(2), 370–384.
33. Sudtachat, K., Mayorga, M. E. & McLay, L. A. (2016). [A nested-compliance table policy for emergency medical service systems under relocation](https://ideas.repec.org/a/eee/jomega/v58y2016icp154-168.html). Omega 58, 154–168.
34. Jagtenberg, C. J., Bhulai, S. & van der Mei, R. D. (2015). [An efficient heuristic for real-time ambulance redeployment](https://research.vu.nl/en/publications/an-efficient-heuristic-for-real-time-ambulance-redeployment/). Operations Research for Health Care 4, 27–35. [Preprint](https://ir.cwi.nl/pub/23338/23338B.pdf).
35. van Barneveld, T. C., Bhulai, S. & van der Mei, R. D. (2016). [The effect of ambulance relocations on the performance of ambulance service providers](https://research.vu.nl/en/publications/the-effect-of-ambulance-relocations-on-the-performance-of-ambulan/). European Journal of Operational Research 252(1), 257–269.
36. Maxwell, M. S., Restrepo, M., Henderson, S. G. & Topaloglu, H. (2010). [Approximate dynamic programming for ambulance redeployment](https://portal.mardi4nfdi.de/wiki/Publication:2899060). INFORMS Journal on Computing 22(2).
37. Bélanger, V., Ruiz, A. & Soriano, P. (2019). [Recent optimization models and trends in location, relocation, and dispatching of emergency medical vehicles](https://ideas.repec.org/a/eee/ejores/v272y2019i1p1-23.html). European Journal of Operational Research 272(1), 1–23.
38. Pavone, M., Smith, S. L., Frazzoli, E. & Rus, D. (2012). [Robotic load balancing for mobility-on-demand systems](https://dspace.mit.edu/handle/1721.1/81451). International Journal of Robotics Research 31(7), 839–854.
39. Zhang, R. & Pavone, M. (2016). [Control of robotic mobility-on-demand systems: a queueing-theoretical perspective](https://arxiv.org/abs/1404.4391). International Journal of Robotics Research 35(1–3).
40. Iglesias, R., Rossi, F., Wang, K., Hallac, D., Leskovec, J. & Pavone, M. (2018). [Data-driven model predictive control of autonomous mobility-on-demand systems](https://arxiv.org/abs/1709.07032). ICRA 2018.
41. Jiao, Y. et al. (2021). [Real-world ride-hailing vehicle repositioning using deep reinforcement learning](https://arxiv.org/abs/2103.04555). Transportation Research Part C.
42. Schuijbroek, J., Hampshire, R. C. & van Hoeve, W.-J. (2017). [Inventory rebalancing and vehicle routing in bike sharing systems](https://www.andrew.cmu.edu/user/vanhoeve/papers/bike_sharing_final_draft_EJOR.pdf). European Journal of Operational Research 257(3), 992–1004.
43. Ahn, K. & Park, J. (2021). [Cooperative zone-based rebalancing of idle overhead hoist transportations using multi-agent reinforcement learning with graph representation learning](https://econpapers.repec.org/RePEc:taf:uiiexx:v:53:y:2021:i:10:p:1140-1156). IISE Transactions 53(10), 1140–1156.
44. Roy, D., Krishnamurthy, A., Heragu, S. & Malmborg, C. (2015). [Queuing models to analyze dwell-point and cross-aisle location in autonomous vehicle-based warehouse systems](https://ideas.repec.org/a/eee/ejores/v242y2015i1p72-87.html). European Journal of Operational Research 242(1), 72–87.

Papers cited only through the review (Chang & Egbelu 1996, Kim 1995, McHaney 1995, Ebben 2001) were not opened directly.
