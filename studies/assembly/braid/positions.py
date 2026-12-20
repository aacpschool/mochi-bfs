"""Place the full expression graph in one coordinate system."""

from collections import Counter, defaultdict
from functools import lru_cache
from geometry import decode, library, stem
from sets import Sets

origin = (0, 0, 1, 0, 0, 1)


def side(p, u, sign):
    x, y, s, t, c, d = p
    return x + s * u, y + t * u, c * sign, d * sign, s, t


def place(p, Q):
    x, y, s, t, c, d = p
    return frozenset((x + s * a + c * b, y + t * a + d * b) for a, b in Q)


entrance = frozenset([(1, -1), (2, 0)])


@lru_cache(None)
def leaf(i, term):
    shape, q = decode(library()[0][i])
    if not term:
        return q - entrance
    now = {(0, 0)}
    step = 0
    while q:
        step += 1
        now = {
            (a + x, b + y)
            for a, b in now
            for x in (-1, 1)
            for y in (-1, 1)
            if (a + x, b + y) in q
        }
        assert now
        q -= now
    assert step == shape[3] and len(now) == shape[4]
    return now


def choices(nodes, j, p, term):
    for z in nodes[j][1]:
        if len(z) == 1:
            yield place(p, leaf(z[0], term)), ()
        else:
            a, b, l, r = z
            s = nodes[a][0][1] + 2
            t = nodes[b][0][1]
            core = frozenset() if term else place(p, stem(s, t, l, r) - entrance)
            yield core, ((a, side(p, s, -1)), (b, side(p, t, 1)))


def spatial(graph, term):
    nodes, roots = graph
    roots0 = tuple((j, origin) for j in roots)
    jobs = {}
    turns = set()
    refs = defaultdict(Counter)

    def walk(key, path):
        j, p = key
        if nodes[j][0][:5] == [32, 20, 20, 35, 140]:
            turns.add((path, p))
        if key in jobs:
            return
        items = []
        for core, children in choices(nodes, j, p, term):
            for m, k in enumerate(children):
                refs[path, m][nodes[k[0]][0][1] + 2 * (m == 0)] += 1
                walk(k, path + ("L" if m == 0 else "R"))
            items.append((core, children))
        jobs[key] = items

    for k in roots0:
        walk(k, "")
    jobs[None] = [(frozenset(), (r,)) for r in roots0]
    must = {}
    may = {}
    for key, items in jobs.items():
        alls = []
        some = []
        for core, children in items:
            a = core.union(*(must[k] for k in children))
            b = core.union(*(may[k] for k in children))
            assert len(b) == len(core) + sum(len(may[k]) for k in children)
            alls.append(a)
            some.append(b)
        must[key] = frozenset.intersection(*alls)
        may[key] = frozenset.union(*some)

    # The order has no bearing on the result. Keep nearby subtrees together.
    def label(pt):
        a, b = pt
        path = ""
        while (path, int(b >= 0)) in refs:
            m = int(b >= 0)
            u = refs[path, m].most_common(1)[0][0]
            a, b = abs(b), a - u
            path += "R" if m else "L"
        return path, a, b

    free = sorted(may[None] - must[None], key=label)
    return jobs, must, may, free, turns


def distinct(graph, term):
    jobs, must, may, free, turns = spatial(graph, term)
    ids = {p: i for i, p in enumerate(free)}
    z = Sets(len(free))
    index = {}
    pending = Counter(
        k for items in jobs.values() for core, children in items for k in children
    )
    threshold = 120000
    for key, items in jobs.items():
        out = 0
        for core, children in items:
            if len(z.rows) > threshold:
                rep = z.compact(set(index.values()) | {out})
                index = {k: rep[i] for k, i in index.items()}
                out = rep[out]
                threshold = len(z.rows) + 120000
                del rep
            fixed = core.union(*(must[k] for k in children)) - must[key]
            node = z.singleton(ids[p] for p in fixed)
            for k in reversed(children):
                candidate = z.apply(node, index[k], True)
                assert z.count[candidate] == z.count[node] * z.count[index[k]]
                node = candidate
            out = z.apply(out, node, False)
            for k in children:
                pending[k] -= 1
                if not pending[k]:
                    del index[k]
        index[key] = out
    assert set(index) == {None}
    root = index[None]
    total = z.count[root]
    freq = dict(zip(free, z.range(root)))
    certain = must[None] if term else must[None] | entrance
    freq.update({p: total for p in certain})
    if term:
        assert sum(freq.values()) == 4063 * total
    print(
        "final sets" if term else "boards",
        total,
        "common",
        len(certain),
        "union",
        len(freq),
        flush=True,
    )
    return total, freq, turns
