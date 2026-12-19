"""Place several pairs and a final unpaired child in a strip. Each span w uses w+1 columns."""

from pair import Pair, Pen, draw_pair


def layout(h, w, pairs, last):
    """Given (equal) sibling spans in order, determine positions by working backwards."""
    assert w % 2 == 0 and all(t > 0 and t % 2 == 0 for t in [*pairs, last])
    start = w - last - 2
    groups = []
    for t in reversed(pairs):
        end = start - 2
        gap = Pair.fit(h, w - end)
        pos = end - t - gap.width
        start = pos - t
        groups.append((pos, gap, t))
    return start, list(reversed(groups))


def fit(h, w, weights):
    """Use the largest even common multiple that fits fixed positive integer ratios."""
    assert len(weights) >= 2 and all(n >= 1 for n in weights)
    lower = 1
    upper = w // (2 * (2 * sum(weights[:-1]) + weights[-1]))
    if h < 15:
        return None
    k = (h - 15) // 6 * 6 + 3
    lower = max(lower, (7 * k + 31 + 2 * weights[-1] - 1) // (2 * weights[-1]))
    best = None
    while lower <= upper:
        mid = (lower + upper) // 2
        *pairs, last = [2 * mid * v for v in weights]
        slack, groups = layout(h, w, pairs, last)
        if slack >= 0:
            best = (last, groups)
            lower = mid + 1
        else:
            upper = mid - 1
    return best


def ports(p, w, pitch, drop):
    """A corner feeding any number of equally spaced ports."""
    count = w // pitch
    assert count and pitch >= 4 and pitch % 2 == 0
    assert drop >= 4 and drop % 2 == 0
    offset = w - count * pitch

    def center(left, q):
        return offset + left * pitch + (q - 1) * pitch // 2

    def branch(left, q, row, direction):
        x = center(left, q)
        if q == 1:
            p.line((x, row), (x, drop))
            yield p.shift(x, drop)
            return
        # With an odd number of leaves, a straight child must NOT own the center.
        a = (q + (direction == 1)) // 2
        for j, size, way in ((left, a, -1), (left + a, q - a, 1)):
            z = row + 2 * (way == -direction)
            if z > drop - 2:
                continue
            y = center(j, size)
            p.line((x, row), (x, z), (y, z))
            yield from branch(j, size, z, way)

    x = center(0, count)
    p.line((0, 0), (x, 0), (x, 2))
    yield from branch(0, count, 2, 0)


def build(height, span, levels, pitch=12, with_tiles=False, limit=None):
    """A finite sample. At the stopping depth feed either ports or 3x3 open tiles."""
    assert span % 2 == 0 and span >= pitch
    grid = [bytearray(span + 1) for _ in range(height)]
    root = Pen(grid)
    schedule = []
    gaps = 0

    def visit(p, w, h, depth):
        nonlocal gaps
        result = fit(h, w, levels[depth]) if depth < len(levels) else None
        if result is None:
            schedule.append((p, w))
            return
        last, groups = result
        tip = w - last - 2
        p.line((0, 0), (tip, 0), (tip, 2))
        visit(p.shift(tip, 2), last, h - 2, depth + 1)
        for pos, gap, t in groups:
            gaps += 1
            draw_pair(p.shift(pos, 0), gap)
            visit(p.shift(pos, 2, -1), t, h - 2, depth + 1)
            visit(p.shift(pos + gap.width, 2), t, h - 2, depth + 1)

    visit(root, span, height, 0)
    max_count = max(w // pitch for p, w in schedule)
    drop = max(4, 2 + 2 * (max_count - 1).bit_length()) if limit is None else limit
    targets = []
    for p, w in schedule:
        if p.y + drop + (2 if with_tiles else 0) >= height or w < pitch:
            raise ValueError("The sample needs more room at its leaves.")
        for port in ports(p, w, pitch, drop):
            if with_tiles:
                for i in range(3):
                    for j in range(3):
                        port.spot(i, j)
                    targets.append((port.x + port.sign * i, port.y + 2 - i))
            else:
                targets.append((port.x, port.y))
    return grid, targets, span - pitch + drop + (2 if with_tiles else 0), gaps
