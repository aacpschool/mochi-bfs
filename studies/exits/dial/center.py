"""Single-cell graph, shortest ways to change speed, and the two-bit test."""

from collections import Counter
from itertools import combinations, pairwise


def graph(codes, keys):
    n = len(codes)
    index = {k: i for i, k in enumerate(codes)}
    neighbors = [
        [index[k ^ 1 << j] for j in range(len(keys)) if k ^ 1 << j in index]
        for k in codes
    ]
    # Parallel BFS. Bit i of seen[j] means i is within this distance from j.
    seen = [1 << i for i in range(n)]
    full = (1 << n) - 1
    # For every origin, group possible destinations by Hamming distance.
    bits = [
        sum(1 << j for j, k in enumerate(codes) if k >> i & 1) for i in range(len(keys))
    ]
    diff = []
    for k in codes:
        buckets = [full]
        for i, v in enumerate(bits):
            changed = v ^ (full if k >> i & 1 else 0)
            buckets = (
                [buckets[0] & ~changed]
                + [(a & changed) | (b & ~changed) for a, b in pairwise(buckets)]
                + [buckets[-1] & changed]
            )
        diff.append(buckets)
    distance = 0
    overhead = Counter()
    while not all(s == full for s in seen):
        distance += 1
        nxt = []
        for i, (a, adj) in enumerate(zip(seen, neighbors)):
            for j in adj:
                a |= seen[j]
            nxt.append(a)
            fresh = a ^ seen[i]
            for h, targets in enumerate(diff[i]):
                both = fresh & targets
                if both:
                    assert distance >= h and (distance - h) % 2 == 0
                    overhead[distance - h] += both.bit_count()
        assert seen != nxt, "disconnected graph"
        seen = nxt
    assert sum(overhead.values()) == n * (n - 1) and all(
        t % 2 == 0 for t in overhead.values()
    )
    return (
        n,
        sum(map(len, neighbors)) // 2,
        distance,
        sorted((h, t // 2) for h, t in overhead.items()),
    )


def changes(codes, keys):
    pairs = Counter()
    degree = Counter()
    for d in (53, 55):
        distance = {}
        other = [m for m, v in codes.items() if v != d]
        for k in codes:
            if codes[k] != d:
                continue
            n = 0
            for x, y in combinations(range(18), 2):
                mask = (1 << x) | (1 << y)
                if codes.get(k ^ mask) == 108 - d:
                    assert mask & k == (mask if d == 53 else 0)
                    n += 1
                    if d == 53:
                        pairs[keys[x], keys[y]] += 1
            if d == 53:
                degree[n] += 1
            if n:
                distance[k] = 0
        # Distance to any vertex admitting a two-cell change.
        todo = list(distance)
        for k in todo:
            for j in range(18):
                y = k ^ 1 << j
                if codes.get(y) == d and y not in distance:
                    distance[y] = distance[k] + 1
                    todo.append(y)
        assert len(distance) + len(other) == len(codes)
        assert all(
            min((k ^ y).bit_count() for y in other) == r + 2
            for k, r in distance.items()
        )
        print("prepare", d, sorted(Counter(distance.values()).items()))
    return pairs, degree


def check(b):
    counts = Counter(len(masks) for _, masks in b.common)
    assert counts == ({2: 5, 3: 25} if b.c == 30 else {2: 6, 3: 22})
    width = sum(len(k) for k, _ in b.common)
    if b.c == 30:
        assert b.order == [0] and width == 55
        return
    assert width == 50
    assert all(
        bool(k >> b.keys.index((20, 4)) & 1) == (not b.plans[v].missing)
        for k, v in b.which.items()
    )
    for original in (False, True):
        codes = {
            k: b.plans[j].d
            for k, j in b.which.items()
            if not (original and b.plans[j].missing)
        }
        assert sum(n == 53 for n in codes.values()) == (2416 if original else 3376)
        for d in (53, 55):
            nodes = [v for v in codes if codes[v] == d]
            n, e, r, extra = graph(nodes, b.keys)
            print(
                "center",
                "original" if original else "all",
                d,
                n,
                e,
                r,
                "diameter",
                r + width,
                "detours",
                extra,
            )
        assert all(
            codes.get(k ^ 1 << j, d) == d for k, d in codes.items() for j in range(18)
        )
        # Test every pair of observed bits, allowing any rule on its four values.
        tests = []
        for x, y in combinations(range(18), 2):
            a, bits = 1 << x, 1 << y
            observed = [
                {k & (a | bits) for k, v in codes.items() if v == d} for d in (53, 55)
            ]
            if observed[0].isdisjoint(observed[1]):
                tests.append((b.keys[x], b.keys[y]))
                assert observed[0] == {a | bits}
        assert tests == [((18, 0), (19, -1))]
        print("readers", tests)
        pairs, degree = changes(codes, b.keys)
        print("changes", len(pairs), sum(pairs.values()), sorted(degree.items()))
        if not original:
            assert max(degree) == 8 and degree[8] == 2
            for (q, r), n in sorted(pairs.items()):
                print("pair", *q, *r, n)
