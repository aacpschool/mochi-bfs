"""Decompose a feasible total for any number of independent frames."""

from argparse import ArgumentParser
from collections import Counter
from itertools import pairwise

VERTICES = [
    (0, 131),
    (30, 98),
    (35, 92),
    (43, 82),
    (48, 75),
    (50, 72),
    (53, 67),
    (57, 59),
    (62, 48),
    (68, 31),
    (69, 25),
]


def segment(n, m):
    if n < 1 or not 0 <= m <= 69 * n:
        raise ValueError("Need n >= 1 and 0 <= M <= 69n")
    for (a, p), (b, q) in pairwise(VERTICES):
        if m <= b * n:
            return a, p, b, q
    raise AssertionError


def limit(n, m):
    a, p, b, q = segment(n, m)
    return n * p + (m - a * n) * (q - p) // (b - a)


def allocate(n, m, o=None):
    cap = limit(n, m)
    if o is None:
        o = cap
    if not max(0, n - m) <= o <= cap:
        raise ValueError(f"Need {max(0, n - m)} <= O <= {cap}")
    if o < n:
        # Split the new sites evenly. Every zero needs an old site.
        a, r = divmod(m, n)
        groups = Counter({a: n - r, a + 1: r})
    else:
        a, _, b, _ = segment(n, m)
        k, r = divmod(m - n * a, b - a)
        groups = Counter({a: n - k, b: k})
        if r:
            groups[a] -= 1
            groups[a + r] += 1
    out = Counter()
    rest = o - sum(count for x, count in groups.items() if not x)
    for x, count in sorted(groups.items()):
        if not count:
            continue
        lo = int(x == 0)
        take = min(rest, count * (limit(1, x) - lo))
        u, v = divmod(take, count)
        out[x, lo + u] += count - v
        if v:
            out[x, lo + u + 1] += v
        rest -= take
    assert not rest and sum(out.values()) == n
    assert sum(x * c for (x, y), c in out.items()) == m
    assert sum(y * c for (x, y), c in out.items()) == o
    assert all(0 <= x <= 69 and int(x == 0) <= y <= limit(1, x) for x, y in out)
    return out


def check(best):
    assert best == [limit(1, m) for m in range(70)]
    prior = [0]
    for n in range(1, 13):
        nxt = [-1] * (69 * n + 1)
        for i, u in enumerate(prior):
            for j, v in enumerate(best):
                nxt[i + j] = max(nxt[i + j], u + v)
        assert nxt == [limit(n, m) for m in range(69 * n + 1)]
        for m, hi in enumerate(nxt):
            lo = max(0, n - m)
            for o in (lo, n - 1 if lo < n else n, n, (lo + hi) // 2, hi):
                allocate(n, m, o)
        prior = nxt
    print("Independent sums checked by max-plus convolution for 1 to 12 frames.")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("n", type=int)
    parser.add_argument("m", type=int)
    parser.add_argument("o", type=int, nargs="?")
    args = parser.parse_args()
    try:
        data = allocate(args.n, args.m, args.o)
    except ValueError as exc:
        parser.error(str(exc))
    print("count M O")
    for (m, o), c in sorted(data.items()):
        print(c, m, o)


if __name__ == "__main__":
    main()
