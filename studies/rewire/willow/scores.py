"""Check sparse separating scores, their lower bounds, and a two-table obstruction."""

from collections import Counter, defaultdict
from itertools import product

from pool import HERE, candidates, category, gap

# isort: split
from model import CELLS, bfs, frame


def weights():
    tables = defaultdict(dict)
    for row in (HERE / "scores.txt").read_text().splitlines():
        name, b, w, data = row.split()
        mask = frame.unpack(data)
        table = tables[name, b]
        assert mask <= set(CELLS) - table.keys() and int(w) in {-2, -1, 1, 2}
        table.update(dict.fromkeys(mask, int(w)))
    for name, b in product(("int", "half"), ("32", "33")):
        table = tables[name, b]
        assert sum(map(abs, table.values())) == 2 * ({"32": 90, "33": 83}[b]) - (
            name == "half"
        )
        if name == "int":
            assert set(table.values()) == {-2, 2}
    return tables


def ranges(nodes, roots):
    for (kind, b), w in weights().items():
        lo = [0] + [w.get(v, 0) for v in CELLS]
        hi = lo[:]
        for a, c, *plus in nodes:
            lo.append(min(lo[a], lo[c]) if plus else lo[a] + lo[c])
            hi.append(max(hi[a], hi[c]) if plus else hi[a] + hi[c])
        left, right = defaultdict(list), defaultdict(list)
        for j, (_, z) in zip(roots, candidates(), strict=True):
            t, code = category()[z]
            if t == 31:
                left[code].append(lo[j])
            else:
                right[code].append(hi[j])
        lines = [min(left[k]) for k in ("33", "32")] + [
            max(right[k]) for k in ("33", "D", "32")
        ]
        assert (
            lines
            == {
                ("int", "32"): [64, 60, -68, -64, -64],
                ("half", "32"): [64, 60, -68, -64, -64],
                ("int", "33"): [66, 62, -68, -64, -54],
                ("half", "33"): [67, 63, -67, -63, -53],
            }[kind, b]
        )
        for k in ("33", "32"):
            for r in ("33", "D") if b == "33" else ("D", "32"):
                target = gap(k, b if b == "32" else r)
                assert min(left[k]) - max(right[r]) == 2 * target
        print("scores x2", kind, b, *lines)


def board(data):
    cells = frame.unpack(data)
    layers = bfs(cells)
    t, code = category()[frozenset(layers[37])]
    assert (16, 2) in layers[t - 1]
    return cells, t, code


def check_dual(moves):
    # A weight of +/-1 is forced on every cell of every sharp transition.
    groups = defaultdict(list)
    conflict = []
    for row in (HERE / "dual.txt").read_text().splitlines():
        key, *rest = row.split()
        if key == "conflict":
            assert not conflict
            conflict = [board(x) for x in rest]
        else:
            side, m, data = rest
            groups[key].append((int(side), int(m), *board(data)))
    assert groups.keys() == {"32", "33"}
    x, y = conflict
    assert x[1:] == (31, "33") and y[1:] == (35, "33")
    for b, scale in [("32", 4), ("33", 16)]:
        plus, minus = [set.union(*(q[i] for q in moves[b, b])) for i in (0, 1)]
        assert not plus & minus and len(plus | minus) == {"32": 65, "33": 70}[b]
        if b == "32":
            # Even the best scores outside the forced cells do not suffice.
            p, q = x[0], y[0]
            assert len(p ^ q) == 70
            assert ((p - q) & minus) | ((q - p) & plus) == {(17, 9), (22, 14)}
        mass = Counter()
        delta = Counter()
        demand = 0
        for sign, m, p, t, cls in groups[b]:
            assert sign in (-1, 1) and m > 0
            assert t == (31 if sign == 1 else 35)
            if sign < 0:
                assert cls == b or (cls == "D" and b == "32")
            else:
                assert cls == b or b == "33"
                demand += m * gap(cls, b)
            mass[sign] += m
            for v in p:
                delta[v] += sign * m
        assert mass[1] == mass[-1] == {"32": 18, "33": 64}[b]
        fixed = sum(delta[p] for p in plus) - sum(delta[p] for p in minus)
        excess = sum(
            max(0, abs(delta[p]) - scale) for p in delta.keys() - (plus | minus)
        )
        price = demand - fixed - excess
        assert price == {"32": 98, "33": 200}[b]
        print(
            "dual",
            b,
            "mass",
            mass[1],
            "demand",
            demand,
            "fixed",
            fixed,
            "excess",
            excess,
            "outside",
            price,
            scale,
        )
