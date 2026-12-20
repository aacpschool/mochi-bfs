"""Cross-check the reduction, charging and Euler terms against actual BFS layers."""

import os
import subprocess
from collections import Counter
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
WEIGHTS = (
    (105101, 1021141, 169368, 0, 499998, 500002),
    (0, 295538, 783782, 0, 126074, 0),
    (139883, 64020, 28840, 0, 0, 0),
    (254499, 5867, 255885, 0, 0, 250002),
)
PAIRS = [(a, b) for a in range(1, 4) for b in range(a, 4)]


def around(p):
    i, j = p
    return (i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)


def neighbors(points):
    return {q for p in points for q in around(p)}


def bfs(cells, root):
    dist = {root: 0}
    queue = [root]
    for v in queue:
        for u in around(v):
            if u in cells and u not in dist:
                dist[u] = dist[v] + 1
                queue.append(u)
    return dist


def minimal(dist, d):
    levels = [set() for _ in range(d + 1)]
    for p, t in dist.items():
        if t <= d:
            levels[d - t].add(p)
    for t in range(1, d + 1):
        cover = {p: levels[t - 1].intersection(around(p)) for p in levels[t]}
        number = Counter(c for v in cover.values() for c in v)
        for p in sorted(cover):
            if all(number[c] > 1 for c in cover[p]):
                number.subtract(cover[p])
                levels[t].remove(p)
        assert all(number[c] for c in levels[t - 1])
        assert all(any(number[c] == 1 for c in cover[p]) for p in levels[t])
    verify = bfs(set.union(*levels), next(iter(levels[d])))
    assert all(verify[p] == d - t for t, row in enumerate(levels) for p in row)
    return levels


def select(levels, r):
    """Work in the original four-neighbor lattice. Keep full integer labels."""
    targets = levels[0]
    label = {p: (t + 1) // 2 for t in range(1, r + 1, 2) for p in levels[t]}
    before = len(label)

    def possible(c):
        u = label.get(c, 0)
        ports = [c] if u == 0 else around(c)
        return {
            b
            for f in ports
            if all(label.get(q, 0) in (0, u, u + 1) for q in around(f))
            for b in around(f)
            if label.get(b) == u + 1
        }

    def dependents(p):
        if label[p] == 1:
            return targets.intersection(around(p))
        return {q for q in neighbors(around(p)) if label.get(q) == label[p] - 1}

    # Deleting a corner may make a previously forbidden face usable.
    while True:
        prev = len(label)
        for p in sorted(label):
            if not any(possible(c) == {p} for c in dependents(p)):
                del label[p]
        if prev == len(label):
            break
    assert all(possible(v) for v in targets)
    assert all(possible(p) for p in label if label[p] < (r + 1) // 2)
    assert all(any(possible(c) == {p} for c in dependents(p)) for p in label)
    return label, before - len(label)


def euler(pixels, split):
    # V-E+F for closed unit tiles, splitting only diagonal pinches if requested.
    count = Counter((i + a, j + b) for i, j in pixels for a in (0, 1) for b in (0, 1))
    external = sum(q not in pixels for p in pixels for q in around(p))
    value = len(count) - len(pixels) - external // 2
    if split:
        value += sum(
            ((i, j) in pixels) == ((i - 1, j - 1) in pixels)
            for (i, j), v in count.items()
            if v == 2
        )
    return value


def credits(data, stops):
    total = 0
    for h, row in enumerate(WEIGHTS, 2):
        layer = {(i, j) for (i, j), x in data.items() if x >= h}
        if not layer:
            continue
        for (a, b), weight in zip(PAIRS, row):
            for w, k in [(a, b), (b, a)]:
                pixels = {
                    (i + p, j + q) for i, j in layer for p in range(w) for q in range(k)
                }
                number = euler(pixels, w == k == 3)
                assert number <= len(stops)
                total -= 8 * weight * number
    return total


def audit(dist, d, r, s, out, stats):
    levels = minimal(dist, d)
    label, removed = select(levels, r)
    # Only regular early sites can affect the exact finite charge.
    pb = {
        p
        for t in range(s, d + 1)
        if t % 2
        for p in levels[t]
        if sum(
            q in dist and d - dist[q] >= s and q in levels[d - dist[q]]
            for q in around(p)
        )
        >= 2
    }
    pw = {
        p
        for t in range(s, d + 1)
        if t % 2 == 0
        for p in levels[t]
        if len(pb.intersection(around(p))) == 2
    }

    used = neighbors(label)
    virtual = {f for f in used if max(label.get(q, 0) for q in around(f)) == 1}
    assert levels[0] <= virtual and not pw & used
    assert not neighbors(levels[0]) & pb
    assert all(len(pb.intersection(around(f))) <= 2 for f in virtual)

    black = neighbors(used) | pb
    m = {p: len(used.intersection(around(p))) for p in black}
    excluded = label.keys() | {p for p in black if m[p] > 2}
    assert pb.isdisjoint(excluded)
    blocked = excluded | neighbors(virtual)
    bad = pb & blocked
    assert len(bad) <= 2 * len(virtual - levels[0])
    cost = budget = 0
    local = {}
    for f in neighbors(black):
        corners = set(around(f))
        charge = 16 - 4 * len(corners & pb) - 8 * (f in pw)
        assert charge >= 0
        bonus = (
            16
            if f in used
            else 12
            if len(corners - excluded) < 2
            else 4
            if len(corners - blocked) < 2
            else 0
        )
        assert bonus <= charge + 4 * (
            len(corners & bad) + (f in used) * len(corners & (pb - bad))
        )
        cost += bonus - 4 * (f in used) * len(corners - blocked)
        budget += charge
        local[f] = bonus - sum(m.get(q, 0) for q in corners - blocked)
    assert cost == sum(local.values()) <= budget + 32 * len(virtual - levels[0])
    # Convert black corners and white faces separately.
    by, bx = min(label)

    def corner(p):
        y, x = p[0] - by, p[1] - bx
        return (y + x) // 2, (y - x) // 2

    def face(p):
        return corner((p[0] - 1, p[1]))

    data = {corner(p): min(5, u) for p, u in label.items()}
    stops = {corner(p) for p, u in label.items() if 2 * u - 1 == r}
    windows = {(i - a, j - b) for i, j in data for a in range(4) for b in range(4)}
    exp = {face(f): v for f, v in local.items() if v}
    target = {face(f) for f in virtual}
    assert exp.keys() | target <= {(i + 1, j + 1) for i, j in windows}
    print(len(windows), file=out)
    for i, j in sorted(windows):
        keys = [(i + a, j + b) for a in range(4) for b in range(4)]
        p = i + 1, j + 1
        code = "".join(str(data.get(q, 0)) for q in keys)
        print(
            code, int(p in target), exp.get(p, 0), int(stops.isdisjoint(keys)), file=out
        )
    print(credits(data, stops), file=out)
    stats.update(
        {
            "layers": 1,
            "removed": removed,
            "early": len(pb) + len(pw),
            "bad": len(bad),
            "virtual": len(virtual),
            "targets": len(levels[0]),
            "capped": list(data.values()).count(5),
        }
    )


def main():
    if not __debug__:
        raise SystemExit("Please enable assertions")
    rng = Random(114)
    stats = Counter()
    with TemporaryDirectory() as tmp:
        exe = Path(tmp) / "sample"
        subprocess.run(
            [
                os.environ.get("CXX", "c++"),
                "-O2",
                "-std=c++17",
                HERE / "sample.cpp",
                "-o",
                exe,
            ],
            check=True,
        )
        table = Path(tmp) / "table"
        with table.open("w") as out:
            for z in range(2**11):
                dist = bfs({divmod(i + 1, 4) for i in range(11) if z >> i & 1}, (0, 0))
                for d in range(3, max(dist.values()) + 1):
                    audit(dist, d, 3, 7, out, stats)
            print("3x4 masks", 2**11, "distance choices", stats["layers"], flush=True)
            # A missed virtual target at (1,1) really can touch two early corners.
            for w in range(12, 40):
                stem = {(1, -1), (1, 0), (1, w), (3, 1)}
                stem.update((0, x) for x in range(w + 1))
                stem.update((2, x) for x in range(1, w + 1))
                dist = bfs(stem, (1, -1))
                assert max(dist.values()) == 2 * w + 4
                prev = stats["bad"]
                audit(dist, 2 * w + 4, 11, 15, out, stats)
                assert stats["bad"] >= prev + 2
            print("hairpins", 28, "bad corners", stats["bad"], flush=True)
            for _ in range(300):
                h, w = rng.randrange(12, 35), rng.randrange(14, 40)
                p = rng.uniform(0.54, 0.91)
                cells = {(i, j) for i in range(h) for j in range(w) if rng.random() < p}
                origin = rng.choice(sorted(cells))
                dist = bfs(cells, origin)
                D = max(dist.values())
                if D < 11:
                    continue
                d = rng.randrange(max(11, D // 2), D + 1)
                for r in (3, 9, 11):
                    audit(dist, d, r, r + 4, out, stats)
            print("including random boards", *sorted(stats.items()), flush=True)
            assert all(stats[k] > 0 for k in ("bad", "removed", "capped"))
        with table.open("r") as inp:
            subprocess.run([exe], stdin=inp, check=True)


if __name__ == "__main__":
    main()
