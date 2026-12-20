"""Independent small examples. Open/close every free corner AND every available face."""

from itertools import product
from random import Random


def cases():
    rng = Random(111)
    for cycle in range(6):
        for depth in (2, 3, 4, 5):
            # Four free corners and up to nine faces. All fixed sources start at time zero.
            w = h = 2
            border = set(product(range(4), repeat=2))
            free = set(product(range(1, 3), repeat=2))
            border -= free
            sources = set(rng.sample(sorted(border), 1 + cycle % 3))
            faces = list(product(range(1, 4), repeat=2))
            enabled = rng.sample(faces, 9 - cycle % 3)
            rng.shuffle(enabled)
            old = set(rng.sample(enabled, len(enabled) // 2))
            # Coordinates in the corner and face planes may coincide. Index the two planes separately.
            ids = {p: 1 << i for i, p in enumerate(sorted(free))}
            odd = {p: 1 << (i + len(free)) for i, p in enumerate(enabled)}
            start = 0
            adjacent = [0] * (len(free) + len(enabled))
            for (x, y), bit in odd.items():
                for p in product((x - 1, x), (y - 1, y)):
                    if p in sources:
                        start |= bit
                    if p not in free:
                        continue
                    adjacent[ids[p].bit_length() - 1] |= bit
                    adjacent[bit.bit_length() - 1] |= ids[p]

            # BFS by sets, without distances on corners as input and without any witness test.
            mask_old = sum(odd[p] for p in old)
            opt = (0, 0)
            size = 1 << len(adjacent)
            for mask in range(size):
                layer = start & mask
                unvisited = mask ^ layer
                for _ in range(2 * depth - 2):
                    nxt = 0
                    while layer:
                        last = layer & -layer
                        nxt |= adjacent[last.bit_length() - 1]
                        layer ^= last
                    layer = nxt & unvisited
                    unvisited ^= layer
                    if not layer:
                        break
                opt = max(opt, (layer.bit_count(), (layer & mask_old).bit_count()))
            dom = []
            for y in range(4):
                for x in range(4):
                    p = x, y
                    dom.append(
                        -depth if p in sources else (1 << depth) - 1 if p in free else 1
                    )
            kinds = [
                1 + int((x, y) in old) if (x, y) in odd else 0
                for y in range(1, 4)
                for x in range(1, 4)
            ]
            raw = [1, w, h, 0, len(free), len(old)] + dom + kinds
            yield " ".join(map(str, raw)) + "\n", enabled, opt, size
