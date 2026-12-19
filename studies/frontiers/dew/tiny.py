"""Small board test using just the original grid, independent of the scan."""

from collections import defaultdict

from boards import START, frame, maps, near, validate


def brute(w, h, b, goal):
    cells = [(0, 0), (1, -1), (2, 0)] + sorted(frame(w, h, b) - START)
    adj = {
        1 << i: sum(1 << j for j, q in enumerate(cells) if q in near(p))
        for i, p in enumerate(cells)
    }

    def bits(mask):
        while mask:
            v = mask & -mask
            yield v
            mask -= v

    def neighbors(mask):
        out = 0
        while mask:
            v = mask & -mask
            out |= adj[v]
            mask -= v
        return out

    size = 1 << (len(cells) - 3)
    peak = 0
    best = defaultdict(set)
    direct = set()
    for n in range(size):
        board = (n << 3) | 7
        layers = [1]
        left = board - 1
        while layer := neighbors(layers[-1]) & left:
            layers.append(layer)
            left ^= layer
        d = len(layers) - 1
        if d >= 4:
            peak = max(peak, max(x.bit_count() for x in layers[4::2]))
        if left or d < 7 or not d % 2 or layers[-1].bit_count() < goal:
            continue
        score = layers[-1].bit_count()
        if not best[d] or next(iter(best[d])).bit_count() < score:
            best[d] = {layers[-1]}
        elif next(iter(best[d])).bit_count() == score:
            best[d].add(layers[-1])
        # All vertices lie on shortest paths to this layer. Each even cell
        # after the start has a child with no other possible parent.
        if any(mask & ~neighbors(layers[j + 1]) for j, mask in enumerate(layers[:-1])):
            continue
        if any(
            not any(adj[q] & layers[j] == p for q in bits(adj[p] & layers[j + 1]))
            for j in range(2, d, 2)
            for p in bits(layers[j])
        ):
            continue
        direct.add(
            (
                d,
                frozenset(
                    (cells[p.bit_length() - 1], (d + 1 - j) // 2)
                    for j in range(2, d, 2)
                    for p in bits(layers[j])
                ),
            )
        )
    return size, peak, best, direct, cells


def check(run):
    total = cases = 0
    for w, h in [(3, 3), (3, 4), (4, 3), (3, 5)]:
        bound = int(run(w, h, 0, 1)[0].splitlines()[1].split()[1])
        for b in range(1, h):
            size, peak, best, direct, cells = brute(w, h, b, 1)
            total += size
            cases += 1
            assert bound >= peak
            for goal in (1, 3):
                _, source = run(w, h, b, goal)
                found = set()
                hits = defaultdict(set)
                for info, labels in maps(source):
                    _, z = validate(info, labels)
                    d = 2 * info[3] + 1
                    assert len(z) >= goal
                    found.add((d, frozenset(labels.items())))
                    if len(z) == next(iter(best[d])).bit_count():
                        hits[d].add(sum(1 << cells.index(p) for p in z))
                assert hits == {
                    d: s for d, s in best.items() if next(iter(s)).bit_count() >= goal
                }
                if goal == 1:
                    assert found == direct
    print(f"tiny: {cases} frames, {total:,} raw boards, both parities OK")
