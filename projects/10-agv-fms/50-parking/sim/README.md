# Idle AGVs at runtime: simulation

The simulation behind the section "Distributing idle AGVs at runtime" in `../reference.md` (subsection "Test in a simulation of the example") and deck section 06.

The example: 50 AGVs, 20 pick stations on the two long walls, 50 park spots, a 96 m × 50 m floor on a 2 m grid. Orders arrive at random (Poisson). Travel takes 2 s per cell plus 3 s per trip. Traffic delays are not modelled.

## Files

- `idle_sim.py`: the layout, the event-driven simulator (`Sim`) and the parking policies.
- `run_final.py`: the comparison used in the doc and deck: 9 policies, 3 loads (20, 40 and 60% busy), 10 runs of 4 hours each. Writes `final_results.json`.
- `final_results.json`: the results of that run.

## Where each approach is in the code

- Approach A (k-means): `kmeans()` is rate-weighted k-means with k-means++ seeding (Lloyd's loop). `snap()` turns the centres into park spots. `targets_demand(k)` gives the target spots for k idle AGVs.
- Approach B (target table): `pois_tail()` is the worth P(N ≥ k). `burst_list()` builds the nested table, the spots in rank order. `targets_burst_fn()` returns the first n spots for n idle AGVs.
- `TargetRule`: the runtime rules for both approaches. `rule='new'` moves only the AGV that just became idle. `rule='refill'` also allows at most one refill move per order; `rank_gap` is the rank margin. `rule='full'` re-matches all idle AGVs at every change with the Hungarian method (SciPy).
- `Nearest`: the baseline, the nearest free spot.
- `KMeansFull` does the re-matching for `rule='full'`. `KMeansNewOnly`, `ZoneTargets` and `Coverage` are earlier variants; `run_final.py` does not use them.

## Policy names in the results

| Name | Policy in the doc |
| --- | --- |
| P0 | Nearest free spot (no plan) |
| A-full | A: k-means re-solved at every change |
| A-new | A: only the new idle AGV moves |
| A-refill | A + one refill move per order |
| B-new | B: only the new idle AGV moves |
| B-refill | B + one refill, spare AGVs only |
| B-rank8 | B + one refill, rank margin 8 |
| B-full | B: table re-matched at every change |
| L-full | k-means spread evenly over the floor, re-solved |

## Run

Needs Python 3 with NumPy and SciPy.

```
cd sim
python3 run_final.py
```

It runs 270 simulations on 4 processes, so it takes a while. The numbers vary a little with the random seeds.
