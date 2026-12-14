"""Final comparison used in the doc and deck. Writes final_results.json"""
import sys, json, time
sys.path.insert(0, '.')
from multiprocessing import Pool
from idle_sim import *

POLICIES = {
    'P0':       ('Nearest free spot', lambda lam: Nearest()),
    'A-full':   ('A: k-means, re-solve at every change', lambda lam: TargetRule(targets_demand, 'full', 'A-full')),
    'A-new':    ('A: k-means, only the new idle AGV moves', lambda lam: TargetRule(targets_demand, 'new', 'A-new', pick='closest')),
    'A-refill': ('A: k-means + one refill move', lambda lam: TargetRule(targets_demand, 'refill', 'A-refill', pick='closest')),
    'B-new':    ('B: burst table, only the new idle AGV moves', lambda lam: TargetRule(targets_burst_fn(lam, 60.0, 'tail'), 'new', 'B-new', pick='value')),
    'B-refill': ('B: burst table + one refill move', lambda lam: TargetRule(targets_burst_fn(lam, 60.0, 'tail'), 'refill', 'B-refill', pick='top3')),
    'B-rank8':  ('B: burst table + one refill move, rank margin 8', lambda lam: TargetRule(targets_burst_fn(lam, 60.0, 'tail'), 'refill', 'B-rank8', pick='top3', rank_gap=8)),
    'B-full':   ('B: burst table, re-match at every change', lambda lam: TargetRule(targets_burst_fn(lam, 60.0, 'tail'), 'full', 'B-full')),
    'L-full':   ('k-means spread evenly over the floor, re-solve', lambda lam: TargetRule(targets_layout, 'full', 'L-full')),
}
LAMS = {'20%': 0.09, '40%': 0.18, '60%': 0.27}

def job(args):
    key, lam, seed = args
    return key, lam, seed, Sim(POLICIES[key][1](lam), lam, seed).run()

if __name__ == '__main__':
    seeds = range(1, 11)
    jobs = [(k, lam, s) for lam in LAMS.values() for k in POLICIES for s in seeds]
    t = time.time()
    with Pool(4) as p:
        res = p.map(job, jobs)
    out = {}
    for load, lam in LAMS.items():
        out[load] = {}
        for k in POLICIES:
            rows = [r for (kk, la, s, r) in res if kk == k and la == lam]
            agg = {m: float(np.mean([r[m] for r in rows])) for m in rows[0] if rows[0][m] is not None}
            agg['mean_sd'] = float(np.std([r['mean'] for r in rows]))
            agg['moves_per_order'] = agg['reloc_h'] / agg['park_h']
            agg['label'] = POLICIES[k][0]
            out[load][k] = agg
    json.dump(dict(lams=LAMS, seeds=len(seeds), hours_per_seed=4, results=out), open('final_results.json', 'w'), indent=1)
    print('time', round(time.time() - t, 1))
    hdr = ['mean', 'mean_sd', 'p95', 'hot_p95', 'burst_p95', 'reloc_h', 'moves_per_order', 'idle_km_h', 'util', 'n']
    for load in LAMS:
        print(load)
        for k, a in out[load].items():
            print(f'  {k:9}' + ' '.join(f'{a[h]:9.2f}' for h in hdr))
