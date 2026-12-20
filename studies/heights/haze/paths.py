"""Two equally late exits from an interior start. Bit zero is at the top."""

from collections import deque
from fractions import Fraction

PERIODS = {
    6: [41, 45, 53, 21, 53, 45],
    7: [109, 37, 109, 91, 82, 91],
    10: [
        int(f"{m:010b}"[::-1], 2)
        for m in [879, 289, 879, 728, 695, 685, 699, 642, 699, 685, 695, 728]
    ],
}
LANES = {6: [6, 8, 8], 7: [8, 10, 8], 10: [14, 16, 42]}


def rows(mask):
    return [i for i in range(mask.bit_length()) if mask >> i & 1]


def cells(pattern):
    return {(x, y) for x, m in enumerate(pattern) for y in rows(m)}


def neighbors(p, points):
    x, y = p
    return {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)} & points


def lengths(pattern):
    cap = pattern[0] & pattern[-1]
    w = len(pattern)
    points = cells([cap, *pattern, cap])
    assert all(
        len(neighbors(p, points)) == (1 if p[0] in [0, w + 1] else 2) for p in points
    )
    seen = set()
    result = []
    for y in rows(cap):
        p = (0, y)
        seen.add(p)
        n = -1
        while nxt := neighbors(p, points) - seen:
            (p,) = nxt
            n += 1
            seen.add(p)
        assert p == (w + 1, y)
        result.append(n)
    assert seen == points
    return result


def body(h, n):
    period = PERIODS[h]
    ports = period[0] & period[-1]
    top, mid, low = rows(ports)
    assert top == 0 and mid >= 2 and low >= mid + 2
    bend = 1 | (1 << (low + 1)) - (1 << mid)
    cut = 1 | (1 << low)
    fork = (1 << (mid + 1)) - 1 | (1 << low)
    side = [ports] * 2 + period * n + [ports] * 2
    cols = [bend, *side, cut, cut, fork, *side, bend]
    return cols, (len(side), mid)


def bfs(points, source):
    queue = deque([source])
    dist = {source: 0}
    while queue:
        p = queue.popleft()
        for q in neighbors(p, points):
            if q not in dist:
                dist[q] = dist[p] + 1
                queue.append(q)
    return dist


def exits(points, source, left, right):
    assert source in points
    dist = bfs(points, source)
    assert len(dist) == len(points)
    assert sum(len(neighbors(p, points)) for p in points) == 2 * (len(points) - 1)
    assert {p for p in points if len(neighbors(p, points)) == 1} == {
        source,
        left,
        right,
    }
    return dist[left], dist[right]


def stats(h, n):
    cols, source = body(h, n)
    w = len(cols)
    return (w, *exits(cells(cols), source, (0, 0), (w - 1, 0)))


def check():
    from bounds import RATES

    print("h lane_lengths delta(width,L,R) initial(width,L,R) beta")
    for h, p in PERIODS.items():
        t, a, b = lengths(p)
        assert [t, a, b] == LANES[h]
        increase = 2 * (a + b) + t
        delta = (2 * len(p), increase, increase)
        init = stats(h, 0)
        for n in range(1, 31):
            assert stats(h, n) == tuple(u + n * v for u, v in zip(init, delta))
        rate = Fraction(increase, 2 * len(p))
        assert rate == RATES[h]
        print(h, [t, a, b], delta, init, rate)


if __name__ == "__main__":
    check()
