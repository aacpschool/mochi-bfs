"""Rebuild the mixed boundary tables. Compare with direct BFS through size four."""

import os
import subprocess
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def neighbors(n):
    return [
        tuple(
            u
            for u in (i - n, i + n, i - 1, i + 1)
            if 0 <= u < n * n and abs(u % n - i % n) <= 1
        )
        for i in range(n * n)
    ]


def paths(adj, road):
    seen = set()
    for p in road:
        if p in seen:
            continue
        stack = [(p, -1)]
        while stack:
            v, parent = stack.pop()
            if v in seen:
                return False
            seen.add(v)
            nb = road.intersection(adj[v])
            if len(nb) > 2 or (len(adj[v]) == 4 and len(nb) < 2):
                return False
            stack.extend((t, v) for t in nb if t != parent)
    return True


def examples(data):
    it = iter(data.splitlines())
    for n in range(3, 9):
        adj = neighbors(n)
        for interior in (0, 1):
            h, mode, z, d, *calls = map(int, next(it).split())
            assert (n, interior) == (h, mode) and len(calls) == 4 and min(calls) > 0
            row = [int(x) for _ in range(n) for x in next(it).split()]
            assert len(row) == n * n and all(-2 <= v < n * n for v in row)
            road = {i for i, v in enumerate(row) if v == -2}
            assert paths(adj, road) and n * n - len(road) == d and row.count(0) == z
            assert not interior or any(len(adj[i]) == 4 for i in road)
            colors = set()
            for i, v in enumerate(row):
                if v < 0:
                    continue
                colors.add((i // n + i % n + v) % 2)
                nb = [row[t] for t in adj[i]]
                assert all(b == -1 or (b >= 0 and abs(b - v) == 1) for b in nb)
                assert len(nb) < 4 or v + 1 in nb
            assert len(colors) == 1
            yield (n, interior), F(z, d)
    assert not list(it)


def brute(n):
    # Independently enumerate every road subset, with maxima over all its submasks.
    m = n * n
    all_cells = (1 << m) - 1
    adj = neighbors(n)
    inner = sum(1 << i for i in range(m) if len(adj[i]) == 4)
    hood = [0] * (1 << m)
    road = [[0] * len(hood), [-1] * len(hood)]
    for p in range(1 << m):
        available = {i for i in range(m) if p >> i & 1}
        hood[p] = sum(1 << j for j in set().union(*(adj[i] for i in available)))
        if paths(adj, available):
            road[0][p] = len(available)
            if p & inner:
                road[1][p] = len(available)
        for i in available:
            for mode in range(2):
                road[mode][p] = max(road[mode][p], road[mode][p ^ (1 << i)])

    # Enumerate a late support and a nonempty set of zeros on one parity.
    # On the necessary increasing paths the labels must equal distance from these zeros.
    white = sum(1 << i for i in range(m) if (i // n + i % n) % 2 == 0)
    ans = [F(0), F(0)]
    trials = 0
    for cells in range(1, 1 << m):
        space = all_cells & ~(cells | hood[cells])
        for candidates in [cells & white, cells & ~white]:
            z = candidates
            while z:
                trials += 1
                level = z
                todo = cells ^ z
                while level:
                    higher = todo & hood[level]
                    if level & inner & ~hood[higher]:
                        break
                    level = higher
                    todo ^= higher
                if not level and not todo:
                    for mode in range(2):
                        p = road[mode][space]
                        if p >= 0:
                            ans[mode] = max(ans[mode], F(z.bit_count(), m - p))
                z = (z - 1) & candidates
    return ans, trials


def main():
    if not __debug__:
        raise SystemExit("Please enable assertions")
    with TemporaryDirectory() as tmp:
        exe = Path(tmp) / "board"
        subprocess.run(
            [
                os.environ.get("CXX", "c++"),
                "-std=c++17",
                "-O3",
                HERE / "board.cpp",
                "-o",
                exe,
            ],
            check=True,
        )
        data = subprocess.check_output([exe], text=True)
        assert data == (HERE / "boards.txt").read_text()
    table = dict(examples(data))
    for n in range(3, 9):
        a, b = table[n, 0], table[n, 1]
        print(n, a, b, flush=True)
        if n <= 4:
            vals, num = brute(n)
            assert vals == [a, b]
            print("support and target pairs", num)


if __name__ == "__main__":
    main()
