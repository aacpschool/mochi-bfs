"""Exhaust all sizes up to a given area. Exact scores for promising subtrees,
otherwise a one-sided bound. Neither choices nor height are read from a witness.
"""

from collections import defaultdict
from functools import lru_cache
from heapq import heappop, heappush

TARGET = (167, 120)


def allowed(s, t, l, r, h, j, reverse):
    if t < 12:
        return False
    if s - t not in (0, 2):
        return reverse and s - t == -2 and l == r == -2
    if s == t and l == r == 0:
        return False
    q = max(s + l, t + r)
    return (q <= s or h & 1) and (q <= t or j & 1)


def outputs(h, j):
    return ((j & 4) >> 2) | ((h & 28) >> 1) | (j & 16)


def table(seeds, cutoff, reverse, limit=20040, exact=20040):
    best = {}
    coarse = {}
    detail = defaultdict(dict)
    heap = []
    rows = defaultdict(list)

    def add(key, f, stamp=None):
        if key not in best:
            heappush(heap, (key[0] * key[1], *key))
            best[key] = f
        elif best[key] < f:
            best[key] = f
        if stamp is None:
            if f > coarse.get(key, 0):
                coarse[key] = f
        else:
            q = detail[key]
            if f > q.get(stamp, 0):
                q[stamp] = f

    for w, b, c, d, f, h in seeds:
        x, y = w + 1, (b + c + 2) // 2
        assert x * y <= exact and x >= 11 and y >= 9 and 5 * y <= 8 * x and 5 * x <= 16 * y
        stamp = (b, d, h) if 507 * x * y - 2500 * f <= cutoff else None
        add((x, y), f, stamp)

    @lru_cache(None)
    def ports(k, shift):
        out = defaultdict(list)
        for (b, d, h), f in detail[k].items():
            for l in (-4, -2, 0) if h & 2 else (-2, 0):
                out[b + d + shift + l].append((b + shift, l, h, f))
        return out

    def pair(u, v, a):
        x, y = 2 * a + 1, (u + v) // 2
        if x * y > limit:
            return
        left, right = (u, a), (v, a + 1)
        key = (x, y)
        # Larger sizes or two children whose scores cannot make the cut.
        hi = best[left] + best[right]
        first = (507 * x * y - cutoff + 2499) // 2500
        if x * y > exact or hi < first:
            add(key, hi)
            return
        # Bound every case with a child that has lost its details.
        if left in coarse:
            add(key, coarse[left] + best[right])
        if right in coarse:
            add(key, best[left] + coarse[right])
        if left not in detail or right not in detail:
            return
        L, R = ports(left, 2), ports(right, 0)
        low = 0
        for d in L.keys() & R.keys():
            for s, l, h, f in L[d]:
                for t, r, j, g in R[d]:
                    if not allowed(s, t, l, r, h, j, reverse):
                        continue
                    total = f + g
                    if total < first:
                        if total > low:
                            low = total
                    else:
                        add(key, total, (u - 1, d, outputs(h, j)))
        if low:
            add(key, low)

    while heap:
        _, x, y = heappop(heap)
        for v in rows[y + 1]:
            pair(x, v, y)
        for u in rows[y - 1]:
            pair(u, x, y - 1)
        rows[y].append(x)
    ports.cache_clear()
    print(
        "sizes",
        len(best),
        "details",
        sum(map(len, detail.values())),
        "cap",
        best[TARGET],
        "without details",
        coarse.get(TARGET, 0),
        flush=True,
    )
    return best, coarse, detail
