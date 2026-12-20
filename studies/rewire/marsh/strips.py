"""Adapt bloom's side formula to all three cut modes of mist."""

from itertools import combinations

from reservoir import LEFT, RIGHT, labelrow, old_sites

# isort: split
from boards import coord
from side import Formula, geometry


def excluded(key, known):
    """An unsatisfiability certificate covers all listed masks and their safe variants."""
    mode0, r, seam, flags, m, o = key
    cnf = Formula()
    domains, adj, pairs = geometry(r)
    fixed = labelrow(r, seam)
    missing = {}
    for x, h in enumerate(flags, r + 1):
        v = coord(r, x, 1)
        assert fixed.get(v, 0) in domains[v]
        domains[v] = {fixed.get(v, 0)}
        missing[v] = int(h)
    if mode0 == "R" and fixed.get((16, 2)):
        drop = [(12, 2), (12, 4)]
    elif r == RIGHT:
        drop = [(12, 2)] + ([(8, 2), (10, 2)] if mode0 == "G" else [])
    elif mode0 == "X":
        drop = [(10, -2), (10, -4), (12, -2), (12, -4), (14, -2)]
    else:
        drop = [(12, -2), (14, -2)] + ([(8, -2), (10, -2)] if mode0 == "Z" else [])
    for v in drop:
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
    if mode0 == "X":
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
