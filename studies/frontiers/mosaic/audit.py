"""Recount from raw optional-cell masks and parallel BFS, with no label choices."""

from math import prod

from domains import near


def islands(cells, fixed):
    free = set(cells) - fixed.keys()
    for p in list(free):
        times = [fixed[q] for q in near(p) if q in fixed]
        if times and max(times) - min(times) > 2:
            free.remove(p)
    need = {
        p
        for p, v in fixed.items()
        if v and not any(fixed.get(q) == v - 1 for q in near(p))
    }
    # A missing predecessor of a fixed cell couples all its free neighbors.
    while free:
        p = free.pop()
        todo = [p]
        demands = set()
        for u in todo:
            for q in near(u):
                if q in free:
                    todo.append(q)
                    free.remove(q)
                if q in need:
                    demands.add(q)
                    need.remove(q)
                    for t in near(q):
                        if t in free:
                            todo.append(t)
                            free.remove(t)
        yield todo, demands
    assert not need


def wave(points, need, fixed, d):
    # Each bit is a different raw mask of the island. No distance to guess.
    n = len(points)
    assert n <= 21
    all_cases = (1 << (1 << n)) - 1
    open_cells = {}
    for i, p in enumerate(points):
        step = 1 << i
        v = ((1 << step) - 1) << step
        for j in range(i + 1, n):
            v |= v << (1 << j)
        open_cells[p] = v
    valid = all_cases
    previous = {}
    pending = open_cells.copy()
    support = dict.fromkeys(need, 0)

    def done():
        out = valid
        for s in pending.values():
            out &= ~s
        for s in support.values():
            out &= s
        return out.bit_count()

    for t in range(1, d + n + 1):
        here = {}
        for p, remaining in pending.items():
            if not remaining:
                continue
            reached = 0
            for q in near(p):
                if fixed.get(q) == t - 1:
                    reached = remaining
                else:
                    reached |= previous.get(q, 0)
            reached &= remaining
            if not reached:
                continue
            pending[p] ^= reached
            here[p] = reached
            if t == d:
                valid &= ~reached
            for q in near(p):
                if q not in fixed:
                    continue
                if fixed[q] > t + 1:
                    valid &= ~reached
                if q in support and fixed[q] == t + 1:
                    support[q] |= reached
        previous = here
        if t == d:
            last = done()
        if t > d and not here:
            break
    return last, done()


def audit(cells, samples):
    totals = [[], []]
    tested = 0
    for z, fixed in samples:
        d = fixed[next(iter(z))]
        local = []
        for group, need in islands(cells, fixed):
            tested += 1 << len(group)
            local.append(wave(group, need, fixed, d))
        for i in range(2):
            totals[i].append(prod(pair[i] for pair in local))
    return totals, tested
