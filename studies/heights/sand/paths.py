"""Check local wire patterns and connect any mixture of breakpoints in rows 5..13."""

from collections import Counter, deque
from fractions import Fraction as F
from math import lcm

from frontier import bands, corners, pairs
from patterns import PERIODS


def rows(m):
    return [y for y in range(m.bit_length()) if m >> y & 1]


def points(cols):
    return {(x, y) for x, m in enumerate(cols) for y in rows(m)}


def near(p, b):
    x, y = p
    return b & {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}


def check_period(h, k, period):
    m = period[0] & period[-1]
    assert max(period) < 1 << h and m & 1 and not (m & (m >> 1))
    n = len(period)
    b = points([m, *period, m])
    ends = {p for p in b if p[0] in (0, n + 1)}
    assert all(len(near(p, b)) == 2 - int(p in ends) for p in b)
    seen = set()
    links = {}
    for p in sorted(ends):
        if p in seen:
            continue
        q = p
        seen.add(q)
        count = -1
        while nxt := near(q, b) - seen:
            (q,) = nxt
            count += 1
            seen.add(q)
        assert q in ends and p != q
        links[p, q] = count
    assert seen == b
    t = links.pop(((0, 0), (n + 1, 0)))
    z = rows(m)[1:]
    assert len(z) in ((2, 4) if k[0] == "E" else (1, 3))
    if h >= 12 and k[0] == "O":
        a, c, d = z
        expected = {((0, a), (n + 1, d)), ((0, c), (0, d)), ((n + 1, a), (n + 1, c))}
    else:
        expected = {((0, y), (n + 1, y)) for y in z}
    assert set(links) == expected
    assert (F(sum(links.values()), n), F(t, n)) == bands(h)[k]


def vertical(a, b):
    return (2 << b) - (1 << a)


def adapter(ports, right):
    """Move outwards from a period boundary. Normalize ports to 0,2[,4]."""
    data = [ports, ports]
    active = rows(ports)

    def mask():
        return sum(1 << y for y in active)

    if len(active) >= 4:
        j = 1 + int(right)
        a, b = active[j : j + 2]
        data.append(mask() | vertical(a, b))
        del active[j : j + 2]
        data.extend([mask()] * 2)
    for i, y in enumerate(active):
        if 2 * i < y:
            data.append(mask() | vertical(2 * i, y))
            active[i] = 2 * i
            data.extend([mask()] * 2)
    assert mask() in (5, 21)
    return data


def piece(h, k, n):
    pat = PERIODS[h, k]
    cap = pat[0] & pat[-1]
    return adapter(cap, False)[::-1] + pat * n + adapter(cap, True)


def counts(h, amounts):
    """Use equal through lengths in the two halves, before the fixed adapters."""
    assert len(amounts) == len(pairs(h)) and all(n >= 0 for n in amounts)
    left, right = Counter(), Counter()
    estimate = [0, 0, 0]  # width, stem, arm
    for key, n in zip(pairs(h), amounts):
        if not n:
            continue
        a, b = key[:2], key[2:]
        w = len(PERIODS[h, a])
        v = len(PERIODS[h, b])
        (s, t), (u, l) = bands(h)[a], bands(h)[b]
        r = n * lcm(int(w * t), int(v * l))
        left[a] += int(r / (w * t))
        right[b] += int(r / (v * l))
        estimate[0] += r / t + r / l
        estimate[1] += s * r / t + u * r / l
        estimate[2] += r
    return left, right, estimate


def assembly(h, amounts):
    left, right, estimate = counts(h, amounts)
    assert left and right

    def parts(d, par):
        return [c for k in sorted(d) if k.startswith(par) for c in piece(h, k, d[k])]

    # Bottom at y=4. Fork at y=0 joins the middle strand at y=2.
    cols = [29] + parts(left, "E") + [23, 17, 17]
    odd = parts(right, "O")
    even = parts(right, "E")
    if odd:
        cols += [29] + odd
        if even:
            cols += [29, 17, 17]
    if even:
        start = (len(cols), 2)
        cols += even + [29]
    else:
        start = (len(cols) - 1, 2)
    return cols, start, estimate


def trial(h, amounts):
    cols, source, estimate = assembly(h, amounts)
    w = len(cols)
    b = points(cols)
    assert all(0 <= y < h for x, y in b)
    left, right = (0, 0), (w - 1, 0)
    deg = {p: len(near(p, b)) for p in b}
    assert {p for p in b if deg[p] == 1} == {source, left, right}
    (fork,) = [p for p in b if deg[p] >= 3]
    assert deg[fork] == 3
    d = {source: 0}
    todo = deque([source])
    while todo:
        p = todo.popleft()
        for q in near(p, b):
            if q not in d:
                d[q] = d[p] + 1
                todo.append(q)
    assert len(d) == len(b) == sum(deg.values()) // 2 + 1
    s = d[fork]
    assert len(b) == 1 + d[left] + d[right] - s
    x, y, r = estimate
    return w - x, s - y, d[left] - s - r, d[right] - s - r


def check():
    for (h, k), pat in PERIODS.items():
        check_period(h, k, pat)
    tests = 0
    for h in range(5, 14):
        m = len(pairs(h))
        for i, (x, y) in enumerate(corners(h)):
            _, _, (v, s, r) = counts(h, [int(i == j) for j in range(m)])
            assert (F(r, v), F(s + r, v)) == (x, y)
        for mask in range(1, 1 << m):
            ref = None
            for n in [1, 2, 3, 5, 8]:
                args = [(n + j) * (mask >> j & 1) for j in range(m)]
                diff = trial(h, args)
                if ref is not None:
                    assert diff == ref
                ref = diff
                tests += 1
    print(
        f"Verified {len(PERIODS)} periods and {tests} complete trees, including mixtures."
    )


if __name__ == "__main__":
    check()
