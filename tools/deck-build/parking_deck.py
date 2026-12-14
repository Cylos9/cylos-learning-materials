"""Write the AGV parking deck sources (slides + css + deck.json) for build.py.

Usage: python3 parking_deck.py   -> /mnt/project-files/_build/decks/source/parking
Then:  python3 build.py ../parking ../../parking.html
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import parking_figs as F
import runtime_slides as RS

SRC = "/mnt/project-files/_build/decks/source"
D = f"{SRC}/parking"
os.makedirs(f"{D}/slides", exist_ok=True)

css = open(f"{SRC}/traffic/deck.css").read() + """
.split{display:grid;grid-template-columns:auto minmax(0,1fr);gap:72px;margin-top:36px;align-items:start}
.side{display:flex;flex-direction:column;gap:30px;padding-top:8px}
.side .item{padding-top:20px;gap:8px}
.side .item h3{font-size:32px}
.side .item .desc{font-size:26px;line-height:1.4}
.pair{display:flex;gap:56px;margin-top:36px}
.cap{margin:10px 0 0;font-size:26px;font-weight:600;color:var(--ink)}
.cols3.tight{margin-top:36px;gap:56px}
.cols3.tight .item{padding-top:18px;gap:8px}
.cols3.tight .item h3{font-size:28px}
.cols3.tight .item .desc{font-size:24px;line-height:1.4}
.minis{display:grid;grid-template-columns:repeat(5,300px);justify-content:space-between;margin-top:72px}
.mini{display:flex;flex-direction:column;gap:12px}
.mini h3{margin:18px 0 0;padding-top:20px;border-top:2px solid var(--rule);font-family:'Inter Tight',Arial,sans-serif;font-size:32px;font-weight:600;color:var(--ink)}
.mini p{margin:0;font-size:24px;line-height:1.4;color:var(--ink-muted)}
.stack{display:flex;flex-direction:column;gap:28px}
.split .fig,.pair .fig,.stack .fig,.minis .fig{margin-top:0}
.src{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:72px;margin-top:40px}
.src p{margin:0;padding:10px 0;border-bottom:1px solid var(--rule-soft);font-size:21px;line-height:1.35;color:var(--ink-muted)}
.src p b{color:var(--ink);font-weight:600}
"""
open(f"{D}/deck.css", "w").write(css)

slides = []


def S(sid, eyebrow, title, body, notes, src, cls=""):
    c = f' class="{cls}"' if cls else ""
    slides.append((sid, f'<section id="{sid}"{c}>\n<p class="eyebrow">{eyebrow}</p>\n<h2 class="title">{title}</h2>\n{body}\n'
                        f'<div class="footer"><span>Source: {src}</span><span>1 / 1</span></div>\n<aside>{notes.strip()}</aside>\n</section>\n'))


def side(items):
    out = ['<div class="side">']
    for it in items:
        kw = f'<p class="kw">{it[2]}</p>' if len(it) > 2 else ""
        out.append(f'<div class="item"><h3>{it[0]}</h3><p class="desc">{it[1]}</p>{kw}</div>')
    return "".join(out) + "</div>"


def tight(items):
    out = ['<div class="cols3 tight">']
    for it in items:
        kw = f'<p class="kw">{it[2]}</p>' if len(it) > 2 else ""
        out.append(f'<div class="item"><h3>{it[0]}</h3><p class="desc">{it[1]}</p>{kw}</div>')
    return "".join(out) + "</div>"


def split(fig, items):
    return f'<div class="split"><div>{fig}</div>{side(items)}</div>'


def pair(a, ca, b, cb):
    return f'<div class="pair"><div>{a}<p class="cap">{ca}</p></div><div>{b}<p class="cap">{cb}</p></div></div>'


POLICY_NOTE = """
## How to read the picture
- Top view of one small warehouse, the same on every policy slide so you can compare.
- Grey lanes with dots are aisles; each dot is a node of the grid map. Light grey blocks are racks.
- S1 to S6 are stations where AGVs pick up or drop loads.
- Red square: the AGV that just became idle. Its dashed red line is the trip the policy makes it take.
- Black squares: other idle AGVs. Blue squares: AGVs that are working (carrying or going to a load).
- Dashed boxes are park spots (P); grey boxes with C are chargers.
"""

# 1 cover
slides.append(("cover", """<section id="cover" class="cover">
<div class="cover-bar"></div>
<p class="eyebrow">Research · AGV parking</p>
<h1 class="display">Where idle AGVs should wait</h1>
<p class="lead">Parking policies, how to choose spots, how to spread idle AGVs at runtime, how many spots you need, and how parking touches task assignment, path planning and traffic control.</p>
<div class="spacer"></div>
<p class="meta">Cylos · December 2026 · Based on the doc “AGV Parking Locations: A Reference” (44 sources)</p>
<aside>
## What this deck is
The slide version of the research doc "AGV Parking Locations: A Reference". The doc keeps every source and the exact numbers; the slides explain the ideas with drawings.
## Words used in this deck
- **Idle AGV**: a vehicle that has finished its task and has no new task yet.
- **Park spot** (also called dwell point, home location, staging position): the place where an idle AGV waits.
- **Parking policy**: the rule that decides where idle AGVs go.
- **Response time**: the time from a new order appearing to an AGV arriving at the pickup. Parking mostly exists to make this short.
</aside>
</section>
"""))

# 2 idea
S("idea", "01 The idea", "A park spot is where an AGV waits between tasks",
  split(F.idea(), [("Answer fast", "Park close to where the next order will appear, so the empty trip to it is short.", "response time · dwell point"),
                   ("Block no one", "A waiting AGV must stand where no other AGV needs to drive.", "side pocket · well-formed map"),
                   ("Charge while waiting", "If the spot has a charger, idle time becomes charging time.", "opportunity charging")]),
  """
## The idea in plain words
When an AGV finishes a drop and no order is waiting, the fleet manager has to send it somewhere. Leaving it where it is often blocks others; sending it far away makes the next order slow. A park spot is the planned answer to "where do you wait?".
## The picture
The red AGV finishes at S5 (step 1), then drives a short way to a free pocket next to S4 and waits there (step 2). The pocket is a small bay beside the aisle, so the aisle stays free.
## Keywords
- **Response time**: how long until an AGV reaches a new pickup. Good spots keep it short.
- **Dwell point**: the research name for a park spot (Egbelu 1993 and later papers).
- **Side pocket**: a cell beside the aisle, not on it. Parking there blocks no route.
- **Well-formed map**: a map where every park spot can be reached without driving through another park spot (Čáp et al. 2015). This is the formal version of "block no one".
- **Opportunity charging**: charging during natural idle time.
""", "Le-Anh & De Koster review (2004); Čáp et al. (2015)")

# 3 overview
minis = F.overview()
names = [("Central zone", "All idle AGVs go to one shared bay."), ("Distributed", "Small spots spread near the work."),
         ("Stay at drop-off", "Wait where the last drop happened."), ("Circulatory loop", "Keep driving round a loop."),
         ("Dynamic", "Move the spots as demand shifts.")]
body = '<div class="minis">' + "".join(f'<div class="mini">{m}<h3>{n}</h3><p>{d}</p></div>' for m, (n, d) in zip(minis, names)) + "</div>"
S("policies", "02 Policies", "Five classic parking policies", body, """
## What this slide shows
The five rules the research literature compares. The first four are "static": the spots are fixed when the system is designed. The fifth, dynamic positioning, changes the spots during the day.
## Where they come from
Egbelu (1993) and Van der Meer (2000) defined the four static rules; the Le-Anh and De Koster review (2004) summarises them. The next five slides take one policy each, on the same warehouse map, so you can compare them side by side.
## One-line summary of each
- **Central zone**: one shared bay, often with chargers.
- **Distributed**: several pockets near groups of stations.
- **Stay at drop-off**: do nothing, wait where you are.
- **Circulatory loop**: keep moving round a loop.
- **Dynamic**: recompute the spots as demand moves.
""", "Egbelu (1993); Van der Meer (2000); Le-Anh & De Koster (2004)")

# 4-7 static policies
S("central", "02 Policies · 1 of 5", "Central zone: one shared bay for all idle AGVs",
  split(F.central(), [("What it does", "After a drop with no new order, the AGV drives to one shared parking bay, often beside the chargers."),
                      ("Good for", "Small sites, and keeping idle AGVs and charging in one place, away from traffic."),
                      ("Watch out", "Long empty trips to far stations, and a queue at the bay entrance when many AGVs return at once.")]),
  """
## The idea in plain words
Every idle AGV goes home to the same place, like taxis returning to one rank. Simple to build and easy to understand.
## The picture
The red AGV finishes at S5 and drives along the bottom aisle to the central bay on the left (two chargers, three park spots). The grey dashed line shows the cost: when the next order appears at S3, the AGV must cross the whole site empty.
""" + POLICY_NOTE + """
## Keywords
- **Central zone**: one designated parking area that buffers idle vehicles; it can sit near busy stations or near chargers (Le-Anh & De Koster).
- **Empty trip**: driving without a load to reach the next pickup. Central parking makes these long for far stations.
""", "Egbelu (1993); Le-Anh & De Koster review (2004)")

S("distributed", "02 Policies · 2 of 5", "Distributed: small spots spread near the work",
  split(F.distributed(), [("What it does", "The AGV drives to a free spot nearby, chosen from several pockets placed beside groups of stations."),
                          ("Good for", "Short and even response times across the whole site."),
                          ("Watch out", "Needs a rule to pick the spot, and every pocket must sit off the through-routes.")]),
  """
## The idea in plain words
Instead of one big rank, many small ones. Idle AGVs spread out, so wherever the next order appears, some AGV is close.
## The picture
Six pockets: two above the top aisle, two below the bottom aisle, one on each side. Three are already taken by black AGVs. The red AGV finishes at S6 and takes the free pocket two cells away.
""" + POLICY_NOTE + """
## Keywords
- **Distributed dwell points**: several parking places; an idle vehicle is routed to one of them (Le-Anh & De Koster).
- **Spreading**: choosing spots so idle AGVs cover different areas. A battery-plant study cut average waiting time by about 17% by spreading AGVs instead of sending each to its nearest spot (Lee, Park & Jang 2024). See the evidence slide.
- **Through-route**: an aisle node other AGVs need to pass. Pockets must not be on one.
""", "Le-Anh & De Koster review (2004); Lee, Park & Jang (2024)")

S("dropoff", "02 Policies · 3 of 5", "Stay at drop-off: no extra trip, but it blocks",
  split(F.drop_off(), [("What it does", "The AGV simply stops where it delivered and waits there for its next order."),
                       ("Good for", "Very quiet systems, or stations that are pockets off the main aisle."),
                       ("Watch out", "The AGV blocks the station and the aisle in front of it, so other AGVs wait behind it.")]),
  """
## The idea in plain words
Do nothing: the AGV stays where its last task ended. No extra driving, and if the next pickup is nearby it is already close.
## The picture
The red AGV delivered at S5 and stays on the aisle node in front of it. The blue AGV on the right needs to drop at S5 and has to wait. The blue AGV on the left only wants to pass along the aisle and also has to wait.
This is exactly the problem Open-RMF users reported: with "do nothing" after a task, the first robot stays on the waypoint in front of the station and the next one cannot reach it (Open-RMF discussion #515).
""" + POLICY_NOTE + """
## Keywords
- **Point of release / drop-off point**: the place where the AGV released its load.
- **Blocking**: one vehicle standing on a node another vehicle needs. With node reservation it never moves away on its own.
## When it is acceptable
Only when the drop spot is itself a pocket off the aisle and no pending order needs that station. Fleet managers such as OTTO allow parking at work endpoints, but move the AGV away when the endpoint is needed.
""", "Van der Meer (2000); Open-RMF discussion #515")

S("loop", "02 Policies · 4 of 5", "Circulatory loop: keep driving until an order arrives",
  split(F.circulatory(), [("What it does", "Idle AGVs drive round a fixed loop past all stations, and leave it when they get an order."),
                          ("Good for", "Old single-loop guide-path systems, where a vehicle always passes every station."),
                          ("Watch out", "Uses energy and adds traffic all day; rarely used with modern AMRs.")]),
  """
## The idea in plain words
Like a bus that never stops circling: an idle AGV is always on the move, so it will soon pass any station that calls.
## The picture
Two red idle AGVs drive clockwise round the outer aisle (arrows show the direction). They leave the loop when they receive an order.
""" + POLICY_NOTE + """
## Keywords
- **Circulatory loop**: one or more cruising loops on which idle vehicles circulate until they get an order (Le-Anh & De Koster).
- **Single-loop layout**: an early AGV layout where all stations sit on one loop. Most dwell-point papers (Egbelu 1993, Gademann & van de Velde 2000, Lee & Ventura 2001) study these.
## Why it is rare today
Driving costs battery, wears the vehicle, and puts idle AGVs into traffic where they slow working ones.
""", "Egbelu (1993); Le-Anh & De Koster review (2004)")

S("dynamic", "02 Policies · 5 of 5", "Dynamic positioning: spots follow the demand",
  pair(F.dynamic("am"), "Morning: orders come from the top stations", F.dynamic("pm"), "Afternoon: demand moves down, idle AGVs follow")
  + tight([("What it does", "Spots are recomputed when the demand pattern changes, and idle AGVs move to the new spots."),
           ("Good for", "Demand that shifts during the day, such as inbound work early and outbound later."),
           ("Watch out", "Each move is an empty trip; it needs a demand estimate and must save more than it costs.")]),
  """
## The idea in plain words
The best place to wait depends on where orders come from, and that changes. Dynamic positioning recomputes the spots when demand shifts and moves idle AGVs to match.
## The picture
Red-shaded stations have high demand. Left: in the morning the top stations are busy and two idle AGVs wait in the top pockets. Right: demand has moved to the bottom stations, so the two AGVs drive (red dashed) to the bottom pockets. Dashed outlines show where they were.
""" + POLICY_NOTE + """
## Keywords
- **Dynamic positioning**: dwell points updated as pickup demand changes (Kim 1995; Chang & Egbelu 1996; Hu & Egbelu 2000; Bruno, Ghiani & Improta 2000).
- **Demand estimate**: a forecast of requests per station per hour. Hu & Egbelu re-solve when the ratio of remaining pickups between areas changes.
## Cost
Moving AGVs costs energy. In Lee, Park & Jang (2024), the spreading policy raised the share of time spent charging from 17.2% to 20.9%.
""", "Hu & Egbelu (2000); Bruno, Ghiani & Improta (2000)")

# 9 evidence
S("evidence", "03 Evidence", "Spreading idle AGVs cut waiting time by 17%",
  F.evidence() + '<p class="kw" style="margin-top:20px">9-AGV battery plant, tested in a factory emulator. Parking matters most at low and medium load; when AGVs are rarely idle, the rule hardly matters.</p>',
  """
## What the chart shows
One real case study (Lee, Park & Jang, Winter Simulation Conference 2024): a battery plant with 9 AGVs, tested in a factory emulator. Grey bars: each idle AGV goes to its nearest park spot. Red bars: idle AGVs are spread over the track with a k-median rule.
- Average waiting time fell from 136.4 s to 113.2 s, about 17%.
- Average delivery time fell from 275.9 s to 249.8 s, about 9%.
- Time spent charging rose from 17.2% to 20.9%, because spreading means more driving.
## Keywords
- **k-median**: pick k places so the average distance from every point to its nearest chosen place is smallest. Here it spreads idle AGVs evenly.
- **Load (utilisation)**: how busy the fleet is. Chang & Egbelu (1996) found that in very busy systems the dwell-point rule hardly matters, because AGVs are almost never idle.
## Other evidence
Van der Meer (2000): a good dwell-point strategy cuts load waiting time considerably, especially with advance notice of new loads. Lee & Ventura (2001): optimal dwell points beat the other positioning rules on loop layouts.
""", "Lee, Park & Jang (2024); Chang & Egbelu (1996) via review")

# 10 off-route
S("offroute", "04 Choosing spots", "Rule one: park where nobody needs to drive",
  pair(F.offroute(False), "In the cross aisle: blocks a working AGV", F.offroute(True), "In a side pocket: nobody is blocked")
  + tight([("Off the routes", "Any two endpoints must connect without crossing another parking place.", "well-formed map"),
           ("Not a task spot", "Never rest on a pickup or drop spot that a pending order needs."),
           ("Room to leave", "Fit the full footprint with load, and room to rotate out.")]),
  """
## The idea in plain words
Before thinking about "close to demand", throw out every spot that can block traffic. These are hard rules: a spot that breaks one is not a candidate.
## The picture
Left: the red idle AGV parks in the middle of the cross aisle. The blue AGV wants to drive up the cross aisle to S2 and is blocked. Right: the red AGV parks in a pocket on the right side; the blue AGV drives straight through to S2.
## The three rules
- **Off the routes**: the "well-formed" condition. Čáp, Vokřínek & Kleiner (2015) call a map valid when any two endpoints can be connected by a path that keeps clear of all other endpoints; Ma et al. (2017) use the same idea for pickup-and-delivery. Their planners are proven never to get stuck only on such maps.
- **Not a task spot**: Ma et al. send an idle agent away from any delivery spot of a pending task; otherwise the task can never finish.
- **Room to leave**: the whole vehicle with its load must fit with safety clearance (site safety standards such as ISO 3691-4), and a differential-drive AGV needs room to rotate out.
""", "Čáp, Vokřínek & Kleiner (2015); Ma et al. (2017)")

# 11 demand
dsvg, best = F.demand()
S("demand", "04 Choosing spots", "Then place spots close to the demand",
  split(dsvg, [("Weight the stations", "Count requests per hour at each station; busy stations pull spots toward them.", "Numbers here are made up for the example"),
               ("Solve a p-median", "Pick the k spots that make demand-weighted travel smallest; on a grid this is a quick search.", "p-median for average · p-center for worst case"),
               ("Check in simulation", "Models ignore congestion and charging, so test the result before trusting it.")]),
  """
## The idea in plain words
Among the safe spots, choose the ones closest to where orders appear, counting busy stations more.
## The picture
Each station shows its requests per hour (made-up numbers; darker red = busier). There are ten candidate pockets. For three idle AGVs, the three red spots are the ones that give the smallest total of "requests per hour times grid distance to the nearest AGV". This was computed for the drawing with a shortest-path search on the grid.
## Keywords
- **p-median**: choose p facilities to minimise the average (demand-weighted) distance. Used for mean response time (Hu & Egbelu 2000; Ventura, Pazhani & Mendoza 2015).
- **p-center / set covering**: choose spots to minimise the worst distance instead. Used for maximum response time.
- **Facility location**: the general family of these problems.
## What the papers add
Egbelu (1993) solved loops analytically; Gademann & van de Velde (2000) and Lee & Ventura (2001) found fast exact methods for loops; Ventura et al. (2015) wrote MILP models and a genetic algorithm for general grids. The Le-Anh & De Koster review warns that most models ignore safety, congestion and charging.
""", "Hu & Egbelu (2000); Ventura, Pazhani & Mendoza (2015)")

# 12 priority
# The approved live figure is kept as a file: F.priority_flow() now draws a slightly different, wider version.
PRIO_LIVE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "parking_prio_live.svg")).read()
S("priority", "05 Priority", "When an AGV goes idle, decide in this order",
  PRIO_LIVE + '<p class="kw" style="margin-top:12px">Engineering practice combined from the literature, Open-RMF and OTTO: a default to test, not a published standard.</p>',
  """
## The idea in plain words
Each time an AGV becomes idle, run a short checklist from left to right.
- **Battery low?** If below the charge threshold, reserve a free charger and go charge. Open-RMF does this with a recharge threshold and a "finishing request" of charge, park or nothing.
- **Legal rest spot?** If the AGV already stands on a node marked parking-capable that blocks nothing and no pending order needs, staying costs nothing. OTTO allows parking at work endpoints and reports up to 50% less dedicated parking space.
- **Best free spot by coverage**: choose the free spot that most lowers expected response time, given where the other idle AGVs already are (the k-median idea). Nearest free spot is the simple fallback, but spreading did better in the battery-plant study.
- **Reserve it now**: mark the spot taken at once, before driving (next slide).
## Two extras
- The trip to a park spot is low priority: if an order arrives on the way, the AGV takes it.
- Tie-breaker: between two similar spots prefer one with a charger, and give charger spots to the lowest-battery AGVs. Overflow areas only when forward spots are full.
""", "Open-RMF docs; OTTO Motors; Lee, Park & Jang (2024)")

# 13 reserve
S("reserve", "05 Priority", "Reserve the spot the moment you assign it",
  pair(F.reserve("bad"), "Chosen on arrival: both want P1", F.reserve("good"), "Reserved at assignment: no conflict")
  + tight([("Why it happens", "Two idle AGVs pick the same free spot, drive there, and block each other."),
           ("The fix", "Mark the spot taken when it is assigned: one unique spot per AGV.", "Open-RMF discussion #515"),
           ("Chargers too", "Chargers are spots as well; reserve one before the AGV drives.")]),
  """
## The idea in plain words
A spot is "free" only until someone claims it. If you check freedom when the AGV arrives instead of when you choose, two AGVs can choose the same spot.
## The picture
Left: the red and black AGVs both become idle and both pick P1, the nearest free spot. They meet in front of it and wait on each other: a deadlock. Right: P1 is reserved for the red AGV the moment it is assigned, so the black AGV is given P2.
## Real case
Open-RMF users saw exactly this with parking and charger waypoints; the maintainers' answer was to give each robot its own spot (Open-RMF discussion #515).
## Keywords
- **Deadlock**: a set of vehicles each waiting for another in the set, so none can move.
- **Reservation**: marking a resource (node, spot, charger) as owned by one vehicle until it releases it.
""", "Open-RMF discussion #515")

# 14 lane
S("lane", "05 Priority", "Deep lanes: last in, first out",
  split(F.deep_lane(), [("Only the front leaves", "In a dead-end lane, the AGV nearest the aisle is the only one free to go."),
                        ("Fill from the back", "Send arriving AGVs to the deepest free spot; dispatch from the front."),
                        ("Blocked but needed?", "Weigh moving the blockers against using another AGV.", "Yokogawa patent US 12,282,312")]),
  """
## The idea in plain words
A lane of spots with one way in saves floor space, but it behaves like a stack of plates: the last one in is the first one out.
## The picture
Three AGVs park in a dead-end lane. The red one at the front can leave straight onto the aisle. The black ones behind it cannot leave until the ones in front move.
## Rules that follow
- Fill deep spots first, so later arrivals do not trap earlier ones.
- When an order arrives, prefer the AGV that can leave without moving others.
- If a trapped AGV must leave (for example it is the only one with enough battery), the manager compares the cost of moving the blockers with the cost of using another AGV. A Yokogawa patent on robot staging areas describes exactly this cost comparison.
## Keywords
- **LIFO**: last in, first out.
- **Staging area**: a zone where ready robots wait, often with chargers and maintenance spots.
""", "Yokogawa, Robot staging area management (2025)")

# 15a-o runtime distribution (two approaches, pseudocode, simulation)
RS.add(S, split, tight)

# 15 count
S("count", "07 How many", "Have at least one rest spot per AGV, plus spares",
  f'<div style="margin-top:40px">{F.count()}</div>'
  + tight([("Lower bound", "Planners are proven never to get stuck only with no fewer rest spots than AGVs.", "Ma et al. 2017"),
           ("What counts", "Park spots, chargers, and work spots where parking is allowed."),
           ("Spares", "Add about 10 to 20% for maintenance, faults and growth. This is an engineering choice.")]),
  """
## The idea in plain words
Every AGV can be idle at the same time (night shift, quiet hour). Each one then needs somewhere safe to stand.
## The picture
Six AGVs, six rest spots (two chargers and four park spots), plus two spare spots in red.
## Keywords
- **Lower bound**: Ma et al. (2017) prove their lifelong pickup-and-delivery planners always finish on "well-formed" maps, which need no fewer non-task rest spots than agents. With fewer, some AGV may have nowhere safe to wait.
- **What counts**: chargers count if an AGV may stay there while idle. Work spots count if parking there is allowed, but then the AGV must move when the spot is needed (OTTO).
- **Spares**: room for a broken AGV, one in maintenance, and new AGVs. The 10 to 20% figure is a common choice, not a published number; check it in simulation.
## Diminishing returns
Extra idle AGVs and spots cover less new ground each time (Ventura & Rieksts 2009). At high load, extra spots barely matter because AGVs are rarely idle.
""", "Ma et al. (2017); OTTO Motors; Ventura & Rieksts (2009)")

# 16 charging
S("charging", "08 Charging", "Put chargers inside the park bay",
  split(F.charging(), [("Opportunity charging", "Idle time spent on a charger spot becomes charging time.", "McHaney 1995, via review"),
                       ("Reserve chargers", "Give each AGV its own charger before it drives; add a wait pocket off the lane."),
                       ("Moves cost energy", "Spreading AGVs raised charging time from 17.2% to 20.9%; each move must pay off.", "Lee, Park & Jang 2024")]),
  """
## The idea in plain words
An AGV that waits anyway might as well charge. So put chargers where AGVs park, and treat a charger as a special park spot.
## The picture
One bay beside the aisle holds three chargers (C), a wait pocket (W) and four park spots. Two AGVs charge, one is parked. The red AGV has 18% battery, so it is sent to the free charger, which is reserved for it before it drives.
## Keywords
- **Opportunity charging**: using natural idle time to top up the battery (McHaney 1995, in the Le-Anh & De Koster review).
- **Wait pocket**: a spot beside the chargers, off the main lane, so an AGV waiting for a charger does not stand in traffic.
- **Battery capacity vs charger count**: Ebben (2001) found battery type and net capacity matter more than the number of battery stations.
## In practice
Open-RMF marks chargers with the same "is_parking_spot" flag as parking spots. Le-Anh's thesis recommends charging stations at or next to parking locations.
""", "Le-Anh & De Koster review (2004); Open-RMF docs; Lee, Park & Jang (2024)")

# 17 executor
ex = f'<div class="stack"><div>{F.executor(True)}<p class="cap">Parked in the aisle: the working AGV stops</p></div><div>{F.executor(False)}<p class="cap">Parked in a pocket: the aisle stays open</p></div></div>'
S("executor", "09 Traffic control", "A parked AGV never releases its node",
  f'<div class="split">{ex}{side([("Why", "In node reservation, a resting AGV holds its node with no end time."), ("Effect", "Any AGV whose path needs that node waits forever, unless something moves the parked one."), ("Rule", "Never rest on a through-route node; when it happens anyway, push the parked AGV (next slides).", "rolling node reservation")])}</div>',
  """
## The idea in plain words
With rolling node reservation, an AGV reserves a few nodes ahead and releases them after it passes. A parked AGV never passes anything, so its node is never released.
## The picture
Top: the blue AGV reserves three nodes ahead (blue boxes), as in a 3-node look-ahead rule. The fourth node is held by the red AGV parked in the aisle, so the reservation is refused and the blue AGV waits. Nothing in the reservation rules will ever change this. Bottom: the red AGV parks in a pocket beside the aisle, and the blue AGV's reservations move on freely.
## Keywords
- **Rolling (look-ahead) node reservation**: reserve the next n nodes, release a node once the AGV has left it. This is the zone-control family of execution rules.
- **Pushing**: an order from the fleet manager telling a parked AGV to move to another free spot. The next three slides cover it.
- **Wait-for graph**: who is waiting for whom. Parked AGVs must be in it, or deadlocks involving them are invisible.
""", "Traffic control layers doc; Open-RMF discussion #515")


# 18a-c pushing
S("push", "09 Traffic control · Pushing", "Pushing: send the parked AGV to another free spot",
  split(F.push_overview(), [("What it is", "The fleet manager orders an idle AGV that sits on a planned route to move to another free park spot."),
                            ("Why", "Nothing else will ever move an idle AGV, so without a push the working AGV waits forever."),
                            ("In research", "The same idea appears as push, priority inheritance, responsive wait and yielding.", "Ma et al. 2017 · Push and Rotate · PIBT · Open-RMF")]),
  """
## The idea in plain words
Even with good park spots, an idle AGV sometimes ends up where another AGV needs to drive (it stopped on a shared node, or a new route uses its node). Pushing is the fleet manager's answer: give the idle AGV a short order to move to another free park spot, so the route clears.
## The picture
1. The blue AGV gets an order and its route to S2 is planned up the cross aisle.
2. The planner sees an idle AGV parked on that route (dashed outline: where it was).
3. The fleet manager pushes it: the red AGV drives ahead of the blue one and turns into a free pocket, which was reserved for it first. The blue AGV then drives through without stopping.
## Where the idea appears in research
- **Ma et al. (2017)**: an idle agent standing on a delivery spot of a pending task moves to a free non-task rest spot. This is pushing to another park location in academic form.
- **Push and Swap (Luna & Bekris 2011)** and **Push and Rotate (de Wilde et al. 2014)**: to move forward, clear the next node by pushing blocking agents along a path to an empty node.
- **PIBT (Okumura et al.)**: the blocking agent inherits the blocked agent's priority and is forced out of the way.
- **Open-RMF ResponsiveWait**: idle robots move out of the way of other traffic automatically.
- **Jin et al. (2026)**: idle robots yield on demand instead of parking.
## Prevention first
Kiva's patent sends units with no task to park outside the expected traffic flow. Pushing handles the cases that good parking misses.
""", "Ma et al. (2017); de Wilde et al. (2014); Okumura et al.; Open-RMF #308")

S("pushrules", "09 Traffic control · Pushing", "Push early, push ahead, and lend priority",
  pair(F.push_direction(False), "Target behind the pusher: head-on, both stuck", F.push_direction(True), "Target ahead: both keep moving the same way")
  + tight([("Push at planning time", "Check every planned node against parked AGVs and push then, so the working AGV never stops."),
           ("Pick the spot carefully", "Free, reserved at once, off every active route, and ahead of the pusher or in a side branch."),
           ("Lend priority", "The pushed AGV inherits the pusher's priority so other traffic cannot stall it.", "PIBT priority inheritance")]),
  """
## The idea in plain words
A push is a small order, but a careless one creates a new blockage. Three rules keep it safe.
## The picture
A one-lane aisle. The blue AGV drives right; the red idle AGV stands in its way. Left: the push target is a pocket behind the blue AGV, so the red AGV has to drive towards it and they meet head-on. Right: the target pocket is ahead, so the red AGV moves the same way as the blue one, turns off, and the aisle is clear.
## The three rules
- **Push at planning time**: when a route is planned, check its nodes for parked AGVs and push immediately. Waiting until the executor refuses a reservation costs a full stop; keep that only as a fallback.
- **Pick the spot carefully**: the target must be free, reserved before the push starts (as in the Open-RMF reservation node), not on the pusher's remaining route or any other active route, and reachable without crossing the pusher.
- **Lend priority**: in PIBT, a blocking agent inherits the higher priority of the agent it blocks, so it can push others in turn. If it cannot move at all, it reports failure back and the higher-priority agent tries another way (backtracking).
""", "Okumura et al. (PIBT); Open-RMF reservation node")

S("pushlimits", "09 Traffic control · Pushing", "Keep pushing safe: limits that prevent new deadlocks",
  split(F.push_narrow(), [("Only working AGVs push", "Idle AGVs never push each other; a cool-down stops back-and-forth pushes.", "Open-RMF: idle robots negotiating endlessly"),
                          ("Push before narrow places", "In a dead end the blocker can only leave the way the pusher comes in, so wait outside."),
                          ("Keep free spots", "A push needs somewhere to go: keep at least two spare spots.", "Push and Rotate: complete with two empty nodes")]),
  """
## The idea in plain words
Pushing moves one AGV to free another, so it can start chains and loops. These limits keep it from creating the deadlocks it is meant to solve.
## The picture
The blue AGV must reach station S at the end of a dead-end lane, where an idle AGV waits. The blue AGV stops outside the lane; the red AGV is pushed out first, into a free pocket; then the blue AGV enters.
## The limits
- **Only working AGVs push**: Open-RMF found that two idle robots whose areas overlap can negotiate with each other endlessly. Letting only AGVs with a task push avoids that loop. Add a cool-down so the same AGV is not pushed back and forth.
- **Limit chains**: if the pushed AGV is blocked by another parked AGV, push that one too, but only to a small depth (for example 2 or 3). If the chain fails, re-plan the pusher around the blocker or let it wait.
- **Push before narrow places**: dead ends and single lanes have one exit, so clear them before the pusher enters.
- **Keep free spots**: Push and Rotate is proven complete only when at least two nodes are empty; Push and Swap needs at most n-2 agents on n nodes. The spare spots from the "how many" slide are what make pushing possible.
## Two more ideas
- **Give it the order**: if the blocking AGV is idle and suits a pending order, assigning it that order clears the route with no empty move. Hirayama et al. (2026) found that letting returning agents take new tasks mid-way mattered: turning it off raised service time 1.89 times in their hardest case.
- **Battery**: a pushed AGV with low battery goes to a free charger instead.
- **Executor**: the push is a normal order with normal reservations; the deadlock detector must see that the pusher waits for the pushed AGV.
""", "Open-RMF #308; de Wilde et al. (2014); Hirayama et al. (2026)")

# 18 layers
rows = [("Task assignment", "The park spot is where the next trip starts.", "Place spots by demand; let a new order interrupt a parking trip."),
        ("Path planner", "A parked AGV is an obstacle, or an agent the planner may move.", "Obstacle: keep spots off-route. Movable: the planner must plan it."),
        ("Reservation executor", "A parked AGV holds its node with no end time.", "Never rest on a through-route node; push it if one is needed."),
        ("Deadlock handling", "Two AGVs heading for one spot; full dead-end lanes.", "Reserve spots at assignment; include parked AGVs in the wait-for graph.")]
tbl = ('<table class="tt" style="margin-top:56px"><thead><tr><th style="width:380px">Layer</th><th style="width:620px">How parking affects it</th><th>What follows for spots</th></tr></thead><tbody>'
       + "".join(f'<tr><td>{a}</td><td>{b}</td><td class="s">{c}</td></tr>' for a, b, c in rows) + "</tbody></table>")
S("layers", "09 Traffic control", "Parking touches every layer of the fleet manager", tbl, """
## The idea in plain words
Parking is not a separate module you can bolt on. Each layer either starts from park spots or is constrained by them.
## Row by row
- **Task assignment**: an idle AGV's next trip starts at its park spot, so spots decide empty travel. A vehicle reaching its park spot is itself a moment to run dispatching (Le-Anh thesis). The review says parking should be part of the scheduling problem. Advance notice of loads lets an AGV head to the next pickup instead of parking (Van der Meer 2000).
- **Path planner (MAPF)**: if the planner treats parked AGVs as fixed obstacles, spots must be off-route; token passing and similar planners are proven complete only then (Ma et al. 2017). PIBT instead pushes idle agents aside every step, and is guaranteed to get every agent to its goal on maps where every pair of neighbouring nodes lies on a cycle (Okumura et al.).
- **Reservation executor**: see the previous slide.
- **Deadlock handling**: the circular waits from the reserve and deep-lane slides.
""", "Le-Anh thesis (2005); Ma et al. (2017); Okumura et al. (2019)")

# 19 yield
S("yield", "10 Alternative", "Or let idle AGVs yield in place instead of parking",
  pair(F.yield_vs_park("park"), "Park: a long trip to a spot", F.yield_vs_park("yield"), "Yield: step aside only when needed")
  + tight([("The idea", "Idle AGVs stay put; the planner moves them only when they block someone.", "MAPF with unassigned agents"),
           ("Result", "3-robot lab test: 40.8% less travel and 14.7% faster batches than parking.", "Jin et al. 2026"),
           ("The catch", "Needs a planner that can move idle AGVs; plain reservation cannot.")]),
  """
## The idea in plain words
Parking spots cost floor space and driving. A newer research line asks: why not leave idle AGVs where they are and only nudge them when someone needs to pass?
## The picture
Left: the red idle AGV drives the long way round to a park spot on the left side. Right: it stays at the junction; when the blue AGV comes along the top aisle, the red AGV steps one cell down into the cross aisle, then can return.
## Keywords
- **MAPF with unassigned agents (MAPF-UA)**: some agents have goals, others (idle ones) may end anywhere; all must avoid collisions (Jin et al. 2026, arXiv preprint).
- **Yielding**: moving out of another agent's way on demand.
## Result and limits
In a three-robot lab test, yielding cut fleet travel by 40.8% and mean batch completion time by 14.7% against a parking baseline. It is new work, tested at small scale, and it needs a planner that plans idle AGVs too. A simple reservation executor cannot do it alone.
""", "Jin et al. (2026), arXiv 2611.24108")

# 20 recipe
rec = [("Mark spots", "Only in side pockets or spurs, so the map stays well-formed."),
       ("Count", "At least one rest spot per AGV, chargers included, plus spares."),
       ("Place", "p-median on station demand for forward spots; the rest is overflow."),
       ("Decide", "Charge if low, stay if legal, else best free spot; reserve it at once."),
       ("Interrupt", "Let a new order claim an AGV on its way to park."),
       ("Execute", "Keep parked AGVs in reservations; push them when a planned route needs their node."),
       ("Measure", "Compare policies at low, medium and high load: response time, throughput, energy.")]
body = '<div class="rows" style="margin-top:48px">' + "".join(
    f'<div class="row" style="grid-template-columns:300px 1fr;font-size:28px;padding:16px 0"><span class="k" style="font-family:\'Inter Tight\',Arial,sans-serif;font-weight:600;font-size:28px">{i}  {k}</span><span class="v">{v}</span></div>'
    for i, (k, v) in enumerate(rec, 1)) + "</div>"
S("recipe", "11 Summary", "A starting recipe to test in simulation", body, """
## The idea in plain words
A reasonable first design for a centrally controlled fleet on a grid or roadmap, built only from the sources in this deck. Every step is something to test, not a fixed truth.
## Open questions worth testing
- When is dynamic re-positioning worth its extra empty travel?
- Should idle AGVs yield in place instead of parking?
- How should parking and charging be scheduled together? The Le-Anh and De Koster review notes charging was rarely built into scheduling models.
""", "AGV Parking Locations: A Reference")

# 21 sources
src = [("Le-Anh & De Koster 2004", "Review of design and control of AGV systems"), ("Le-Anh 2005", "PhD thesis, vehicle-based internal transport"),
       ("Van der Meer 2000", "PhD thesis, operational control of internal transport"), ("Egbelu 1993", "Positioning AGVs in a loop layout, EJOR"),
       ("Hu & Egbelu 2000", "Idle vehicle home locations, IJPR"), ("Gademann & van de Velde 2000", "Positioning AGVs in a loop layout, EJOR"),
       ("Bruno, Ghiani & Improta 2000", "Dynamic positioning of idle AGVs, JIM"), ("Lee & Ventura 2001", "Optimal dwell points, mean response time, IJPR"),
       ("Ventura & Rieksts 2009", "Dwell points with availability limits, EJOR"), ("Ventura, Pazhani & Mendoza 2015", "Dwell points in general layouts, IJPE"),
       ("Lee, Park & Jang 2024", "Idle vehicle allocation, WSC 2024"), ("Ma et al. 2017", "Lifelong MAPF for pickup and delivery, AAMAS"),
       ("Čáp, Vokřínek & Kleiner 2015", "Well-formed infrastructures, ICAPS"), ("Okumura et al. 2019", "PIBT, IJCAI"),
       ("Jin et al. 2026", "MAPF with unassigned agents, arXiv"), ("Merschformann et al. 2017", "RAWSim-O, arXiv"),
       ("Open-RMF", "Task types, #515, ResponsiveWait, reservation node"), ("OTTO Motors", "Fleet software and floor space"),
       ("MiR", "Fleet Enterprise commissioning guide"), ("Yokogawa 2025", "Robot staging area management, US patent"),
       ("Luna & Bekris 2011", "Push and Swap, IJCAI"), ("de Wilde, ter Mors & Witteveen 2014", "Push and Rotate, JAIR"),
       ("Hirayama et al. 2026", "Fixed-haven reservation, arXiv"), ("Kiva / D'Andrea et al. 2011", "Coordinating mobile drive units, US patent")]
body = '<div class="src">' + "".join(f'<p><b>{a}</b> · {b}</p>' for a, b in src) + "</div>"
S("sources", "Sources", "Where the ideas come from", body, """
## Full references
Every source with its link is in the doc "AGV Parking Locations: A Reference", section Sources. Papers cited only through the review (Chang & Egbelu 1996, Kim 1995, McHaney 1995, Ebben 2001) were not opened directly.
""", "AGV Parking Locations: A Reference")

RS.add_sources(S)

for sid, html in slides:
    open(f"{D}/slides/{sid}.html", "w").write(html)
meta = json.load(open(f"{SRC}/traffic/deck.json"))
meta.update(title="AGV Parking Locations", cover="cover", order=[s[0] for s in slides], sections={})
json.dump(meta, open(f"{D}/deck.json", "w"))
print(len(slides), "slides; demand spots", best)
