"""Exact checks of the monitored layer, allowing extra dead ends."""

from itertools import product
from random import Random

from prefix import vectors


def cases():
    rng = Random(147)
    corners = list(product((1, 2), repeat=2))
    faces = list(product((1, 2, 3), repeat=2))
    for i in range(24):
        k = 2 + (i % 4)
        A = list(faces)
        rng.shuffle(A)
        A = A[: 9 - i // 8]
        starts = set(rng.sample(corners, 1 + i % 2))
        rest = sorted(set(corners) - starts)
        watch = {p: (k - 1) * (1 if rng.randrange(2) else -1) for p in rest}
        # Use all variable corners, even when they cannot reach any goal.
        if any(
            not any(x - p in (0, 1) and y - q in (0, 1) for x, y in A) for p, q in rest
        ):
            A = list(faces)
        labels = {p: (1 << k) - 1 for p in rest}
        data = vectors(2, 2, starts, labels, set(A), watch, k)
        # Enumerate actual boards. Corner and face indices are in separate planes.
        allowed = [(0, p) for p in rest] + [(1, p) for p in A]
        adj = {(0, p): set() for p in corners}
        for p in A:
            adj[1, p] = set()
            for q in corners:
                if all(x - y in (0, 1) for x, y in zip(p, q)):
                    adj[1, p].add((0, q))
                    adj[0, q].add((1, p))
        best = (-1, 0, 0)
        target = {(0, p) for p, v in watch.items() if v > 0}
        size = 1 << len(allowed)
        for mask in range(size):
            active = {p for j, p in enumerate(allowed) if mask >> j & 1}
            remaining = active.copy()
            layer = {(0, p) for p in starts}
            for step in range(1, 2 * k):
                layer = set().union(*(adj[p] for p in layer)) & remaining
                remaining -= layer
                if step == 2:
                    diff = len(layer ^ target)
            best = max(best, (len(layer), diff, -sum(t == 0 for t, p in active)))
        yield data, A, (best[0], -best[2], best[1]), size
