"""Full-length binary decision diagrams on occupancy bits, one per grid cell."""

from functools import cache

from domains import CELLS


def compile_layers(initial, children):
    layers = [[(0, 0)] for _ in CELLS]
    names = [{} for _ in CELLS]

    @cache
    def rec(k, state):
        if k == len(CELLS):
            return 1
        row = tuple(0 if v is None else rec(k + 1, v) for v in children(k, state))
        assert any(row)
        if row not in names[k]:
            names[k][row] = len(layers[k])
            layers[k].append(row)
        return names[k][row]

    assert rec(0, initial) == 1
    rec.cache_clear()
    return layers


def build(fixed, parts):
    lookup = {
        p: (j, i) for j, (group, _) in enumerate(parts) for i, p in enumerate(group)
    }

    def children(k, state):
        p = CELLS[k]
        if p not in lookup:
            return (None, state) if p in fixed else (state, None)
        j, i = lookup[p]
        half = 1 << i
        split = (state[j] & ((1 << half) - 1), state[j] >> half)
        return tuple(state[:j] + (a,) + state[j + 1 :] if a else None for a in split)

    return compile_layers(tuple(f for _, f in parts), children)


def union(diagrams):
    def children(k, state):
        for letter in (0, 1):
            v = tuple(d[k][s][letter] for d, s in zip(diagrams, state))
            yield v if any(v) else None

    return compile_layers((1,) * len(diagrams), children)


def summary(a):
    # Count, minimum population, maximum population.
    values = [(0, len(a) + 1, -len(a)), (1, 0, 0)]
    for layer in reversed(a):
        new = [values[0]]
        for x, y in layer[1:]:
            u, lo, hi = values[x]
            v, s, t = values[y]
            new.append((u + v, min(lo, s + 1), max(hi, t + 1)))
        values = new
    return values[1]


def distance(a, b, far=False):
    """Minimum (or maximum) Hamming distance, pair count, and one witness."""

    @cache
    def visit(k, x, y):
        if k == len(CELLS):
            return 0, 1, None
        best = None
        for i, u in enumerate(a[k][x]):
            if not u:
                continue
            for j, v in enumerate(b[k][y]):
                if not v:
                    continue
                cost, n, _ = visit(k + 1, u, v)
                cost += int(i != j)
                if best is None or (cost > best if far else cost < best):
                    best, count, link = cost, n, (i, j, u, v)
                elif cost == best:
                    count += n
        return best, count, link

    score, n, _ = visit(0, 1, 1)
    p = set()
    q = set()
    x = y = 1
    for k, t in enumerate(CELLS):
        i, j, x, y = visit(k, x, y)[2]
        if i:
            p.add(t)
        if j:
            q.add(t)
    visit.cache_clear()
    assert len(p ^ q) == score
    return score, n, p, q


def geodesic(a):
    """For every distinct x,y prove that flipping some differing bit in x is legal."""

    @cache
    def search(k, x, y, different, flips):
        if k == len(a):
            return different and not flips
        for i, u in enumerate(a[k][x]):
            if not u:
                continue
            base = {a[k][node][i] for node in flips} - {0}
            for j, v in enumerate(a[k][y]):
                if not v:
                    continue
                next_flips = base if i == j else base | ({a[k][x][j]} - {0})
                # Equal residual languages certify a successful flip for
                # every accepted continuation of the original first board.
                if u in next_flips:
                    continue
                if search(k + 1, u, v, different or i != j, tuple(sorted(next_flips))):
                    return True
        return False

    assert not search(0, 1, 1, False, ())
    visits = search.cache_info().currsize
    search.cache_clear()
    return visits


def irreducible(a):
    """Count boards with no one-cell deletion staying in this language."""

    @cache
    def count(k, x, flips):
        if k == len(a):
            return int(not flips)
        total = 0
        for i, u in enumerate(a[k][x]):
            if not u:
                continue
            trial = {a[k][v][i] for v in flips}
            if i:
                trial.add(a[k][x][0])
            if u not in trial:
                total += count(k + 1, u, tuple(sorted(trial - {0})))
        return total

    result = count(0, 1, ())
    count.cache_clear()
    return result
