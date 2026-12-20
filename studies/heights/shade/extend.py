"""Glue high-scoring squares, requiring a way back from every capped corner."""


def symmetries(g):
    for _ in range(2):
        yield g
        yield g[::-1]
        yield tuple(row[::-1] for row in g)
        yield tuple(row[::-1] for row in g[::-1])
        g = tuple(bytes(col) for col in zip(*g))


def read(path):
    states = set()
    for line in path.read_text().splitlines():
        s, value = line.split()
        assert len(s) == 16 and -22000 < int(value) <= 0
        g = tuple(bytes(map(int, s[j : j + 4])) for j in range(0, 16, 4))
        states.update(symmetries(g))
    return states


def escapes(g):
    n = len(g)
    high = {(y, x) for y, line in enumerate(g) for x, v in enumerate(line) if v == 5}
    reached = {(y, x) for y, x in high if min(y, x) == 0 or max(y, x) == n - 1}
    queue = list(reached)
    for y, x in queue:
        for i in (y - 1, y):
            for j in (x - 1, x):
                if not (0 <= i < n - 1 and 0 <= j < n - 1):
                    continue
                corners = {(i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)}
                if all(g[a][b] in (0, 5) for a, b in corners):
                    fresh = (corners & high) - reached
                    queue.extend(fresh)
                    reached.update(fresh)
    return reached == high


def left(g):
    return tuple(row[:-1] for row in g)


def right(g):
    return tuple(row[1:] for row in g)


def trim(states):
    """One simultaneous round, requiring a neighbor in every direction."""
    h = {left(g) for g in states} & {right(g) for g in states}
    v = {g[:-1] for g in states} & {g[1:] for g in states}
    return {
        g
        for g in states
        if left(g) in h and right(g) in h and g[:-1] in v and g[1:] in v
    }


def grow(states):
    """Horizontal joins, then vertical joins. No filtering during either join."""
    lookup = {}
    for g in states:
        lookup.setdefault(left(g), []).append(g)
    strips = {}
    for g in states:
        for h in lookup.get(right(g), []):
            a = tuple(x + y[-1:] for x, y in zip(g, h))
            strips.setdefault(a[:-1], []).append(a)
    return {
        a + (b[-1],)
        for options in strips.values()
        for a in options
        for b in strips.get(a[1:], [])
    }


def centre(g):
    i = (len(g) - 2) // 2
    return max(g[i][i : i + 2] + g[i + 1][i : i + 2]) == 1


def prove(path):
    states = read(path)
    radius = 0
    print("side input escape left virtual")
    for n in range(4, 13):
        if n > 4:
            states = grow(states)
        before = len(states)
        states = {g for g in states if escapes(g)}
        passing = len(states)
        if 5 <= n <= 11:
            states = trim(states)
            radius += 1
        print(n, before, passing, len(states), sum(map(centre, states)))
    assert states and not any(map(centre, states))
    offsets = {
        (i + a, j + b)
        for i in range(9)
        for j in range(9)
        for a in range(-radius, radius + 1)
        for b in range(-radius, radius + 1)
        if abs(a) + abs(b) <= radius
    }
    print("radius", radius, "cover", len(offsets))
    assert len(offsets) == 417
    return len(offsets)
