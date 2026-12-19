"""Check the column charges and both sides of the differential comparison."""

from collections import Counter
from fractions import Fraction
from itertools import product

if not __debug__:
    raise RuntimeError("Enable assertions")


def near(p):
    x, y = p
    return (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)


def crossings(h=5, w=6):
    def grow(path):
        x, _ = path[-1]
        if x == w - 1:
            yield path
            return
        for t in near(path[-1]):
            if not (0 <= t[0] < w and 0 <= t[1] < h):
                continue
            if any(p == t or t in near(p) for p in path[:-1]):
                continue
            yield from grow(path + [t])

    def mask(cells):
        return sum(1 << (x * h + y) for x, y in cells if 0 <= x < w and 0 <= y < h)

    # Stop on first hitting the right edge, extend four steps at each end.
    paths = []
    for row in range(h):
        for p in grow([(-1, row), (0, row)]):
            path = (
                [(x, row) for x in range(-4, -1)]
                + p
                + [(w + i, p[-1][1]) for i in range(4)]
            )
            points = set(path)
            adj = {q for v in path for q in near(v)}
            assert len(points) == len(path)
            assert all(len(points.intersection(near(v))) == 2 for v in path[1:-1])
            paths.append((path, mask(points), mask(points | adj)))

    def groups(current, candidates):
        if current:
            yield current
        for j, i in enumerate(candidates):
            yield from groups(
                current + [i],
                [k for k in candidates[j + 1 :] if not paths[k][1] & paths[i][2]],
            )

    tally = Counter()
    maximum = 0
    total = 0
    for ids in groups([], list(range(len(paths)))):
        all_cells = set()
        bills = Counter()
        v = x = d = 0
        for i in ids:
            path = paths[i][0]
            assert not any(all_cells.intersection([a, *near(a)]) for a in path)
            all_cells.update(path)
            middle = path[1:-1]
            freq = Counter(a for a, b in middle if 0 <= a < w)
            assert len(freq) == w
            v += len(middle)
            x += w
            d += sum(n >= 2 for n in freq.values())
            for pt in middle:
                other = set(near(pt)) - set(path)
                assert len(other) == 2
                for q in other:
                    bills[q] += 1 + int(freq[pt[0]] == 1)
        assert not set(bills) & all_cells and max(bills.values()) <= 4
        assert sum(bills.values()) + 4 * v == 6 * v + 2 * (x - d)
        assert x + d <= v and 6 * v + 2 * (x - d) >= 4 * (2 * x + d)
        assert (6 * v + 2 * (x - d)) + 2 * (2 * x + d) == 6 * (v + x)
        tally[len(ids)] += 1
        maximum = max(maximum, d)
        total += len(bills)
    print("crossings", len(paths), "families", *sorted(tally.items()))
    print("wall sites", total, "most doubles", maximum)


def differential():
    # Test (11) directly at both endpoints of the allowed derivative interval.
    n = 96
    high = low = 0
    for i, j in product(range(n // 2 + 1), range(n + 1)):
        u, y = Fraction(i, n), Fraction(j, n)
        omega = 1 + 2 * u
        stop = u / (2 * omega)
        h = u * stop / 2
        dh = stop * (1 - 2 * stop)
        J = h - omega * max(stop - y, 0) ** 2
        jp = max(u - 2 * omega * y, 0)
        rhs = J - y * jp + (u - jp) / 2
        assert 0 <= J <= h and 0 <= jp <= u
        for beta in (2 * u * stop / (1 - stop), 1) if u else (0,):
            du = beta * (1 + h) / dh if u else 0
            dj = (y * (1 - 2 * y) if y <= stop else dh) * du
            assert (1 - beta) * (h - J) + dh * du - dj >= 0
            assert (1 - beta) * (y + J) + dj >= rhs
            high += 1
    u = Fraction(1, 2)
    for i, j in product(range(n + 1), repeat=2):
        q, y = Fraction(i, n), Fraction(j, n)
        J = u * y - 2 * max(0, y - q) ** 2 + 2 * max(0, y - q - u / 4) ** 2
        jp = max(0, u - 4 * max(y - q, 0))
        rhs = J - y * jp + (u - jp) / 2
        assert 0 <= J <= min(u * y, u * q + u**2 / 8)
        assert Fraction(3, 2) * (u - jp) >= rhs >= 0
        assert 3 * (u - jp) <= 2
        low += 1
    print("high tests", high, "low tests", low)

    # Correlations in (12). In each child delta can be concentrated
    # preferentially on the low-y or high-y half. Use a clipped quadratic.
    n = 32
    positive = negative = 0
    u = 16
    for a, b, x, z in product(range(n + 1), range(n + 1), range(9), range(9)):
        y = (a, b)
        jp = [max(u - 4 * i, 0) for i in y]
        v = [min(4 * i, u) for i in y]
        d = (x, z)
        # r=16. Average price actually obtained from delta.
        paid = sum(p * t for p, t in zip(jp, d))
        difference = 2 * paid - sum(jp) * sum(d)
        positive += difference > 0
        negative += difference < 0
        assert paid >= u * sum(d) - 8 * sum(v)
    assert positive == negative > 0
    print("two parts", positive, "positive correlations", negative, "negative")


if __name__ == "__main__":
    crossings()
    differential()
