"""Verify the entrance pairs, a weaker hypothesis and all the layer choices."""

from itertools import product

from prefix import HERE, board, decode, near, ports, reach, roots


def bridges(c):
    R, P = roots(c), ports(c, 15)
    by_port = {p: near(p) & set().union(*(near(q) for q in R)) for p in sorted(P)}
    assert all(len(x) == 2 for x in by_port.values())
    via = {}
    for p, pair in by_port.items():
        assert all(len(near(v) & R) == 1 for v in pair)
        start = {q for v in pair for q in near(v) & R}
        assert len(start) == 1
        (via[p],) = start
    assert set(via.values()) == R
    return by_port


def choices(c):
    return product(*[[{a}, {b}, {a, b}] for a, b in map(sorted, bridges(c).values())])


def samples():
    total = 0
    for row in (HERE / "boards.txt").read_text().splitlines():
        _, c, d, bits = row.split()
        c, d = int(c), int(d)
        cells = decode(c, bits)
        D = reach(c, cells)
        first = {q for q, r in D.items() if r == d - 18}
        assert first == set().union(*bridges(c).values())
        outside = {q: r for q, r in D.items() if q not in first}
        seen = set()
        for pick in choices(c):
            active = frozenset().union(*pick)
            after = reach(c, (cells - first) | active)
            assert after == outside | {q: d - 18 for q in active}
            seen.add(active)
        assert len(seen) == 81
        total += len(seen)
    print("choices", total)


def wall(c, d, P, instance):
    dom, faces, second = instance
    R, cells = roots(c), board(c)
    forced = {(0, 0), (1, -1), (2, 0)}
    edge = {
        q
        for q in cells - R
        if (near(q) | {q}) & (P.keys() - R)
        and near(q) & (dom.keys() | faces | R)
        and not near(q) & forced
    }
    # No reference prefix is assumed here. Forbid exactly the listed cells,
    # together with the obligatory entry and used roots of the frame.
    allowed = cells - edge - R - set().union(*(near(q) for q in forced))
    layers = [R]
    for step in range(1, 20):
        layer = set().union(*(near(q) for q in layers[-1])) & allowed
        if step % 2:
            assert layer <= faces
        else:
            assert all(dom.get(q, 1) & (1 << (10 - step // 2)) for q in layer)
        layers.append(layer)
    assert layers[2] == second
    assert layers[1] == set().union(*bridges(c).values())
    assert len(edge) == (63 if c == 30 else 64)
    assert P.keys() >= R and {q for q, t in P.items() if t == d - 19} == R
    return edge


def parse(rows):
    ans = {}
    for line in (HERE / rows).read_text().splitlines():
        k, *pairs = line.split()
        values = {tuple(map(int, x.split(","))) for x in pairs}
        assert len(values) == len(pairs) and int(k) not in ans
        ans[int(k)] = values
    return ans


def check(data, scans):
    edges = {c: wall(c, d, P, scans[k]) for k, (c, d, P) in data.items() if k in (1, 3)}
    assert parse("walls.txt") == edges
    before = parse("early.txt")
    assert {k: len(v) for k, v in before.items()} == {1: 31, 3: 34, 7: 33}
    for k, (c, d, P) in data.items():
        assert all(q in P and P[q] < d - 19 for q in before[k])
        assert all((near(q) | {q}) & before[k] for q in edges[c])
        candidates = scans[k][2]
        assert candidates <= scans[3 if c == 32 else 1][2]
        first = set().union(*bridges(c).values())
        assert all(not any(P.get(v, d) < d - 19 for v in near(q)) for q in first)
    print("walls", len(edges[30]), len(edges[32]))
    samples()
    return edges


def compare_ash(edges):
    import importlib.util
    import sys
    from collections import Counter

    path = HERE.parent / "ash" / "verify.py"
    spec = importlib.util.spec_from_file_location("ash_examples", path)
    ash = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = ash
    spec.loader.exec_module(ash)
    n = Counter()
    for f, _, d, _, _, (_, _, c, cells) in ash.boards():
        D = reach(c, cells)
        assert {q for q, t in D.items() if t == d - 19} == roots(c)
        assert {q for q, t in D.items() if t == d - 17} == ports(c, 15)
        late = tuple(
            sorted((q, t - d) for q, t in D.items() if t > d - 19 and q in edges[c])
        )
        n[c, d, late] += 1
    assert dict(n) == {
        (30, 55, ()): 42,
        (32, 53, ()): 60,
        (32, 55, ()): 60,
        (32, 55, (((17, 3), 0),)): 60,
    }
    print(
        "ash",
        sum(n.values()),
        "avoid",
        sum(v for (c, d, out), v in n.items() if not out),
    )
