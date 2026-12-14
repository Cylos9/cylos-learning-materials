"""Slides for section 06 'Runtime distribution' of the parking deck (two approaches, pseudocode, simulation, prior work).

Called from parking_deck.py right after the 05 Priority slides: add(S, split, tight).
"""
import os, re, sys
from html import escape
sys.path.insert(0, os.path.dirname(__file__))
import runtime_figs as R

EB = "06 Runtime distribution"


def code(text, size=24, extra=""):
    """Escape pseudocode and grey out // comments. Ligatures off so != >= <= stay as typed."""
    lines = []
    for ln in text.strip("\n").split("\n"):
        if "//" in ln:
            a, b = ln.split("//", 1)
            lines.append(escape(a) + '<span class="c">//' + escape(b) + "</span>")
        else:
            lines.append(escape(ln))
    st = f"font-size:{size}px;font-variant-ligatures:none;font-feature-settings:'calt' 0,'liga' 0;{extra}"
    return f'<pre class="code" style="{st}">' + "\n".join(lines) + "</pre>"


def two_code(a, b, size=23):
    return ('<div style="display:grid;grid-template-columns:1fr 1fr;gap:32px;margin-top:36px">'
            + code(a, size) + code(b, size) + "</div>")


def add(S, split, tight):
    # 1 the example
    S("rt-case", EB, "The example: 50 AGVs, 20 stations, 50 spots, 40% busy",
      split(R.case_floor(), [("About 32 AGVs idle", "40% busy on average; the idle count stays between 25 and 39 for 90% of the time.", "more idle AGVs than stations"),
                             ("Uneven demand", "4 hot stations get 72 orders an hour each, 6 medium get 36, 10 cold get 14.", "648 orders/h · assumed mix"),
                             ("Response time", "From order creation until an AGV reaches the station. The parking plan sets it.", "measured on every result slide")]),
      """
## The question
When an AGV finishes an order and nothing is waiting, which free park spot should it drive to? And should AGVs that are already parked move when the situation changes? This part of the deck compares two answers on one example.
## The example
- 50 AGVs, 20 pick stations, 50 predefined park spots, 40% average busy time. So about 32 AGVs are idle at any moment, more than the number of stations.
- Every order starts at a pick station: the AGV drives there, loads, carries the load to a storage point, unloads, and is idle there.
- The order mix is an assumption for testing: 4 hot stations (11% of all orders each), 6 medium, 10 cold.
## The picture
Top view of the simulated floor, 96 m by 50 m. Coloured squares on the two long walls are the pick stations (red = hot, black = medium, grey = cold). Dashed squares are the 50 park spots: bays between stations, pockets on the side walls, and pockets beside the middle cross aisle. Grey blocks are racks; the white lanes between them are aisles.
## Keywords
- **Idle count**: how many AGVs have no order right now. It changes every few seconds.
- **Response time**: time from order creation to the AGV reaching the pick station. Parking decides where that trip starts.
- **Pick station**: the place where an order's load is picked up.
""", "simulation in the doc AGV Parking Locations: A Reference")

    # 2 k-means steps
    S("rt-kmeans", EB, "Approach A: k-means parks one AGV at each cluster centre",
      R.kmeans_steps() + tight([("Weights", "Each station counts by its order rate, so busy stations pull centres toward them.", "weighted k-means"),
                                ("k", "k is the number of idle AGVs, which changes every time an AGV goes idle or leaves.", "re-run at every change"),
                                ("k-median", "The same idea with path distances and centres on spots; used for idle AGVs since 2000.", "Bruno et al. 2000")]),
      """
## The idea in plain words
k-means splits the demand into k groups (clusters) and puts one AGV at the centre of each group. With demand at stations, a centre lands between the stations of its group, pulled toward the busy ones.
## The steps in the diagram
- 1. **Seed centres**: pick k starting centres among the stations (k-means++ picks them spread out, favouring busy stations).
- 2. **Assign**: each station joins its nearest centre.
- 3. **Move centres**: each centre moves to the weighted mean of its stations (weight = order rate).
- Repeat 2 and 3 until no centre moves. This loop is Lloyd's algorithm (1982).
- 4. **Snap to spots**: centres are points in space, so each one takes the nearest free park spot.
- 5. **Match AGVs** (red, because this is where AGVs move): the Hungarian method pairs idle AGVs with target spots so the total driving is smallest. Every AGV whose spot changed drives to its new one.
## Keywords
- **Weighted mean**: an average position where busy stations count more.
- **Hungarian method**: a classic algorithm for the cheapest one-to-one assignment.
- **k-median**: like k-means, but with real path distances and centres restricted to spots. Bruno, Ghiani and Improta (2000) used it for idle AGVs; Lee, Park and Jang (2024) tested it in a battery plant (slide 03 Evidence).
""", "Lloyd (1982); Bruno, Ghiani & Improta (2000)")

    # 3 A in the example
    S("rt-acase", EB, "In the example, k-means gives each station one AGV",
      R.alloc_strip("A") + tight([("Extras get no target", "With more idle AGVs than stations, each station is its own cluster; the 21st to 32nd AGV have no place.", "concern 1: confirmed"),
                                  ("Busy station: still one", "A single point never attracts two centres, so a hot station never holds two AGVs.", "concern 2: confirmed"),
                                  ("Constant re-solving", "Each change of k re-runs the matching; emptied station spots are refilled by chains of moves.", "concern 3: confirmed")]),
      """
## The idea in plain words
In this example there are almost always more idle AGVs than stations (99.7% of the time). Then k-means has nothing left to group: every station becomes its own cluster, and its centre sits exactly on the station.
## The picture
Each column is one station; the bar under it shows its class (dark grey = hot, mid grey = medium, light grey = cold). Black squares are AGVs with a target. Every station gets one, whatever its order rate. The red dashed squares in the grey box are the other 10 idle AGVs: k-means gives them no target at all. Red marks the same 10 AGVs on the Approach B slide.
## The three concerns
- **Extras get no target**: true. The order rates change where a centre sits, never how many centres a station gets. The extra AGVs wait wherever they happen to park; they only help as spares.
- **A busy station keeps one AGV**: true. When two orders come to a hot station within a minute, the second one waits for an AGV from farther away.
- **Re-solving at every change moves AGVs**: true. The next slide shows how many moves.
## Keywords
- **Cluster**: a group of stations served by one centre.
- **Spare AGV**: an idle AGV without a target. It can fill a gap, but nothing places it where gaps are likely.
""", "simulation of the example")

    # 4 moves
    S("rt-moves", EB, "Re-solving at every change keeps moving idle AGVs",
      R.moves_bars() + '<p class="kw" style="margin-top:18px">40% busy, 10 runs of 4 hours. At 60% busy, A re-solved needs 6.1 extra moves per order.</p>',
      """
## The idea in plain words
An extra move is a trip by an AGV that was already idle: parked, or driving to a park spot. Every extra move is one more AGV on the aisles, one more set of node reservations, and more battery used for no order.
## What the chart shows
- **k-means spread evenly, re-solved** (k-means over the whole floor, no demand weights): 23.3 extra moves per order. When k grows or shrinks by one, about a quarter of the target spots change, and the matching moves the AGVs to the new ones. The bar is cut; it would be eight times longer.
- **A re-solved at every change**: 2.06 moves per order. When an order takes a station's AGV, the matching refills that spot, often through a chain (one AGV moves in, another fills its old place).
- **One refill move per order** (A or B): 0.24 to 0.85. Only one short move is allowed after each order.
- **Only the new idle AGV moves**: 0 extra moves. The AGV must leave the drop point anyway, so its trip to a spot is not counted as extra.
## Why 60% busy is worse for re-solving
At 60% busy, the idle count falls below 20 for 27% of the time. Then the clusters really change shape whenever k changes, and A re-solved reaches 6.1 extra moves per order.
## Keywords
- **Extra move**: a relocation of an AGV that was already idle.
- **Chain of moves**: a refill that moves one AGV into a gap, which leaves a new gap for another AGV.
""", "simulation of the example")

    # 5 worth
    S("rt-worth", EB, "Approach B: value each extra AGV by its chance of use",
      split(R.worth_bars(), [("Plain rule", "The k-th AGV at a station is used only if k orders arrive there before a replacement comes."),
                             ("Formula", "worth = P(N ≥ k), where N is Poisson with mean rate × T and T = 60 s, about one empty trip.", "burst chance"),
                             ("Robust", "Two other formulas and any T from 30 to 120 s gave the same results within 0.3 s.")]),
      """
## The idea in plain words
Approach B asks a different question: how much is one more waiting AGV at this station worth? The first AGV at a station is used whenever an order comes. A second one is only used when a second order arrives before the first AGV has been replaced. A third one needs three orders in that short time, and so on.
## The chart
For each station class, the chance that the 1st, 2nd and 3rd waiting AGV is needed within 60 s. A hot station (72 orders per hour, 1.2 expected orders per minute) needs a 2nd AGV 34% of the time, more than a cold station needs its 1st (21%).
## Keywords
- **Burst**: two or more orders at one station within a short time.
- **T, replacement time**: how long it takes until another AGV refills the station, roughly one empty trip. 60 s here.
- **Poisson**: the standard model for orders that arrive at random. P(N >= k) is the chance of k or more orders in time T.
- **Robust**: an Erlang loss model and Daskin's ambulance formula, demand x (1 - q) x q^(k-1) with q = 0.4, gave nearly the same targets and the same results.
## Where it comes from
Daskin (1983) valued the k-th ambulance that covers a place in the same spirit: demand times the chance that the first k-1 are busy and the k-th is free.
""", "Daskin (1983); simulation of the example")

    # 6 table
    rows = [("1–4", "1st AGV at each hot station", "1", "0", "0"), ("5–10", "1st at each medium station", "1", "1", "0"),
            ("11–14", "2nd at each hot station", "2", "1", "0"), ("15–24", "1st at each cold station", "2", "1", "1"),
            ("25–30", "2nd at each medium station", "2", "2", "1"), ("31–34", "3rd at each hot station", "3", "2", "1")]
    tbl = ('<table class="tt" style="margin-top:40px"><thead><tr><th style="width:260px">Idle AGVs n</th><th>What the step adds</th>'
           '<th style="width:190px">Per hot</th><th style="width:190px">Per medium</th><th style="width:190px">Per cold</th></tr></thead><tbody>'
           + "".join(f'<tr{" class=\"hl\"" if a == "25–30" else ""}><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td><td>{e}</td></tr>' for a, b, c, d, e in rows)
           + "</tbody></table>")
    S("rt-table", EB, "Sorted worths give a nested target table",
      tbl + '<p class="kw" style="margin-top:22px">Each row is the previous row plus one AGV, so a change of one idle AGV changes one target only.</p>',
      """
## The idea in plain words
Sort all the worths from the last slide from high to low, and hand out idle AGVs in that order. The 1st AGV goes to the most valuable place, the 2nd to the next one, and so on. Each AGV takes the free spot nearest its station. The result is a table: for every possible number of idle AGVs n, how many should wait at each station.
## Reading the table
- With 1 to 4 idle AGVs, they go to the four hot stations.
- With 10, every hot and medium station has one.
- With 24, every station has one, and hot stations already have two.
- With 30 (highlighted, the usual case here), medium stations get their second AGV too.
## Why "nested" matters
Row n + 1 always equals row n plus one AGV. So when one AGV goes idle or leaves, only one target changes. k-means does not have this property: its answer for k and k + 1 can differ in many places, which is why re-solving moves so many AGVs.
## Keywords
- **Compliance table**: the name ambulance services use for such a precomputed plan (Gendreau, Laporte and Semet 2006; van Barneveld 2016).
- **Nested table**: each row contains the previous one (Sudtachat, Mayorga and McLay 2016).
- **Rank**: the position of a spot in the hand-out order. Rank 0 is the most valuable.
""", "Gendreau, Laporte & Semet (2006); Sudtachat et al. (2016)")

    # 7 B in the example
    S("rt-bcase", EB, "B places the 10 extra AGVs where bursts happen",
      R.alloc_strip("B") + tight([("Every station covered", "All 20 stations hold one AGV, like A, so a single order is answered fast everywhere."),
                                  ("Extras with a purpose", "The 10 extra AGVs wait at hot and medium stations, where a second order soon is likely."),
                                  ("Small changes", "One more or one fewer idle AGV changes one target, so few AGVs need to move.", "nested table")]),
      """
## The idea in plain words
Same 30 idle AGVs as on the k-means slide, but now every AGV has a job. The first 20 cover every station once. The other 10 are placed by their worth: a second AGV at each hot and medium station.
## The picture
Columns are stations, as before (dark grey bar = hot, mid grey = medium, light grey = cold). Black squares are the first AGV at each station; red squares are the 10 extra AGVs. Compare with the k-means picture, where the same 10 AGVs had no target.
## Keywords
- **Covered station**: a station with at least one idle AGV waiting nearby.
- **Extra AGV**: an AGV beyond one per station. Approach B places it where a burst is most likely.
""", "simulation of the example")

    # 8 runtime rules
    S("rt-rules", EB, "At runtime, B needs three small rules and no solver",
      tight([("1  AGV becomes idle", "It takes the nearest of the three most valuable free targets in the first n rows of the table.", "only this AGV moves"),
             ("2  Order arrives", "The nearest idle AGV takes it, parked or still driving to a spot.", "nearest available"),
             ("3  Refill, at most one", "After each order, one parked AGV may fill the most valuable gap: spare or 8+ ranks lower, rested 60 s, within 40 s.", "rank margin · hysteresis")])
      + '<p class="kw" style="margin-top:40px">Rebuild the table from measured station rates every 15 to 60 minutes.</p>',
      """
## The idea in plain words
The table is computed in advance. At runtime the fleet manager only looks up the table and applies three short rules, so there is no optimisation to run while AGVs wait.
## Rule by rule
- **1. AGV becomes idle**: n = number of idle AGVs. The targets are the first n spots of the table. The new idle AGV picks, among the three most valuable free ones, the one nearest to it. (Always taking the single most valuable gap is slightly faster but drives about 25% more.)
- **2. Order arrives**: the nearest idle AGV takes the order, even if it is still on its way to a spot. Its spot is released.
- **3. Refill**: after an order took an AGV, there may be an empty target. At most one parked AGV moves to fill the most valuable empty target, and only if: it is spare (its spot is not a target any more) or its own target ranks at least 8 places lower; it has rested at least 60 s since its last move; and the trip takes at most 40 s.
## Keywords
- **Rank margin**: the 8 places in rule 3. It is hysteresis: an AGV leaves its target only for a clearly more valuable one, so AGVs do not swap back and forth. Bike-sharing systems use target ranges for the same reason.
- **Spare AGV**: an idle AGV whose spot is outside the first n targets.
- **Rest time**: the minimum time between two moves of the same AGV.
""", "simulation of the example; Jagtenberg et al. (2015)")

    # 9 pseudocode A
    a1 = """
function KMeansTargets(k):
    k = min(k, stations.count)
    centres = SeedKMeansPlusPlus(stations, k)
    repeat
        for each station s:
            s.cluster = nearest centre
        for each centre c:
            c.pos = rate-weighted mean of
                    the stations in c
    until no centre moved
    targets = []
    for each centre, largest rate first:
        targets.add(spot nearest to c.pos
                    that is not in targets)
    return targets
"""
    a2 = """
function OnChange():      // idle or order
    idle = all idle AGVs
    targets = KMeansTargets(idle.count)
    cost[i][t] = travel(idle[i], targets[t])
    match = Hungarian(cost)
    for each (agv, spot) in match:
        if agv.spot != spot:
            SendToSpot(agv, spot)
    for each idle AGV with no match:
        if it has no spot, or its spot
           is now another AGV's target:
            SendToSpot(agv, nearest free
                       spot that is no target)
"""
    S("rt-codea", EB, "Approach A in pseudocode", two_code(a1, a2), """
## How to read it
Left: the k-means part, which turns k into a list of target spots. Right: the handler the fleet manager calls whenever the idle set changes, which is every time an AGV becomes idle or leaves for an order.
## Line by line, in plain words
- **min(k, stations.count)**: more centres than stations cannot help; without this line most k-means libraries warn or create duplicate centres.
- **SeedKMeansPlusPlus**: chooses starting centres spread out over the stations, favouring busy ones.
- **rate-weighted mean**: each centre moves to the average position of its stations, busy stations counting more.
- **Hungarian(cost)**: finds the one-to-one pairing of AGVs and target spots with the least total driving time.
- **SendToSpot**: reserve the spot, plan a route, send the move order.
## The milder variant
Call only this for the new idle AGV: send it to the nearest free target, or to the nearest free spot when all targets are taken. No other AGV moves. In the example this needs no extra moves but answers more slowly (15.7 s mean instead of 12.2 s).
""", "Lloyd (1982); doc section Approach A in pseudocode")

    # 10 pseudocode B offline
    b1 = """
T = 60 s                                  // about one empty trip

function Worth(s, k):                     // chance a k-th AGV at s is needed
    mu = s.rate * T                       // expected orders at s within T
    return 1 - sum(e^-mu * mu^i / i!  for i = 0 .. k-1)

function BuildTable():                    // run again when the rates change
    count[s] = 0 for every station;  taken = {}
    table = []                            // table[r] = spot with rank r
    repeat spots.count times:
        s = station with the largest Worth(s, count[s] + 1)
        spot = spot nearest to s that is not in taken
        table.add(spot);  taken.add(spot);  count[s] += 1
    return table                          // n idle AGVs: targets = table[0 .. n-1]
"""
    S("rt-codeb1", EB, "Approach B in pseudocode: build the table offline", code(b1, 24, "margin-top:36px")
      + '<p class="kw" style="margin-top:22px">Rates come from the last 15 to 60 minutes of orders per station. For many close stations, use zones and add their rates.</p>',
      """
## How to read it
This part runs offline, for example every 15 to 60 minutes, from measured order rates. It produces one list: the table. Rank 0 is the most valuable spot.
## Line by line, in plain words
- **T**: the replacement time, about one empty trip. The results hardly change between 30 and 120 s.
- **Worth(s, k)**: the chance that k or more orders arrive at station s within T. The sum is the Poisson formula for 0 to k-1 orders; one minus it gives k or more.
- **BuildTable**: hand out one AGV at a time to the station where the next AGV is worth most, and give it the nearest free spot of that station.
- **taken**: a spot is used once, so a busy station's second AGV gets its second-nearest spot.
## Why this is cheap
50 spots and 20 stations: the whole table costs about a thousand Worth calls, done in well under a millisecond.
## Keywords
- **Zone**: a group of close stations treated as one, with their rates added. In the example each station is its own zone.
""", "Daskin (1983); doc section Approach B in pseudocode")

    # 11 pseudocode B runtime
    b2 = """
function OnIdle(agv):
    n = idle AGVs, agv included
    gaps = free spots in table[0..n-1]
           (in rank order)
    if gaps is empty:
        spot = nearest free spot
    else:
        spot = nearest of gaps[0..2]
    Reserve(spot, agv)
    SendToSpot(agv, spot)

function OnOrder(order, now):
    agv = idle AGV nearest the station
    if none: queue order; return
    Release(agv.spot); Dispatch(agv, order)
    Refill(now)
"""
    b3 = """
function Refill(now):     // at most one move
    n = idle AGVs
    gap = first free spot in table[0..n-1]
    if none: return
    donors = parked idle AGVs with
        now - lastMove >= 60 s  and
        (spot not in table[0..n-1]  or
         rank(spot) >= rank(gap) + 8)
    d = donor nearest to gap
    if d and travel(d, gap) <= 40 s:
        Release(d.spot)
        Reserve(gap, d)
        SendToSpot(d, gap)
        d.lastMove = now
"""
    S("rt-codeb2", EB, "Approach B in pseudocode: the three runtime rules", two_code(b2, b3), """
## How to read it
Three handlers. OnIdle runs when an AGV finishes an order, OnOrder when a new order arrives, Refill right after each dispatch.
## Line by line, in plain words
- **table[0..n-1]**: the targets for the current number of idle AGVs.
- **gaps**: targets with nobody on them or on the way to them.
- **nearest of gaps[0..2]**: among the three most valuable gaps, take the nearest one; this keeps empty driving down.
- **Reserve / Release**: reserve the spot the moment it is chosen, so two AGVs never head for the same spot (slide 05 Priority).
- **OnOrder**: the nearest idle AGV wins even if it is still driving to its spot. If no AGV is idle, the order waits and the next AGV that finishes takes it directly.
- **Refill**: at most one move per order. The donor must be spare or hold a target at least 8 ranks lower (the margin), must have rested 60 s, and the trip must be 40 s or less.
## Tuning knobs
- Margin 8 gives the shortest waits; no margin (spares only) gives the fewest moves.
- A 20 s trip limit allowed almost no refills in the example; 60 s was slightly faster with 10 to 50% more moves.
""", "doc section Approach B in pseudocode")

    # 12 results
    S("rt-results", EB, "In simulation, B with one refill per order was fastest",
      R.results_bars() + '<p class="kw" style="margin-top:14px">40% busy, 10 runs of 4 hours, same orders for every policy. 95% of orders within: 19.6 s (B, margin 8), 21.0 s (A re-solved), 37.0 s (nearest spot).</p>',
      """
## What the chart shows
Each row is one parking policy, sorted by mean response time. Left bars: mean response time in seconds. Right bars: extra moves of idle AGVs per order. Red row: the recommended setting.
## What it means
- **Any plan beats nearest-spot parking** (21.5 s): the nearest spots are mostly pockets in the middle of the floor, far from the stations on the walls.
- **The move rule matters more than the targets**: with one refill move per order, both approaches came within 0.5 s of full re-solving.
- **Without any relocation, B beats A**: 14.4 s against 15.7 s, and at hot stations 30.4 s against 33.6 s for 95% of orders. B's extra AGVs already wait where bursts happen.
- **B needs fewer refill moves**: 0.24 per order against 0.66 for A at the same response, because in A every order empties one of the 20 station targets.
- **B with margin 8 was fastest**: 11.5 s mean with 0.85 extra moves per order, against 12.2 s and 2.06 moves for A re-solved.
## The cost
B drives more empty distance (27.7 to 35.2 km per hour for the fleet, against 21.5 for A re-solved), because AGVs go to the most valuable gaps, not the nearest ones.
## Other loads
At 20% busy: B margin 8 had 11.0 s and 1.0 move per order; A re-solved 11.4 s and 1.2. At 60% busy: 13.5 s and 0.42 against 14.4 s and 6.1.
## Limits of the test
No traffic delays were modelled. Real traffic slows every policy, and extra moves add traffic, so policies with many moves would do worse than shown.
""", "simulation of the example (doc: Test in a simulation)")

    # 13 elsewhere
    rows = [("Ambulances", "Compliance tables, nested (Gendreau 2006; Sudtachat 2016; van Barneveld 2016)", "Precompute targets per number of free vehicles; cap relocations."),
            ("Ambulances", "Dynamic MEXCLP (Jagtenberg 2015)", "Move only the vehicle that just became free: late arrivals 9.5% → 7.9%, no extra trips."),
            ("Robotaxis", "Rebalancing by linear program; forecast + MPC (Pavone 2012; Iglesias 2018)", "Re-plan empty moves every 5 to 15 min from forecast demand."),
            ("Bike sharing", "Min–max target ranges (Schuijbroek 2017)", "Fix only stations outside their range: fewer moves."),
            ("Factory AGVs", "k-median spreading (Bruno 2000; Lee 2024)", "17% shorter waits, but more idle driving and charging.")]
    tbl = ('<table class="tt" style="margin-top:44px"><thead><tr><th style="width:270px">Field</th><th style="width:700px">Method</th><th>Lesson for AGVs</th></tr></thead><tbody>'
           + "".join(f'<tr><td>{a}</td><td>{b}</td><td class="s">{c}</td></tr>' for a, b, c in rows) + "</tbody></table>")
    S("rt-prior", EB, "Ambulances, robotaxis and bike sharing use the same ideas", tbl, """
## The idea in plain words
Waiting vehicles that must answer random calls fast is an old problem. Ambulance services have the most tested answers, and they match the simulation: plan targets in advance, move mainly the vehicle that just became free, and limit the other moves.
## Row by row
- **Compliance tables**: a table that lists where the free ambulances should wait for each number of free ambulances. Used in practice. Nested tables (each row adds to the previous) limit how many vehicles move at once. van Barneveld (2016) adds a cap on relocations.
- **Dynamic MEXCLP** (Jagtenberg, Bhulai and van der Mei 2015): only the ambulance that just became free is sent, to the base where it adds the most expected coverage; vehicles on the way count at their destination. Late arrivals fell from 9.5% to 7.9% in an urban case, with no extra trips. Approach B's rule 1 is the same idea.
- **Limiting relocations** (van Barneveld, Bhulai and van der Mei 2016): a small number of relocations already gives near-optimal performance.
- **Robotaxis**: empty cars are rebalanced between stations by a linear program (Pavone et al. 2012; Zhang and Pavone 2016, re-solved every 15 minutes) or by model predictive control with a demand forecast, re-planned every 5 minutes (Iglesias et al. 2018: mean wait 29 s instead of 283 s for purely reactive rebalancing).
- **Bike sharing**: each station gets a minimum-maximum range, not one target, and trucks only fix stations outside it (Schuijbroek, Hampshire and van Hoeve 2017). B's rank margin plays the same role.
- **Factory AGVs**: k-median spreading cut waiting by 17% in a battery plant, but more idle driving raised charging time from 17.2% to 20.9% (Lee, Park and Jang 2024).
## Also in the doc
Approximate dynamic programming for ambulances (Maxwell et al. 2010), deep reinforcement learning for ride-hailing (Jiao et al. 2021) and for overhead hoist vehicles in chip fabs (Ahn and Park 2021). They can do better but need much more data and tuning.
""", "see Sources: runtime distribution")

    # 14 recommendation
    rec = [("Table", "Build the target table from station rates; use only the on-idle rule. Example: 33% faster than nearest spot, no extra moves."),
           ("Refill", "Add one refill move per order from spare AGVs (0.24 extra moves per order)."),
           ("Margin", "Lower the rank margin toward 8 only if waits still need it; each step buys speed with moves."),
           ("Rebuild", "Rebuild the table from measured rates every 15 to 60 minutes."),
           ("Measure", "Log response times and every relocation; tune T, the margin and the move limits from the log.")]
    body = '<div class="rows" style="margin-top:44px">' + "".join(
        f'<div class="row" style="grid-template-columns:300px 1fr;font-size:28px;padding:16px 0"><span class="k" style="font-family:\'Inter Tight\',Arial,sans-serif;font-weight:600;font-size:28px">{i}  {k}</span><span class="v">{v}</span></div>'
        for i, (k, v) in enumerate(rec, 1)) + "</div>"
    S("rt-recommend", EB, "Start with the table, then add refill moves", body
      + '<p class="kw" style="margin-top:28px">Use k-means only when orders start at scattered places; even then, move the new idle AGV plus at most one refill.</p>',
      """
## The idea in plain words
Build Approach B in steps and measure after each one, so every added move is paid for by a measured gain.
## Step by step
- **1. Table**: the offline table plus rule 1 and rule 2. No relocations at all. In the example this already cut the mean response from 21.5 s to 14.4 s.
- **2. Refill**: allow one refill move per order, from spare AGVs only. Mean 12.6 s with 0.24 extra moves per order.
- **3. Margin**: also allow AGVs whose target ranks at least 8 places lower to refill. Mean 11.5 s with 0.85 extra moves per order. A margin of 15 sat in between.
- **4. Rebuild**: order rates drift during a shift; rebuild the table from the last 15 to 60 minutes. Keep the old table until the new one is ready.
- **5. Measure**: log per order the response time and which rank served it, and log every relocation with its distance.
## When k-means still fits
If orders start at scattered places rather than fixed stations, k-median over recent order positions is a fair start. Even then, avoid re-solving and re-matching everything at every change.
## Starting values
T = 60 s, nearest of the 3 most valuable gaps, 1 refill per order, margin 8, longest refill trip 40 s, rest 60 s, rebuild every 15 to 60 min.
""", "doc section Recommendation and starting parameters")


SOURCES = [("Lloyd 1982", "Least squares quantization (k-means), IEEE T-IT"), ("Cortés et al. 2004", "Coverage control for mobile sensing networks"),
           ("Daskin 1983", "Maximum expected covering location model"), ("Gendreau, Laporte & Semet 2006", "Expected coverage relocation, JORS"),
           ("van Barneveld 2016", "Compliance tables for ambulances, IJOC"), ("Sudtachat, Mayorga & McLay 2016", "Nested compliance tables, Omega"),
           ("Jagtenberg, Bhulai & van der Mei 2015", "Real-time ambulance redeployment"), ("van Barneveld, Bhulai & van der Mei 2016", "Effect of relocations, EJOR"),
           ("Maxwell et al. 2010", "Approximate dynamic programming, IJOC"), ("Bélanger, Ruiz & Soriano 2019", "Review of EMS models, EJOR"),
           ("Pavone et al. 2012", "Robotic load balancing, IJRR"), ("Zhang & Pavone 2016", "Mobility-on-demand control, IJRR"),
           ("Iglesias et al. 2018", "Data-driven MPC for mobility-on-demand, ICRA"), ("Jiao et al. 2021", "Ride-hailing repositioning with deep RL"),
           ("Schuijbroek, Hampshire & van Hoeve 2017", "Bike sharing rebalancing, EJOR"), ("Ahn & Park 2021", "Idle overhead hoist rebalancing, IISE Trans."),
           ("Roy et al. 2015", "Dwell points in vehicle-based warehouses, EJOR")]


def add_sources(S):
    body = '<div class="src">' + "".join(f'<p><b>{a}</b> · {b}</p>' for a, b in SOURCES) + "</div>"
    S("sources-rt", "Sources", "Sources: runtime distribution", body, """
## Full references
Every source with its link is in the doc "AGV Parking Locations: A Reference", section Sources, list "Runtime distribution". The simulation of the example is described in the doc section "Test in a simulation of the example".
""", "AGV Parking Locations: A Reference")
