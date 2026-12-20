"""Independent small cases and exact checks of sampling along the time axis."""

from fractions import Fraction as F
from functools import cache
from itertools import pairwise, product
from pathlib import Path
from random import Random


@cache
def cover(n, bits):
    """Children of a chosen set in an n by n array of positions."""
    out = 0
    for z in range(n * n):
        if bits >> z & 1:
            y, x = divmod(z, n)
            for a, b in product(range(2), repeat=2):
                out |= 1 << ((y + a) * (n + 1) + x + b)
    return out


@cache
def layers(d, mask):
    """Search by choosing a parent for the first unserved child."""
    if d == 0:
        return (1,)
    best = None

    def search(selected):
        nonlocal best
        unmet = mask & ~cover(d, selected)
        if not unmet:
            prev = layers(d - 1, selected)
            score = sum(u.bit_count() for u in prev) + mask.bit_count()
            if best is None or score < best[0]:
                best = (score, prev + (mask,))
            return
        if best is not None and d + selected.bit_count() + mask.bit_count() >= best[0]:
            return
        z = (unmet & -unmet).bit_length() - 1
        y, x = divmod(z, d + 1)
        for a, b in product((y - 1, y), (x - 1, x)):
            if 0 <= a < d and 0 <= b < d:
                search(selected | 1 << (a * d + b))

    search(0)
    assert best is not None
    return best[1]


def cells(d, m, mask):
    return len(
        {
            (x + i, y + j)
            for y, x in product(range(d + 1), repeat=2)
            if mask >> ((d + 1) * y + x) & 1
            for i, j in product(range(m), repeat=2)
        }
    )


def check_report():
    r = (Path(__file__).with_name("report.txt")).read_text().splitlines()
    assert len(r) == 21
    total = 0
    for line in r[1:]:
        size, depth, items, fixed, t, upper = line.split()
        m, d, x = int(size), int(depth), int(t, 16)
        assert int(items) == (1 << ((d + 1) ** 2)) - 1
        z = layers(d, x)
        cost = sum(u.bit_count() for u in z[1:])
        assert F(m * cost, cells(d, m, x)) == F(fixed)
        assert F(upper) == 2
        if d <= 2:
            for u in range(1, int(items) + 1):
                total += 1
                c = sum(v.bit_count() for v in layers(d, u)[1:])
                assert F(m * c, cells(d, m, u)) >= F(fixed)
                assert F(m * (c + 2 * (m + d)), cells(d, m, u)) >= F(upper)
    print("witnesses", len(r) - 1, "small masks", total)


def union(boxes):
    X = sorted({a for x, _, s in boxes for a in (x, x + s)})
    Y = sorted({a for _, y, s in boxes for a in (y, y + s)})
    return sum(
        (b - a) * (d - c)
        for a, b in pairwise(X)
        for c, d in pairwise(Y)
        if any(x <= a < x + s and y <= c < y + s for x, y, s in boxes)
    )


def check_sampling():
    # A leaf has side p=(m-1)*q. The new mesh step is q.
    rng = Random(119)
    samples = 0
    for _case in range(450):
        m = rng.randint(2, 9)
        q = rng.randint(2, 7)
        p = (m - 1) * q
        root = q * rng.randint(m + 1, m + 12) + rng.randrange(q)
        leaves = []
        active = [(0, 0, root)]
        chain = {}
        L = 0
        while active:
            x, y, s = active.pop()
            if s == p:
                leaves.append((x, y, p))
                continue
            stop = len(active) + len(leaves) >= 9 or not rng.randrange(3)
            for _ in range(1 if stop else rng.randint(1, 3)):
                a = p if stop else rng.randrange(p, s)
                L += s - a
                u, v = rng.randint(x, x + s - a), rng.randint(y, y + s - a)
                active.append((u, v, a))
                for j in range(a, s):
                    chain.setdefault(j, []).append(
                        (min(u, x + s - j), min(v, y + s - j))
                    )
        chain[root] = [(0, 0)]
        pos = {
            h: [(x, y, h * q) for x, y in chain[h * q]] for h in range(m, root // q + 1)
        }
        assert L == sum(len(t) for t in chain.values()) - 1
        assert q * sum(len(pos[h]) for h in range(m, root // q)) <= L
        base = union(leaves)
        total = 0
        for a, b in product(range(q), repeat=2):
            last = None
            for h in range(m, root // q + 1):
                now = [((x + a) // q, (y + b) // q, h) for x, y, _ in pos[h]]
                if last is None:
                    val = union(now)
                    total += val
                else:
                    assert all(
                        any(u <= x <= u + 1 and v <= y <= v + 1 for u, v, _ in now)
                        for x, y, _ in last
                    )
                last = now
            samples += 1
        assert total == union(pos[m]) >= base
    print("translation pairs", samples)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    check_report()
    check_sampling()
