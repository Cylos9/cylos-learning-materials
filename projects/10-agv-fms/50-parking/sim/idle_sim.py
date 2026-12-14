#!/usr/bin/env python3
"""Idle-AGV distribution test: 50 AGVs, 20 pick stations, 50 park spots, about 40 % busy.

Policies
  P0  nearest free spot (baseline)
  A1  k-means on station demand, re-solved at every change, all idle AGVs re-matched
  A2  same k-means targets, only the newly idle AGV moves
  A3  k-means spread evenly over the floor, re-solved at every change, all re-matched
  B1  zone targets from burst chances, only the newly idle AGV moves
  B2  B1 + slow rebalancing with hysteresis
  BC  coverage scoring per spot (dynamic MEXCLP style), only the newly idle AGV moves
Travel is 2 s per cell (2 m cells, 1 m/s) plus 3 s per trip; no traffic delays are modelled.
"""
import heapq, math, random, sys, json
from collections import deque
import numpy as np
from scipy.optimize import linear_sum_assignment

# ---------------- layout ----------------
W, H = 48, 25
AISLE_COLS = [1, 6, 11, 16, 21, 26, 31, 36, 41, 46]
TOP, MID, BOT = 1, 12, 23
ST_COLS = [4, 8, 13, 17, 22, 26, 31, 35, 40, 44]
BAY_COLS = [6, 11, 15, 20, 24, 29, 33, 38, 42]
SIDE_ROWS = [3, 5, 7, 9, 15, 17, 19, 21]
X11 = [3, 8, 13, 18, 23, 28, 33, 38]
X13 = [8, 13, 18, 23, 28, 33, 38, 43]
OV = 3.0          # start/stop overhead per trip (s)
SPC = 2.0         # seconds per cell (2 m cells at 1 m/s: floor about 96 m x 50 m)
PICK, DROP = 15.0, 15.0
BURST_WIN = 30.0  # an order is a 'burst' order if the same station had an order in the last 30 s

aisle = set()
for c in range(1, 47):
    aisle.update({(TOP, c), (MID, c), (BOT, c)})
for c in AISLE_COLS:
    for r in range(1, 24):
        aisle.add((r, c))
STATIONS = [(0, c) for c in ST_COLS] + [(24, c) for c in ST_COLS]
SPOTS = ([(0, c) for c in BAY_COLS] + [(24, c) for c in BAY_COLS]
         + [(r, 0) for r in SIDE_ROWS] + [(r, 47) for r in SIDE_ROWS]
         + [(11, c) for c in X11] + [(13, c) for c in X13])
assert len(SPOTS) == 50 and len(STATIONS) == 20
DROPS = [(r, c) for c in AISLE_COLS for r in range(2, 23) if r != MID]

nodes = sorted(aisle) + STATIONS + SPOTS
idx = {n: i for i, n in enumerate(nodes)}
N = len(nodes)
leaf = set(STATIONS) | set(SPOTS)
adj = [[] for _ in range(N)]
for n in nodes:
    r, c = n
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        m = (r + d[0], c + d[1])
        if m in idx and not (n in leaf and m in leaf):
            if n in leaf and m not in aisle:
                continue
            if m in leaf and n not in aisle:
                continue
            adj[idx[n]].append(idx[m])
D = np.full((N, N), 10 ** 6, dtype=np.int32)
for s in range(N):
    D[s, s] = 0
    q = deque([s])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if D[s, v] > D[s, u] + 1:
                D[s, v] = D[s, u] + 1
                q.append(v)
assert D.max() < 10 ** 6, "graph not connected"
ST = np.array([idx[s] for s in STATIONS])
SP = np.array([idx[p] for p in SPOTS])
DR = np.array([idx[d] for d in DROPS])
SPXY = np.array(SPOTS, dtype=float)
STXY = np.array(STATIONS, dtype=float)
AISLE_XY = np.array(sorted(aisle), dtype=float)

# next hop toward each spot (for positions of AGVs driving to a spot)
NXT = {}
for p in SP:
    nx = np.full(N, -1, dtype=np.int32)
    for u in range(N):
        if u == p:
            continue
        for v in adj[u]:
            if D[v, p] == D[u, p] - 1:
                nx[u] = v
                break
    NXT[int(p)] = nx

def tt(a, b):
    return 0.0 if a == b else OV + SPC * float(D[a, b])

# ---------------- demand ----------------
W_ST = np.array([0.6, 1.5, 0.6, 1.5, 3.0, 3.0, 0.6, 1.5, 0.6, 0.6,
                 0.6, 3.0, 1.5, 0.6, 0.6, 1.5, 0.6, 0.6, 3.0, 1.5])
HOT = [4, 5, 11, 18]
ZONES = [[0, 1, 2], [3, 4, 5, 6], [7, 8, 9], [10, 11, 12], [13, 14, 15, 16], [17, 18, 19]]
ZONE_NAMES = ["top-left", "top-middle", "top-right", "bottom-left", "bottom-middle", "bottom-right"]
ST_ZONE = np.zeros(20, dtype=int)
for z, ss in enumerate(ZONES):
    for s in ss:
        ST_ZONE[s] = z
# spot -> zone by floor area: top/bottom half, left (col < 15) / middle / right (col > 32)
def area(r, c):
    return (0 if r < MID else 3) + (0 if c < 15 else (2 if c > 32 else 1))
SPOT_ZONE = np.array([area(r, c) for (r, c) in SPOTS])
assert all(area(r, c) == ST_ZONE[k] for k, (r, c) in enumerate(STATIONS))

def pois_tail(mu, k):
    """P(Poisson(mu) >= k)"""
    if k <= 0:
        return 1.0
    s, term = 0.0, math.exp(-mu)
    for i in range(k):
        s += term
        term *= mu / (i + 1)
    return max(0.0, 1.0 - s)

# ---------------- k-means helpers ----------------
def kmeans(X, w, k, seed=0, iters=50):
    rng = np.random.default_rng(seed)
    n = len(X)
    # weighted k-means++ seeding
    c = [X[rng.choice(n, p=w / w.sum())]]
    for _ in range(1, k):
        d2 = np.min(((X[:, None, :] - np.array(c)[None]) ** 2).sum(-1), axis=1) * w
        if d2.sum() <= 0:
            c.append(X[rng.choice(n, p=w / w.sum())])
        else:
            c.append(X[rng.choice(n, p=d2 / d2.sum())])
    C = np.array(c, dtype=float)
    for _ in range(iters):
        lab = np.argmin(((X[:, None, :] - C[None]) ** 2).sum(-1), axis=1)
        newC = C.copy()
        for j in range(k):
            m = lab == j
            if m.any():
                newC[j] = (X[m] * w[m, None]).sum(0) / w[m].sum()
        if np.allclose(newC, C):
            break
        C = newC
    lab = np.argmin(((X[:, None, :] - C[None]) ** 2).sum(-1), axis=1)
    mass = np.array([w[lab == j].sum() for j in range(k)])
    return C, mass

def snap(C, mass):
    """centroids -> distinct spots (heaviest cluster first, Euclidean nearest free spot)"""
    taken, out = set(), []
    for j in np.argsort(-mass):
        d = ((SPXY - C[j]) ** 2).sum(1)
        for s in np.argsort(d):
            if int(s) not in taken:
                taken.add(int(s))
                out.append(int(s))
                break
    return out

_cacheA, _cacheL = {}, {}
def targets_demand(k):
    """k-means over the 20 stations weighted by order rate; at most 20 clusters"""
    kc = min(k, 20)
    if kc <= 0:
        return []
    if kc not in _cacheA:
        if kc == 20:
            C, mass = STXY.copy(), W_ST.copy()
        else:
            C, mass = kmeans(STXY, W_ST, kc, seed=kc)
        _cacheA[kc] = snap(C, mass)
    return _cacheA[kc]

def targets_layout(k):
    """k-means spread evenly over all aisle cells; k clusters"""
    if k <= 0:
        return []
    if k not in _cacheL:
        C, mass = kmeans(AISLE_XY, np.ones(len(AISLE_XY)), k, seed=k)
        _cacheL[k] = snap(C, mass)
    return _cacheL[k]

# ---------------- simulation ----------------
class Sim:
    def __init__(self, policy, lam, seed, t_end=1800 + 4 * 3600, warm=1800, n_agv=50):
        self.pol, self.lam, self.t_end, self.warm = policy, lam, t_end, warm
        rng = random.Random(seed)
        # common order stream for all policies with the same seed
        self.orders = []
        t = 0.0
        cw = np.cumsum(W_ST) / W_ST.sum()
        while True:
            t += rng.expovariate(lam)
            if t > t_end:
                break
            s = int(np.searchsorted(cw, rng.random()))
            d = int(DR[rng.randrange(len(DR))])
            self.orders.append((t, s, d))
        self.n = n_agv
        self.mode = ['idle'] * n_agv
        self.a = [int(SP[i % 50]) for i in range(n_agv)]
        self.p = [i % 50 if i < 50 else -1 for i in range(n_agv)]   # spot index or -1
        self.t0 = [-1e9] * n_agv
        self.L = [0] * n_agv
        self.last_move = [-1e9] * n_agv
        self.holder = [-1] * 50
        for i in range(min(n_agv, 50)):
            self.holder[i] = i
        self.queue = deque()
        self.ev = []
        self.seq = 0
        self.resp = []          # (t_order, station, response, burst)
        self.last_at = [-1e9] * 20
        self.reloc = 0          # moves of AGVs that were already idle
        self.parktrips = 0      # first trips from the drop point
        self.idle_cells = 0.0   # cells driven while idle (measured after warm-up)
        self.busy_time = 0.0
        self.min_idle = n_agv
        self.idle_samples = []

    def push(self, t, kind, data):
        self.seq += 1
        heapq.heappush(self.ev, (t, self.seq, kind, data))

    def pos(self, i, t):
        """current node of an idle AGV"""
        p = self.p[i]
        if p < 0:
            return self.a[i]
        target = int(SP[p])
        if self.a[i] == target:
            return target
        steps = int((t - self.t0[i] - OV / 2) / SPC)
        if steps <= 0:
            return self.a[i]
        if steps >= self.L[i]:
            return target
        u, nx = self.a[i], NXT[target]
        for _ in range(steps):
            u = int(nx[u])
        return u

    def arrived(self, i, t):
        p = self.p[i]
        return p >= 0 and (self.a[i] == int(SP[p]) or t >= self.t0[i] + OV + SPC * self.L[i])

    def _close_trip(self, i, t):
        """count cells already driven on the current park trip"""
        if self.p[i] >= 0 and self.a[i] != int(SP[self.p[i]]):
            steps = min(self.L[i], max(0, int((t - self.t0[i] - OV / 2) / SPC)))
            if t > self.warm:
                self.idle_cells += steps

    def move(self, moves, t, new=None):
        """re-target idle AGVs: moves = [(agv, spot)]; new = the AGV that just became idle"""
        cur = {i: self.pos(i, t) for i, _ in moves}
        for i, _ in moves:
            self._close_trip(i, t)
            if self.p[i] >= 0 and self.holder[self.p[i]] == i:
                self.holder[self.p[i]] = -1
        for i, spot in moves:
            assert self.holder[spot] == -1, "spot taken"
            self.holder[spot] = i
            c = cur[i]
            self.p[i], self.a[i], self.t0[i] = spot, c, t
            self.L[i] = int(D[c, SP[spot]])
            if i == new:
                if t > self.warm:
                    self.parktrips += 1
            elif c != int(SP[spot]):
                self.last_move[i] = t
                if t > self.warm:
                    self.reloc += 1

    def send(self, i, spot, t, reloc):
        self.move([(i, spot)], t, new=None if reloc else i)

    def free_spots(self):
        return [j for j in range(50) if self.holder[j] == -1]

    def idle_ids(self):
        return [i for i in range(self.n) if self.mode[i] == 'idle']

    def dispatch(self, i, s, t_order, t):
        cur = self.pos(i, t)
        self._close_trip(i, t)
        if self.p[i] >= 0 and self.holder[self.p[i]] == i:
            self.holder[self.p[i]] = -1
        self.p[i] = -1
        self.mode[i] = 'busy'
        travel = tt(cur, int(ST[s]))
        self.push(t + travel, 'at', (i, s, t_order, t))

    def run(self):
        for (t, s, d) in self.orders:
            self.push(t, 'order', (s, d))
        if getattr(self.pol, 'tick', None):
            tk = 0.0
            while tk < self.t_end:
                self.push(tk, 'tick', None)
                tk += self.pol.tick_dt
        self.drop_of = {}
        while self.ev:
            t, _, kind, data = heapq.heappop(self.ev)
            if t > self.t_end:
                break
            if kind == 'order':
                s, d = data
                burst = (t - self.last_at[s]) <= BURST_WIN
                self.last_at[s] = t
                self.pending_meta = burst
                idle = self.idle_ids()
                if not idle:
                    self.queue.append((t, s, d, burst))
                    continue
                best, bt = None, 1e18
                for i in idle:
                    x = tt(self.pos(i, t), int(ST[s]))
                    if x < bt:
                        best, bt = i, x
                self.drop_of[(best, t)] = (d, burst)
                self.dispatch(best, s, t, t)
                if len(idle) - 1 < self.min_idle and t > self.warm:
                    self.min_idle = len(idle) - 1
                self.pol.on_dispatch(self, t)
            elif kind == 'at':
                i, s, t_order, t_start = data
                d, burst = self.drop_of.pop((i, t_order))
                if t_order > self.warm:
                    self.resp.append((t_order, s, t - t_order, burst))
                t_done = t + PICK + tt(int(ST[s]), d) + DROP
                if t_done > self.warm:
                    self.busy_time += t_done - max(t_start, self.warm)
                self.push(t_done, 'done', (i, d))
            elif kind == 'done':
                i, d = data
                if self.queue:
                    t_order, s, d2, burst = self.queue.popleft()
                    self.drop_of[(i, t_order)] = (d2, burst)
                    self.a[i] = d
                    self.p[i] = -1
                    self.push(t + tt(d, int(ST[s])), 'at', (i, s, t_order, t))
                    continue
                self.mode[i] = 'idle'
                self.a[i] = d
                self.p[i] = -1
                self.t0[i] = t
                self.pol.on_idle(self, i, t)
                assert self.p[i] >= 0
            elif kind == 'tick':
                self.pol.on_tick(self, t)
                if t > self.warm:
                    self.idle_samples.append(len(self.idle_ids()))
        for i in self.idle_ids():
            if self.p[i] >= 0:
                self._close_trip(i, self.t_end)
        return self.stats()

    def stats(self):
        r = np.array([x[2] for x in self.resp])
        hot = np.array([x[2] for x in self.resp if x[1] in HOT])
        bur = np.array([x[2] for x in self.resp if x[3]])
        hours = (self.t_end - self.warm) / 3600.0
        return dict(n=len(r), mean=float(r.mean()), p95=float(np.percentile(r, 95)),
                    hot_mean=float(hot.mean()), hot_p95=float(np.percentile(hot, 95)),
                    burst_mean=float(bur.mean()), burst_p95=float(np.percentile(bur, 95)),
                    burst_share=float(len(bur) / len(r)),
                    reloc_h=self.reloc / hours, park_h=self.parktrips / hours,
                    idle_km_h=self.idle_cells * 2.0 / hours / 1000.0,
                    util=self.busy_time / (self.n * (self.t_end - self.warm)),
                    min_idle=self.min_idle,
                    idle_avg=float(np.mean(self.idle_samples)) if self.idle_samples else None)

# ---------------- policies ----------------
class Base:
    tick = False
    tick_dt = 5.0
    def on_dispatch(self, sim, t): pass
    def on_tick(self, sim, t): pass
    def nearest_free(self, sim, i, t, exclude=()):
        a = sim.pos(i, t)
        free = [j for j in sim.free_spots() if j not in exclude]
        return min(free, key=lambda j: (D[a, SP[j]], j))

class Nearest(Base):
    name = 'P0'
    def on_idle(self, sim, i, t):
        sim.send(i, self.nearest_free(sim, i, t), t, reloc=False)

class KMeansFull(Base):
    """re-solve k-means at every change and re-match all idle AGVs (Hungarian)"""
    def __init__(self, targets_fn, name):
        self.targets_fn, self.name = targets_fn, name
    def resolve(self, sim, t, new=None):
        idle = sim.idle_ids()
        targets = self.targets_fn(len(idle))
        tset = set(targets)
        pos = {i: sim.pos(i, t) for i in idle}
        plan = {}
        if targets:
            cost = np.array([[tt(pos[i], int(SP[j])) for j in targets] for i in idle])
            rows, cols = linear_sum_assignment(cost)
            plan = {idle[r]: targets[c] for r, c in zip(rows, cols)}
        claimed = set(plan.values())
        # AGVs without a target keep their spot when it is not a target ...
        for i in idle:
            if i not in plan and i != new and sim.p[i] >= 0 and sim.p[i] not in tset and sim.p[i] not in claimed:
                plan[i] = sim.p[i]
                claimed.add(sim.p[i])
        # ... otherwise they take the nearest spot that nobody else keeps or targets
        for i in idle:
            if i not in plan:
                cand = [j for j in range(50) if j not in claimed]
                j = min(cand, key=lambda j: (D[pos[i], SP[j]], j))
                plan[i] = j
                claimed.add(j)
        moves = [(i, plan[i]) for i in idle if plan[i] != sim.p[i] or i == new]
        sim.move(moves, t, new=new)
    def on_idle(self, sim, i, t):
        self.resolve(sim, t, new=i)
    def on_dispatch(self, sim, t):
        self.resolve(sim, t)

class KMeansNewOnly(Base):
    name = 'A2'
    def on_idle(self, sim, i, t):
        k = len(sim.idle_ids())
        targets = targets_demand(k)
        free_t = [j for j in targets if sim.holder[j] == -1]
        if free_t:
            a = sim.pos(i, t)
            j = min(free_t, key=lambda j: (D[a, SP[j]], j))
        else:
            j = self.nearest_free(sim, i, t)
        sim.send(i, j, t, reloc=False)

class ZoneTargets(Base):
    """B1 / B2: zone targets from burst chances"""
    def __init__(self, lam, T=30.0, rebalance=False, name='B1', H=20.0, cooldown=120.0, max_move=60.0,
                 worth='burst', q=0.4):
        self.name, self.T, self.rebalance = name, T, rebalance
        self.tick = rebalance
        self.H, self.cool, self.max_move = H, cooldown, max_move
        lam_s = lam * W_ST / W_ST.sum()
        self.lam_z = np.array([lam_s[ss].sum() for ss in ZONES])
        self.cap = np.array([(SPOT_ZONE == z).sum() for z in range(len(ZONES))])
        self.worth_kind, self.q = worth, q
        # spot ranking inside each zone: demand-weighted travel to the zone's stations
        self.rank = {}
        for z, ss in enumerate(ZONES):
            js = [j for j in range(50) if SPOT_ZONE[j] == z]
            sc = {j: sum(W_ST[s] * tt(int(SP[j]), int(ST[s])) for s in ss) / sum(W_ST[s] for s in ss) for j in js}
            self.rank[z] = sorted(js, key=lambda j: (sc[j], j))
        # nested target table: table[n][z]
        self.table = [np.zeros(len(ZONES), dtype=int)]
        c = np.zeros(len(ZONES), dtype=int)
        for n in range(1, 51):
            g = [self.worth(z, c[z] + 1) if c[z] < self.cap[z] else -1 for z in range(len(ZONES))]
            z = int(np.argmax(g))
            c[z] += 1
            self.table.append(c.copy())
        self.def_since = [None] * len(ZONES)
        self.inflight = None
    def worth(self, z, k):
        lz = self.lam_z[z]
        if self.worth_kind == 'mexclp':
            return lz * (1 - self.q) * self.q ** (k - 1)
        return lz * pois_tail(lz * self.T, k)
    def counts(self, sim, exclude=None):
        c = np.zeros(len(ZONES), dtype=int)
        for k in sim.idle_ids():
            if k != exclude and sim.p[k] >= 0:
                c[SPOT_ZONE[sim.p[k]]] += 1
        return c
    def best_free(self, sim, z):
        for j in self.rank[z]:
            if sim.holder[j] == -1:
                return j
        return None
    def on_idle(self, sim, i, t):
        c = self.counts(sim, exclude=i)
        order = sorted(range(len(ZONES)), key=lambda z: -self.worth(z, c[z] + 1))
        for z in order:
            j = self.best_free(sim, z)
            if j is not None:
                sim.send(i, j, t, reloc=False)
                return
        sim.send(i, self.nearest_free(sim, i, t), t, reloc=False)
    def on_tick(self, sim, t):
        if not self.rebalance:
            return
        if self.inflight is not None:
            i, t_arr = self.inflight
            if sim.mode[i] != 'idle' or t >= t_arr:
                self.inflight = None
            else:
                return
        idle = sim.idle_ids()
        n = len(idle)
        tgt = self.table[min(n, 50)]
        c = self.counts(sim)
        deficit = tgt - c
        for z in range(len(ZONES)):
            if deficit[z] >= 1:
                if self.def_since[z] is None:
                    self.def_since[z] = t
            else:
                self.def_since[z] = None
        need = [z for z in range(len(ZONES)) if self.def_since[z] is not None and t - self.def_since[z] >= self.H]
        if not need:
            return
        zplus = max(need, key=lambda z: self.worth(z, c[z] + 1))
        jt = self.best_free(sim, zplus)
        if jt is None:
            return
        donors = [z for z in range(len(ZONES)) if c[z] - tgt[z] >= 1]
        best, bt = None, 1e18
        for k in idle:
            if sim.p[k] < 0 or SPOT_ZONE[sim.p[k]] not in donors:
                continue
            if not sim.arrived(k, t) or t - sim.last_move[k] < self.cool:
                continue
            zminus = SPOT_ZONE[sim.p[k]]
            if self.worth(zplus, c[zplus] + 1) <= self.worth(zminus, c[zminus]):
                continue
            x = tt(int(SP[sim.p[k]]), int(SP[jt]))
            if x < bt:
                best, bt = k, x
        if best is None or bt > self.max_move:
            return
        sim.send(best, jt, t, reloc=True)
        self.inflight = (best, t + bt)
        self.def_since[zplus] = None

class Coverage(Base):
    """BC: score each free spot by the burst-worth of the stations it covers (dynamic MEXCLP style)"""
    def __init__(self, lam, T=30.0, R=15.0, name='BC'):
        self.name, self.T, self.R = name, T, R
        self.lam_s = lam * W_ST / W_ST.sum()
        self.cov = np.array([[tt(int(SP[j]), int(ST[s])) <= R for s in range(20)] for j in range(50)])
    def worth(self, s, k):
        return self.lam_s[s] * pois_tail(self.lam_s[s] * self.T, k)
    def on_idle(self, sim, i, t):
        cnt = np.zeros(20, dtype=int)
        for k in sim.idle_ids():
            if k != i and sim.p[k] >= 0:
                cnt += self.cov[sim.p[k]]
        a = sim.pos(i, t)
        best, bs = None, None
        for j in sim.free_spots():
            sc = sum(self.worth(s, cnt[s] + 1) for s in np.nonzero(self.cov[j])[0])
            key = (round(sc, 12), -D[a, SP[j]])
            if bs is None or key > bs:
                best, bs = j, key
        sim.send(i, best, t, reloc=False)

def make(name, lam, **kw):
    if name == 'P0':
        return Nearest()
    if name == 'A1':
        return KMeansFull(targets_demand, 'A1')
    if name == 'A2':
        return KMeansNewOnly()
    if name == 'A3':
        return KMeansFull(targets_layout, 'A3')
    if name == 'B1':
        return ZoneTargets(lam, name='B1', **kw)
    if name == 'B2':
        return ZoneTargets(lam, rebalance=True, name='B2', **kw)
    if name == 'BM':
        return ZoneTargets(lam, name='BM', worth='mexclp', **kw)
    if name == 'BC':
        return Coverage(lam, name='BC', **kw)
    raise ValueError(name)

def run_one(args):
    name, lam, seed, kw = args
    pol = make(name, lam, **kw)
    return name, seed, kw, Sim(pol, lam, seed).run()

if __name__ == '__main__':
    print('nodes', N, 'max dist', int(D.max()))
    print('spots per zone', [(ZONE_NAMES[z], int((SPOT_ZONE == z).sum())) for z in range(6)])

# ---------------- targets x move rules ----------------
def erlang_b(c, a):
    b = 1.0
    for i in range(1, c + 1):
        b = a * b / (i + a * b)
    return b

def burst_list(lam, T, worth_kind='tail'):
    """nested target spots for approach B at station level: the n-th idle AGV goes to the station where
    one more AGV is worth most (default 'tail': chance that k or more orders arrive within T), and takes that
    station's nearest unclaimed spot. Returns (list of spot indices in priority order, station of each)."""
    lam_s = lam * W_ST / W_ST.sum()
    def worth(s, k):
        a = lam_s[s] * T
        if worth_kind == 'tail':        # chance that k or more orders arrive within T
            return pois_tail(a, k)
        if worth_kind == 'erlang':      # extra orders served per second by the k-th AGV (loss model)
            return lam_s[s] * (erlang_b(k - 1, a) - erlang_b(k, a))
        if worth_kind == 'mexclp':      # Daskin: demand x (1-q) q^(k-1), q = busy share
            return lam_s[s] * 0.6 * 0.4 ** (k - 1)
        return lam_s[s] * pois_tail(a, k)   # 'lamtail' (first try: counts demand twice)
    c = np.zeros(20, dtype=int)
    claimed, order, owner = set(), [], []
    near = {s: sorted(range(50), key=lambda j: (tt(int(SP[j]), int(ST[s])), j)) for s in range(20)}
    for n in range(50):
        cand = [(worth(s, c[s] + 1), -s) for s in range(20)]
        s = -max(cand)[1]
        j = next(j for j in near[s] if j not in claimed)
        claimed.add(j)
        order.append(j)
        owner.append(s)
        c[s] += 1
    return order, owner

_cacheB = {}
WORTH = 'tail'
def targets_burst_fn(lam, T, kind=None):
    kind = kind or WORTH
    key = (lam, T, kind)
    if key not in _cacheB:
        _cacheB[key] = burst_list(lam, T, kind)[0]
    lst = _cacheB[key]
    return lambda k: lst[:max(0, min(k, 50))]

class TargetRule(Base):
    """targets_fn(k) -> ordered target spots for k idle AGVs (most valuable first)
    rule: 'new'    only the newly idle AGV moves (to the most valuable unfilled target)
          'refill' 'new' + after each dispatch at most one short move of a spare AGV into the gap
          'full'   re-solve and re-match all idle AGVs (Hungarian) at every change"""
    def __init__(self, targets_fn, rule, name, max_move=40.0, cooldown=60.0, pick='value', rank_gap=None):
        self.targets_fn, self.rule, self.name = targets_fn, rule, name
        self.max_move, self.cool, self.pick = max_move, cooldown, pick
        self.rank_gap = rank_gap   # None: donors are spare AGVs only; h: also AGVs on targets ranked >= h below the gap
        self.full = KMeansFull(targets_fn, name)
    def on_idle(self, sim, i, t):
        if self.rule == 'full':
            return self.full.resolve(sim, t, new=i)
        k = len(sim.idle_ids())
        targets = self.targets_fn(k)
        a = sim.pos(i, t)
        free_t = [j for j in targets if sim.holder[j] == -1]
        if free_t:
            if self.pick == 'value':
                j = free_t[0]
            elif self.pick == 'top3':
                j = min(free_t[:3], key=lambda j: (D[a, SP[j]], j))
            else:
                j = min(free_t, key=lambda j: (D[a, SP[j]], j))
        else:
            j = self.nearest_free(sim, i, t)
        sim.send(i, j, t, reloc=False)
    def on_dispatch(self, sim, t):
        if self.rule == 'full':
            return self.full.resolve(sim, t)
        if self.rule != 'refill':
            return
        idle = sim.idle_ids()
        targets = self.targets_fn(len(idle))
        tset = set(targets)
        gaps = [j for j in targets if sim.holder[j] == -1]
        if not gaps:
            return
        gap = gaps[0]                      # most valuable unfilled target
        rank = {j: r for r, j in enumerate(targets)}
        best, bt = None, 1e18
        for k in idle:
            pk = sim.p[k]
            if pk < 0 or not sim.arrived(k, t) or t - sim.last_move[k] < self.cool:
                continue                   # only AGVs that are parked and have rested
            if pk in tset and (self.rank_gap is None or rank[pk] - rank[gap] < self.rank_gap):
                continue                   # keep AGVs that hold a target about as useful as the gap
            x = tt(int(SP[pk]), int(SP[gap]))
            if x < bt:
                best, bt = k, x
        if best is not None and bt <= self.max_move:
            sim.send(best, gap, t, reloc=True)

def make2(name, lam, T=60.0, **kw):
    if name == 'A-new':
        return TargetRule(targets_demand, 'new', name, pick='closest', **kw)
    if name == 'A-refill':
        return TargetRule(targets_demand, 'refill', name, pick='closest', **kw)
    if name == 'A-full':
        return TargetRule(targets_demand, 'full', name, **kw)
    if name == 'B-new':
        return TargetRule(targets_burst_fn(lam, T), 'new', name, **kw)
    if name == 'B-refill':
        return TargetRule(targets_burst_fn(lam, T), 'refill', name, **kw)
    if name == 'B-full':
        return TargetRule(targets_burst_fn(lam, T), 'full', name, **kw)
    if name == 'L-full':
        return TargetRule(targets_layout, 'full', name, **kw)
    return make(name, lam)

def run_two(args):
    name, lam, seed, kw = args
    return name, seed, kw, Sim(make2(name, lam, **kw), lam, seed).run()
