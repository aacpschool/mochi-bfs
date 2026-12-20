"""Test optional sources, including open ports that arrive strictly later."""

from itertools import product
from random import Random

from problem import encode


def brute(corners, faces, ports, k):
    # Angles occupy the low bits. A second plane holds faces.
    n = len(corners)
    ids = {q: i for i, q in enumerate(corners)}
    adj = [0] * (n + len(faces))
    for j, (x, y) in enumerate(faces, n):
        for q in product((x - 1, x), (y - 1, y)):
            if q in ids:
                i = ids[q]
                adj[i] |= 1 << j
                adj[j] |= 1 << i
    best = (0, 0, 0)
    goals = sum(1 << (n + j) for j in range(0, len(faces), 2))
    blocked = sum(1 << (n + j) for j in range(1, len(faces), 2))
    count = 0
    source_bits = sum(1 << ids[p] for p in ports)
    for cells in range(1 << len(adj)):
        start = cells & source_bits
        cost = (cells & ((1 << n) - 1)).bit_count()
        # Any subset of the open ports can start at time zero, even the empty set.
        roots = start
        while True:
            count += 1
            layer = roots
            unseen = cells ^ layer
            hard = 0
            for t in range(2 * k - 1):
                if not layer:
                    break
                nxt = 0
                while layer:
                    bit = layer & -layer
                    nxt |= adj[bit.bit_length() - 1]
                    layer ^= bit
                # Every face touching a corner at least three steps
                # before the final distance is blocked, even if closed.
                if t % 2 == 0 and t <= 2 * k - 4:
                    hard |= nxt
                layer = nxt & unseen
                unseen ^= layer
            errors = (goals & ~layer).bit_count() + (blocked & ~hard).bit_count()
            best = max(best, (layer.bit_count(), errors, -cost))
            if not roots:
                break
            roots = (roots - 1) & start
    return (best[0], -best[2], best[1]), count


def cases():
    rng = Random(146)
    for i in range(24):
        w = 2 + i % 2
        h = 2
        corners = list(product(range(1, w + 1), range(1, h + 1)))
        full = list(product(range(1, w + 2), range(1, h + 2)))
        while True:
            faces = rng.sample(full, 9 - i // 8)
            if all(
                any(0 <= x - a <= 1 and 0 <= y - b <= 1 for x, y in faces)
                for a, b in corners
            ):
                break
        start = set(rng.sample(corners, 1 + (i // 2) % 3))
        k = 2 + i // 6
        expected, n = brute(corners, faces, start, k)
        # No reachability pruning in these tests.
        dom = {p: (1 << (k + int(p in start))) - 1 for p in corners}
        marks = {p: 2 + i % 2 for i, p in enumerate(faces)}
        yield encode(w, h, k, dom, faces, marks), faces, expected, n
