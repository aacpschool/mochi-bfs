"""Check the lower bound by BFS and replay the finite proof for all tree shapes."""

import argparse
from collections import Counter
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

if not __debug__:
    raise RuntimeError("Enable assertions")

# Study 076, exact. The new fraction is computed from tree.txt.
OLD = Fraction(1875540489953098994293643422263, 9248718647319666452716314411088)
HEIGHT = 352


def pct(r):
    with localcontext() as ctx:
        ctx.prec = 112
        return Decimal(100 * r.numerator) / r.denominator


# Independent geometry check adapted from 076 (summit).
def cart(i, j):
    assert not (i + j) % 2
    return (i + j) // 2, (i - j) // 2


def adjacent(p):
    x, y = p
    yield x, y + 1
    yield x + 1, y
    yield x, y - 1
    yield x - 1, y


def audit(W, B, C, P):
    assert min(W, B, C) >= 8 and W % 2 == B % 2 == C % 2 == 0
    assert all(0 < i < W and -B < j < C and (i + j) % 2 == 0 for i, j in P)
    assert {(i, j) for i, j in P if i <= 2 and j <= 2} == {(1, -1), (2, 0)}
    unvisited = {cart(*z) for z in P}
    now = {(0, 0)}
    profile = []
    while now:
        profile.append(len(now))
        now = {u for v in now for u in adjacent(v) if u in unvisited}
        unvisited -= now
    assert not unvisited and len(profile) % 2 == 0
    flags = (
        (1, 3) not in P,
        (3, -1) in P and P.isdisjoint([(3, -3), (3, 1), (4, 2)]),
        (3, 1 - B) not in P,
        (W - 1, 1 - B) not in P,
        (W - 1, C - 1) not in P,
    )
    return W, B, C, len(profile) - 1, profile[-1], flags


def decode(s):
    w, b, c, h = s.split()
    w, b, c = map(int, (w, b, c))
    p = set()
    n = int(h, 16)
    m = 0
    for i in range(w - 1, 0, -1):
        for j in range(c - 1, -b, -1):
            if (i + j) % 2:
                continue
            if n & 1:
                p.add((i, j))
            n >>= 1
            m += 1
    assert n == 0 and 4 * len(h) - m in range(4)
    return audit(w, b, c, p), p


def stem(s, t, l, r):
    # Build in Cartesian coordinates, checking every occupied edge.
    last = max(s + l, t + r)
    marks = {cart(i, 0): i for i in range(0, last + 1, 2)}
    for u, e, sign in [(s, l, -1), (t, r, 1)]:
        marks[cart(u + e + 1, sign)] = u + e + 1
        marks[cart(u - 2 if e == -4 else u, 2 * sign)] = u + e + 2
    for i in range(1, last, 2):
        if cart(i, -1) in marks or cart(i, 1) in marks:
            continue
        a, b = cart(i, -1), cart(i, 1)
        choose = a if all(marks.get(v, i + 1) in (i - 1, i + 1) for v in adjacent(a)) else b
        marks[choose] = i
    for z, d in marks.items():
        near = {marks[v] for v in adjacent(z) if v in marks}
        assert near <= {d - 1, d + 1} and (d == 0 or d - 1 in near)
    out = {(x + y, x - y) for x, y in marks if x or y}
    assert (3, -1) in out and (3, 1) not in out and (4, 2) not in out
    return out


def combine(A, B, l, r, points=None):
    w, b, c, d, f, alpha = A
    x, t, y, z, g, beta = B
    s = b + 2
    assert s - t in (0, 2) and t >= 12 and s + c == t + y
    assert s + l + d == t + r + z
    end = max(s + l, t + r)
    for u, k, flags in [(s, l, alpha), (t, r, beta)]:
        assert k in (0, -2, -4) and (k != -4 or flags[1])
        assert end <= u or end == u + 2 and flags[0]
    h = beta[2], alpha[2], alpha[3], alpha[4], beta[4]
    answer = (s + c, w, x, s + l + d, f + g, h)
    if points is None:
        stem(s - t + 12, 12, l, r)
        return answer, None
    board = stem(s, t, l, r)
    for u, sign, child in [(s, -1, points[0]), (t, 1, points[1])]:
        for i, j in child - {(1, -1), (2, 0)}:
            q = (u + j, sign * i)
            assert q not in board
            board.add(q)
    assert audit(s + c, w, x, board) == answer
    return answer, board


def library():
    data = {}
    for row in Path("library.txt").read_text().splitlines():
        assert row not in data
        data[row] = decode(row)
    assert len(data) == 4371
    return data


def check(seeds):
    top, *lines = Path("tree.txt").read_text().splitlines()
    count, K = map(int, top.split())
    headers, rows = lines[:count], lines[count:]
    assert count == 557 and len(rows) == K
    state, parents, level, boards = [], [], [], {}
    for j, row in enumerate(rows):
        if row.endswith(" +"):
            a, b, l, r = map(int, row.split()[:-1])
            assert 0 <= a < j and 0 <= b < j and level[a] == level[b]
            k = level[a] + 1
            children = (boards[a], boards[b]) if k <= 6 else None
            v, points = combine(state[a], state[b], l, r, children)
            parents.append((a, b))
        else:
            k = 0
            v, points = seeds[row]
            parents.append(())
        if points is not None:
            boards[j] = points
        state.append(v)
        level.append(k)
    # Count each occurrence, even when identical subtrees share one line.
    mul = Counter()
    records = []
    previous = OLD
    print("library", len(seeds), "used", level.count(0), "nodes", K, "drawn", len(boards))
    for i, header in enumerate(headers):
        k, W, B, *roots = map(int, header.split())
        assert len(roots) == 8 and min(roots) >= 0 and max(roots) < K and min(W, B) >= 12
        mul.update(roots)
        D = state[roots[0]][3]
        for m, j in enumerate(roots):
            assert level[j] == k
            assert state[j][:4] == (W - 2 * (m % 2), B - 2 * (m // 2 % 2), B - 2 * (m // 4), D)
        total = sum(state[j][4] for j in roots)
        ratio = Fraction(total, 8 * W * B)
        assert not records or W * B > records[-1][1] * records[-1][2]
        assert previous < ratio < Fraction(507, 2500)
        if i == 0 or i == count - 1:
            print("record", i + 1, "height", k, "W", W, "B", B, "D", D)
            print("total", total)
        previous = ratio
        records.append((k, W, B, total))
    for j in reversed(range(K)):
        assert mul[j] > 0
        for child in parents[j]:
            mul[child] += mul[j]
    assert sum(mul[j] for j in range(K) if level[j] == 0) == sum(8 << k for k, *_ in records)
    assert {k for k, *_ in records} == set(range(97, HEIGHT + 1))
    k, w, b, f = records[0]
    assert f - 8 * w * b * OLD == 4
    print("lower", ratio)
    print("percent", pct(ratio))
    print("gain (percentage points)", pct(ratio - OLD))
    return records, ratio


def check_chart(records):
    """The offline chart stores exact differences from the preceding pack."""
    import json

    old_h, old_w, old_b, old_n = (
        96,
        5762706512018780,
        4012315492742174,
        37510809799061979885872868445260,
    )
    assert Fraction(old_n, 8 * old_w * old_b) == OLD
    steps = []
    for k, w, b, n in records:
        assert k - old_h in (0, 1)
        x, y = (2 * old_b, old_w) if k != old_h else (old_w, old_b)
        steps.append([k - old_h, w - x, b - y, n - old_n * w * b // (old_w * old_b)])
        old_h, old_w, old_b, old_n = k, w, b, n
    raw = (
        Path("crest.html")
        .read_text(encoding="utf-8")
        .split('<script id="changes" type="application/json">')[1]
    )
    assert json.loads(raw.split("</script>")[0]) == steps


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lower", action="store_true", help="only check the physical construction"
    )
    args = parser.parse_args()
    seeds = library()
    records, ratio = check(seeds)
    check_chart(records)
    if not args.lower:
        from upper import bound

        upper = bound([v for v, _ in seeds.values()], records, OLD)
        assert upper == ratio + Fraction(1, 10**108)
        a, b = int(ratio * 10**107), int(upper * 10**107)
        assert a == b
        print("family upper", upper)
        print("percent", pct(upper))
        print("common digits", f"{a // 10**105}.{a % 10**105:0105d}%")
    print("All checks passed.")
