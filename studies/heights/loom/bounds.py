"""Check all upper bounds by integer edge potentials. Python >= 3.10."""

from collections import defaultdict, deque
from fractions import Fraction
from itertools import product

# residual height h -> (left weight numerator, denominator, ratio num, den)
TABLE = {
    3: (2, 3, 4, 3),
    4: (5, 7, 25, 14),
    5: (1, 2, 5, 2),
    6: (5, 12, 37, 12),
    7: (9, 19, 69, 19),
    8: (11, 20, 21, 5),
    9: (38, 67, 321, 67),
}
LEFT = (0, 1, 0)
CROSS = (1, 0, 1)


def runs(mask):
    """Maximal vertical intervals, inclusive."""
    i = 0
    while mask:
        if not mask & 1:
            i += 1
            mask >>= 1
            continue
        j = i
        while mask & 1:
            i += 1
            mask >>= 1
        yield j, i - 1


def columns(h):
    """Ignore connectivity first. Each run consumes and emits two ends in total."""
    by_parity = defaultdict(list)
    for m in range(1, 1 << h):
        chains = list(runs(m))
        for turns in product(*((1,) if i == j else range(4) for i, j in chains)):
            # One bit per end. 1 faces west, 0 faces east.
            west = [
                ((t & 1) << i) | (((t >> 1) & 1) << j)
                for (i, j), t in zip(chains, turns)
            ]
            east = [
                (((~t) & 1) << i) | (((~t >> 1) & 1) << j)
                for (i, j), t in zip(chains, turns)
            ]
            l, r = sum(west), sum(east)
            if not l or not r or l & (l >> 1) or r & (r >> 1):
                continue
            for colors in product(range(3), repeat=len(chains)):
                prev = [0] * 3
                nxt = [0] * 3
                counts = [0] * 3
                for (i, j), a, b, c in zip(chains, west, east, colors):
                    prev[c] |= a
                    nxt[c] |= b
                    counts[c] += j - i + 1
                par = tuple(x.bit_count() % 2 for x in prev)
                if par not in (LEFT, CROSS):
                    continue
                complement = ((1 << h) - 1) ^ m
                v = complement
                # Previous occupancy intersects m in exactly the west stubs.
                while True:
                    by_parity[par].append(((v | l, *prev), (m, *nxt), tuple(counts)))
                    if not v:
                        break
                    v = (v - 1) & complement
    return by_parity


def trim(edges):
    """Remove sources and sinks. A walk loses at most one step per end per round."""
    while edges:
        keep = {i for i, _, _ in edges} & {j for _, j, _ in edges}
        reduced = [(i, j, c) for i, j, c in edges if i in keep and j in keep]
        if len(reduced) == len(edges):
            break
        edges = reduced
    return edges


def advance(h, pairs, west, m, east):
    """Splice the old matching and this column. Return None on closing a loop."""
    parent = list(range(2 * h))

    def find(i):
        while parent[i] != i:
            i = parent[i]
        return i

    for i, j in pairs:
        parent[i] = j
    for i, j in runs(m):
        # At a singleton the upper stub goes west and the lower one east.
        a = find(i if (west >> i) & 1 else h + i)
        b = find(j if j != i and (west >> j) & 1 else h + j)
        if a == b:
            return None
        parent[a] = b
    pending = {}
    result = []
    for i in range(h):
        if not east >> i & 1:
            continue
        root = find(h + i)
        if root in pending:
            result.append((pending.pop(root), i))
        else:
            pending[root] = i
    return tuple(result)


def graph(h, edges):
    base = defaultdict(list)
    for i, j, k in trim(edges):
        base[i].append((j, k))
    # Forget everything left of the regular interval. This only relaxes it.
    queue = deque((i, ()) for i in base)
    seen = set(queue)
    out = []
    while queue:
        i, p = queue.popleft()
        west = sum(i[1:])
        for j, k in base[i]:
            q = advance(h, p, west, j[0], sum(j[1:]))
            if q is None:
                continue
            out.append(((i, p), (j, q), k))
            if (j, q) not in seen:
                seen.add((j, q))
                queue.append((j, q))
    return trim(out)


def bound(edges, a, b, d, e, right):
    """Find and verify pi[j]-pi[i] >= weight - budget, in units of 1/(be)."""
    vertices = {i for i, _, _ in edges}
    assert vertices == {j for _, j, _ in edges}
    idx = {v: i for i, v in enumerate(sorted(vertices))}
    costs = []
    for i, j, (s, x, y) in edges:
        if right:
            x, y = y, x
        costs.append(
            (idx[i], idx[j], e * (b * s + a * x + (b - a) * y) - b * (d + right * e))
        )
    pi = [0] * len(vertices)
    for _ in range(len(vertices)):
        changed = False
        for i, j, c in costs:
            if pi[j] < pi[i] + c:
                pi[j] = pi[i] + c
                changed = True
        if not changed:
            break
    if any(pi[j] - pi[i] < c for i, j, c in costs):
        raise ArithmeticError("positive cycle")
    return max(pi, default=0)


def main():
    print("h parity vertices edges max_pi_left max_pi_right units")
    total = 0
    for h, (a, b, d, e) in TABLE.items():
        assert 0 < a < b and Fraction(2 * h + 1, 3) < 2 * Fraction(d, e)
        data = columns(h)
        for par in (LEFT, CROSS):
            edges = graph(h, data[par])
            hi = [bound(edges, a, b, d, e, r) for r in (0, 1)]
            print(
                h,
                "".join(map(str, par)),
                len({i for i, _, _ in edges}),
                len(edges),
                *hi,
                Fraction(1, b * e),
                flush=True,
            )
            total += len(edges)
    print(f"Checked {2 * total:,} inequalities.")


if __name__ == "__main__":
    main()
