"""Translation of the physical corner conditions into clauses, independent of cuts.cpp."""

from itertools import combinations

from boards import LEFT, RIGHT, coord, labelrow, old_sites
from frame38 import EARLY, FACES, ROOTS, ROWS, TRUNK, near


class Formula:
    def __init__(self):
        self.n = 0
        self.clauses = []

    def new(self):
        self.n += 1
        return self.n

    def add(self, *lits):
        self.clauses.append(list(lits))

    def at_least(self, variables, threshold):
        """Bound the number of false bits by n - threshold. Only forward implications."""
        if threshold <= 0:
            return
        if threshold > len(variables):
            self.add()
            return
        stop = len(variables) - threshold + 1

        def ranks(chunk):
            if len(chunk) == 1:
                return [-chunk[0]]
            mid = len(chunk) // 2
            left, right = ranks(chunk[:mid]), ranks(chunk[mid:])
            parent = [self.new() for _ in range(min(stop, len(chunk)))]
            for i, p in enumerate(left):
                self.add(-p, parent[i])
            for j, q in enumerate(right):
                self.add(-q, parent[j])
            for i, p in enumerate(left):
                for j, q in enumerate(right):
                    if i + j + 1 >= len(parent):
                        break
                    self.add(-p, -q, parent[i + j + 1])
            return parent

        self.add(-ranks(variables)[-1])


def geometry(r):
    """One side of the seam. Faces next to pre-20 corners cannot be used."""
    sign = 15 - 2 * r
    points = {
        v
        for row in ROWS[1::2]
        for v in row
        if v[1] * sign > 0 and v not in TRUNK and (v[0] > 2 or v[1] > 2)
    }
    faces = {
        f: sorted(near(f) & points)
        for f in sorted(FACES)
        if f[1] * sign > 1 and near(f).isdisjoint(TRUNK)
    }
    # Allow every corner which can be reached from any possible L20
    # through the remaining faces, including detours across the seam.
    all_sites = {
        v
        for row in ROWS[1::2]
        for v in row
        if v not in TRUNK and (v[0] > 2 or v[1] > 2)
    } - {(16, 0)}
    links = [near(f) & all_sites for f in sorted(FACES) if near(f).isdisjoint(TRUNK)]
    gates = {f for v in TRUNK - EARLY for f in near(v) if near(f).isdisjoint(EARLY)}
    origins = set.union(*(near(f) for f in gates)) & all_sites
    reachable = {9: origins}
    for k in range(8, 0, -1):
        reachable[k] = set.union(*(a for a in links if a & reachable[k + 1]))
    domains = {
        v: {0} | {k for k in reachable if v in reachable[k]} for v in sorted(points)
    }
    for v in ROOTS & points:
        domains[v] = {9}
    pairs = [(coord(r, r + d, 2), coord(r, r + d, 3)) for d in (-1, 1)]
    assert set.union(*(set(q) for q in pairs)) == (origins - ROOTS) & points
    return domains, faces, pairs


def excluded(key, known):
    """An unsatisfiability certificate covers all listed masks and their safe variants."""
    r, seam, flags, m, o = key
    cnf = Formula()
    domains, adj, pairs = geometry(r)
    fixed = labelrow(r, seam)
    missing = {}
    for x, h in enumerate(flags, r + 1):
        v = coord(r, x, 1)
        assert fixed.get(v, 0) in domains[v]
        domains[v] = {fixed.get(v, 0)}
        missing[v] = int(h)
    if r == RIGHT:
        # (16,2) is late. The path into (14,4) uses (13,1) then (13,3).
        assert fixed[16, 2] > 0
        for v in [(12, 2), (12, 4)]:
            domains[v] = {0}
    else:
        for v in [(10, -2), (10, -4), (12, -2), (12, -4), (14, -2)]:
            domains[v] = {0}

    Z = {}
    for v, dom in domains.items():
        a = Z[v] = {t: cnf.new() for t in sorted(dom)}
        cnf.add(*a.values())
        for p, q in combinations(a.values(), 2):
            cnf.add(-p, -q)

    # The two possible L17 faces and two possible L19 faces.
    pre = []
    gates = []
    for d, pair in zip((-1, 1), pairs):
        p = cnf.new()
        pre.append(p)
        for y in (1, 2):
            val = Z[coord(r, r + d, y)]
            cnf.add(-p, *([val[0]] if 0 in val else []))
        q = cnf.new()
        gates.append(q)
        for v in pair:
            a = Z[v]
            cnf.add(-q, *[a[t] for t in (0, 9) if t in a])
            if 9 in a:
                cnf.add(-a[9], q)
    cnf.add(*pre)
    cnf.add(*gates)

    forbidden = {}
    if r == LEFT:
        # The two suffix classes from mist. True selects B.
        mode = cnf.new()
        for v in [(10, -6), (14, -4)]:
            cnf.add(-mode, Z[v][0])
        forbidden[9, -3] = mode
        for i in (9, 11, 13):
            forbidden[i, -5] = -mode
        for i in (11, 13):
            del adj[i, -3]

    offers = {}
    score = {}
    for f, vertices in adj.items():
        for k in range(1, 10):
            upper = [v for v in vertices if k in Z[v]]
            lower = [v for v in vertices if k - 1 in Z[v]]
            if not upper or k > 1 and not lower:
                continue
            legal = (0, 1) if k == 1 else (0, k - 1, k)
            if any(not set(legal) & Z[v].keys() for v in vertices):
                continue
            p = cnf.new()
            if f in forbidden:
                cnf.add(-p, forbidden[f])
            cnf.add(-p, *(Z[v][k] for v in upper))
            for v in vertices:
                cnf.add(-p, *(Z[v][j] for j in legal if j in Z[v]))
            if k > 1:
                cnf.add(-p, *(Z[v][k - 1] for v in lower))
                for v in lower:
                    offers.setdefault((v, k - 1, 1), []).append(p)
            else:
                score[f] = p
            if k < 9:
                for v in upper:
                    q = cnf.new()
                    cnf.add(-q, p)
                    cnf.add(-q, Z[v][k])
                    for u in upper:
                        if u != v:
                            cnf.add(-q, -Z[u][k])
                    offers.setdefault((v, k, 2), []).append(q)
    for v, d in Z.items():
        for t, p in d.items():
            if 0 < t < 9:
                for bit in (1, 2):
                    if bit & missing.get(v, 3):
                        cnf.add(-p, *offers.get((v, t, bit), []))
    fresh = [p for f, p in score.items() if f not in old_sites()]
    old = [p for f, p in score.items() if f in old_sites()]
    cnf.at_least(fresh, m)
    cnf.at_least(old, o)
    # A risky representative cannot cover a safe realization with
    # the same goals. In that case forbid only the risky realizations.
    critical = [(4, -2)] if r == LEFT else [(4, 2), (6, 2)]
    for goals, (risky, _) in sorted(known.items(), key=lambda pair: sorted(pair[0])):
        avoid = [-score[f] for f in sorted(goals)]
        assert len(avoid) == m + o
        if risky:
            for v in critical:
                cnf.add(*avoid, Z[v][0])
        else:
            cnf.add(*avoid)
    return cnf
