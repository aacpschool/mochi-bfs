"""Independent counts on integer trees, and the two-box example."""

from itertools import product
from pathlib import Path
from random import Random

DIR = Path(__file__).parent
D = 100000000
GAIN = 97002000


def cells(n):
    return product(range(n), repeat=2)


def weight(n, seq):
    assert len(seq) == (n + 1) // 2 * ((n + 1) // 2 + 1) // 2

    def get(x, y):
        a, b = sorted((min(x, n - 1 - x), min(y, n - 1 - y)))
        return seq[b * (b + 1) // 2 + a]

    return [get(x, y) for y, x in cells(n)]


def inputs():
    body = (DIR / "prefix.txt").read_text().strip()
    page = (DIR / "chime.html").read_text()
    assert page.count(body) == 1
    data = iter(body.splitlines())
    b, w = {}, {}
    for n in [9, 12]:
        i, b[n], *seq = map(int, next(data).split())
        assert i == n
        w[n] = weight(n, seq)
    assert int(next(data)) == 105
    pay = [[0] * 81] + [list(map(int, line.split())) for line in data]
    assert len(pay) == 106
    with (DIR.parent.parent / "nested" / "scores.txt").open() as f:
        assert int(next(f)) == 256
        for k in range(1, 16):
            assert next(f).split() == ["1", str(k)]
            seq = [
                int(t) * D // 100000000019
                for _ in range((k + 1) // 2)
                for t in next(f).split()
            ]
        w[15] = weight(15, seq)
        b[15] = 0
    return b, w, pay


def trial(b, w):
    rng = Random(120)
    total = 0
    gap = [10**15] * 3
    for j in range(1200):
        # A leaf picks a parent at every stage. Joining existing paths
        # changes the sharing but never separates two paths again.
        leaves = rng.sample(list(cells(15)), rng.randint(1, 225))
        parent = {}
        score = {k: 0 for k in w}
        count = [0] * 16
        for x, y in leaves:
            u, v = x, y
            for k in range(1, 15):
                if k in w:
                    score[k] += w[k][x - u + k * (y - v)]
                key = k, u, v
                if key not in parent:
                    count[k] += 1
                    choices = [
                        (a, c)
                        for a in (u - 1, u)
                        for c in (v - 1, v)
                        if 0 <= a < 15 - k and 0 <= c < 15 - k
                    ]
                    if j % 2:
                        join = [p for p in choices if (k + 1, *p) in parent]
                        if join:
                            choices = join
                    parent[key] = rng.choice(choices)
                u, v = parent[key]
            assert u == v == 0
            score[15] += w[15][x + 15 * y]
        count[15] = 1
        assert count[1] == len(leaves)
        total += count[1]
        for k in w:
            score[k] += b[k] * count[k]
        margin = [D * sum(count[2:9]) + score[9] - GAIN * len(leaves)]
        for k in (9, 12):
            margin.append(D * sum(count[k : k + 3]) + score[k + 3] - score[k])
        assert min(margin) >= 0
        gap = [min(a, c) for a, c in zip(gap, margin)]
    print("sample trees 1200 leaves", total, "minimum margins", *gap)


def descendants(n):
    # Enumerate the unions by adding one parent at a time.
    result = [0]
    for y, x in cells(n):
        box = sum(1 << ((y + i) * (n + 1) + x + j) for i, j in cells(2))
        result.extend([z | box for z in result])
    return result


def pair(b, w, pay):
    # From 5 to 3 there are only 16 possible sets of 4-boxes.
    via4 = descendants(2)
    c3 = [
        z.bit_count() + min(u.bit_count() for u, d in enumerate(via4) if z & d == z)
        for z in range(512)
    ]
    via3 = descendants(3)
    cost = [100] * 65536
    for d, t in zip(via3, c3):
        a = d
        while True:
            cost[a] = min(cost[a], 1 + t + a.bit_count())
            if not a:
                break
            a = (a - 1) & d
    below = descendants(4)
    for trial_id, expected in [(0, 510695752), (41, 349931789)]:
        first = set()
        p = pay[trial_id]
        profit = []
        for o in [0, 1]:
            cells5 = [(o + y) * 9 + o + x for y, x in cells(5)]
            first.update(cells5)
            amount = [GAIN - w[9][i] - p[i] for i in cells5]
            v = max(
                sum(z for j, z in enumerate(amount) if d >> j & 1) - c * D
                for c, d in zip(cost, below)
            )
            profit.append(v)
        carry = sum(p[i] for i in first)
        answer = carry + sum(profit)
        assert len(first) == 34 and answer == expected
        print(
            "price",
            trial_id,
            "once",
            carry,
            "local",
            *profit,
            "margin",
            b[9] + 3 * D - answer,
        )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    b, w, pay = inputs()
    pair(b, w, pay)
    trial(b, w)
