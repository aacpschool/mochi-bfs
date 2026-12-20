"""Factor out the 85 cells common to the 32 pairs at M=68 and 69."""

from collections import Counter
from itertools import product

from decode import encode
from model import CELLS, N, bits

WINDOW = tuple(i for i, (x, y) in enumerate(CELLS) if x >= 13 and y >= 10)
MASK = sum(1 << v for v in WINDOW)


def parts(d, rows):
    """Check independence of variables, even when distances are retained."""
    inside = set(WINDOW)
    result = []
    for region in (inside, set(range(N)) - inside):
        variables = tuple((v, d[v]) for v in sorted(region))
        rules = []
        for clause in rows:
            if any(v in region for v, k in clause):
                assert all(v in region for v, k in clause)
                rules.append(clause)
        result.append((variables, tuple(rules)))
    return result


def patterns(inside):
    key, rows = inside
    free = [v for v, a in key if a.bit_count() > 1]
    d = dict(key)
    static = sum(1 << v for v, a in key if v not in free and a > 1)
    assert all(d[v].bit_count() == 2 and d[v] & 1 for v in free)
    variants = []
    for choice in product(*(bits(d[v]) for v in free)):
        values = dict(zip(free, choice))
        if all(any(values[v] & k for v, k in c) for c in rows):
            variants.append(sum(int(x > 1) << i for i, x in enumerate(choice)))
    return [hex(static), free, sorted(variants)]


def expand(packed):
    base, free, variants = packed
    return [
        int(base, 16) | sum(1 << v for i, v in enumerate(free) if x >> i & 1)
        for x in variants
    ]


def swapped(board, m, patterns):
    p = encode(board)
    other = min(expand(patterns[str(137 - m)]), key=lambda q: (p ^ q).bit_count())
    return (p & ~MASK) | other


def coefficients(seq):
    return " ".join(f"{n}:{seq[n]}" for n in sorted(seq))


def points(mask):
    return " ".join(f"({i},{j})" for t, (i, j) in enumerate(CELLS) if mask >> t & 1)


def verify_windows(cases, book):
    assert len(WINDOW) == 85 and len(cases[68]) == len(cases[69]) == 32
    inside = {}
    output = []
    packed = {}
    for m in (68, 69):
        inside[m] = cases[m][0][0]
        assert all(a == inside[m] for a, b in cases[m])
        packed[str(m)] = patterns(inside[m])
        key, rows = inside[m]
        output.append(f"M {m} domains (dash = wall, + = optional)")
        d = dict(key)
        for i in range(13, 30):
            row = []
            for k in WINDOW:
                if CELLS[k][0] == i:
                    a = d[k]
                    row.append(
                        "-"
                        if a == 1
                        else str(a.bit_length() - 1) + ("+" if a & 1 else "")
                    )
            output.append(f"{i} " + " ".join(row))
        for c in rows:
            assert all(k == 1 or k == d[v] - 1 for v, k in c)
            output.append(
                " or ".join(
                    ("closed" if k == 1 else "open") + str(CELLS[v]) for v, k in c
                )
            )
    a, b = expand(packed["68"]), expand(packed["69"])
    assert len(a) == len(set(a)) == 1728 and len(b) == len(set(b)) == 3072
    for i, ((_, x), (_, y)) in enumerate(zip(cases[68], cases[69], strict=True), 1):
        assert x == y
        u, v = book.sizes(68, i), book.sizes(69, i)
        assert sum(u.values()) * 16 == sum(v.values()) * 9
        # Coefficient identity, including the shift by the origin.
        assert convolution(u, weights(b)) == convolution(v, weights(a))

    dist = Counter()
    left, right = [N] * len(a), [N] * len(b)
    closest = Counter()
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            d = (x ^ y).bit_count()
            dist[d] += 1
            left[i] = min(left[i], d)
            right[j] = min(right[j], d)
            if d == 15:
                closest[x & ~y, y & ~x] += 1
    assert min(dist) == 15 and sorted(closest.values()) == [12, 12]
    assert left.count(15) == 24 and right.count(15) == 12
    output.extend(
        [
            "68 open " + coefficients(weights(a)),
            "69 open " + coefficients(weights(b)),
            "all pairs " + coefficients(dist),
            "68 to nearest " + coefficients(Counter(left)),
            "69 to nearest " + coefficients(Counter(right)),
        ]
    )
    for (drop, add), count in sorted(closest.items()):
        output.append(f"{count} close {points(drop)} open {points(add)}")
    return packed, "\n".join(output) + "\n"


def weights(seq):
    return Counter(x.bit_count() for x in seq)


def convolution(p, q):
    out = Counter()
    for i, x in p.items():
        for j, y in q.items():
            out[i + j] += x * y
    return out
