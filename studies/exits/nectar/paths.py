"""Unbounded path lengths. All goals are prescribed, other goals still allowed."""

from grid import FIRST, START, near


def bits(mask):
    while mask:
        b = mask & -mask
        yield b
        mask -= b


def entries(c, goals):
    # A goal on row 1 is either excluded, reached first, or above this limit.
    # The two row-3 neighbors of the second cell would be reached in three steps.
    return [
        h
        for h in range(-28, c, 2)
        if not any(
            (i == 1 and j <= h + 2) or (i == 3 and abs(j - h) == 1) for i, j in goals
        )
    ]


def routes(g, goals):
    assert goals <= g.faces and any(i == 41 for i, j in goals)
    assert entries(g.c, goals) == [0]
    n = len(g.cells)
    through = [0] * n
    final = [0] * n
    left = [0] * n
    right = [0] * n
    close = {g.index[v] for z in goals for v in g.touch[z]}
    first = g.index[START]
    assert first not in close
    count = 0

    def visit(u, used, level, missing_a, missing_b):
        nonlocal count
        count += 1
        through[u] |= level
        following = level << 2
        for v, bit, x, y, a, b in g.steps[u]:
            if used & bit:
                continue
            # Every old step still needs at least one of its bridges.
            ma = missing_a | left[v]
            mb = missing_b | right[v]
            if ma & mb:
                continue
            if used & a:
                ma |= level
            if used & b:
                mb |= level
            if ma & mb:
                continue
            final[v] |= following
            if v in close:
                continue
            for w in x:
                left[w] |= level
            for w in y:
                right[w] |= level
            visit(v, used | bit, following, ma, mb)
            for w in x:
                left[w] ^= level
            for w in y:
                right[w] ^= level

    visit(first, 1 << first, 4, 0, 0)
    common = -1
    for z in goals:
        allowed = 0
        for p in g.touch[z]:
            allowed |= final[g.index[p]]
        common &= allowed
    assert common > 0
    for end in bits(common):
        d = end.bit_length()
        # A wall is the low bit. Every other bit is the actual step number.
        domain = [1] * n
        for p in g.angles:
            j = g.index[p]
            domain[j] |= (through[j] & (end - 1)) | (final[j] & end)
        domain[first] = 4
        domain[g.index[FIRST]] = 2
        for f in g.faces:
            i = g.index[f]
            for p in g.touch[f]:
                domain[i] |= (domain[g.index[p]] & ~1) << 1
            if f in goals:
                assert domain[i] >> d
                domain[i] = 1 << d
        yield d, domain, count


def extend(g, goals, d, truncated):
    # The first extra cell touches a goal. No later one can touch any goal.
    eligible = {
        p
        for j, p in enumerate(g.cells)
        if truncated[j] & 1
        and all(truncated[u] & 1 or g.cells[u] in goals for u in g.nb[j])
    }
    first = eligible & set().union(*(g.touch[f] for f in goals))
    out = truncated[:]

    def walk(p, used, t):
        out[g.index[p]] |= 1 << t
        for q in near(p) & eligible - first - used:
            walk(q, used | {q}, t + 1)

    for p in first:
        walk(p, {p}, d + 1)
    return out
