"""Verify the upper recurrence, all short boards and the repeated blocks."""

import json
import os
import shlex
import subprocess
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory

from lanes import HERE, PATHS, RULES, columns, endpoint, latest, period, recipe

if not __debug__:
    raise RuntimeError("Enable assertions")


def check_rule(h):
    p, g, w0, t, v, e = RULES[h]
    assert w0 >= t + 1 and t >= p
    assert sorted(w for a, w in PATHS if a == h) == list(range(1, w0 + p))
    n = 0
    for w in range(1, w0 + p):
        m, i, c = PATHS[h, w]
        assert m > n
        n = m
        endpoint(h, c, n)
        if w >= w0:
            assert 0 < i < i + p < w
            assert sum(c0.bit_count() for c0 in c[i : i + p]) == g
            for k in (1, 2, 5, 13):
                y = w + k * p
                assert recipe(h, y)[0] == m + k * g
                endpoint(h, columns(h, y), m + k * g)
    q, a, start = period(h)
    for w in range(start, w0 + 2 * p + 1):
        assert recipe(h, w + q)[0] == recipe(h, w)[0] + a
    if start > 1:
        assert recipe(h, start - 1 + q)[0] != recipe(h, start - 1)[0] + a
    print(
        h,
        v,
        e,
        t,
        p,
        g,
        w0,
        q,
        a,
        start,
        " ".join(str(recipe(h, w)[0]) for w in range(start, start + q)),
    )


def tiny(h, w):
    # Independent exhaustive enumeration of induced walks.
    adj = []
    for y in range(h):
        for x in range(w):
            adj.append(
                sum(
                    1 << (i + j * w)
                    for i, j in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                    if 0 <= i < w and 0 <= j < h
                )
            )

    def dfs(i, seen):
        z = adj[i] & ~seen
        forbidden = seen | adj[i]
        best = 0
        while z:
            u = z & -z
            z ^= u
            best = max(best, dfs(u.bit_length() - 1, forbidden))
        return best + 1

    return max(dfs(i, 1 << i) for i in range(w * h))


def run(cap):
    with TemporaryDirectory() as tmp:
        exe = Path(tmp) / "cycle"
        subprocess.run(
            [
                *shlex.split(os.environ.get("CXX", "c++")),
                "-std=c++17",
                "-O3",
                "-Wall",
                "-Wextra",
                "-pedantic-errors",
                str(HERE / "cycle.cpp"),
                "-o",
                str(exe),
            ],
            check=True,
        )
        output = subprocess.check_output([str(exe), str(cap)], text=True)
    lines = (HERE / "paths.txt").read_text().splitlines(keepends=True)
    pos = next(i for i, x in enumerate(lines) if x.startswith(f"end {cap} "))
    assert "".join(lines[: pos + 1]) == output
    if cap == max(RULES):
        assert pos == len(lines) - 1
    print("H states arcs t p g w0 step gain first initial-values")
    html = (HERE / "harp.html").read_text()
    cards = json.loads(
        html.split('<script type="application/json" id="cards">')[1].split("</script>")[
            0
        ]
    )
    for h in range(1, cap + 1):
        p, g, w0, *_ = RULES[h]
        q, a, b = period(h)
        table = []
        for w in range(1, w0 + p):
            n, i, c = PATHS[h, w]
            digits = (h + 3) // 4
            table.append([n, i, "".join(f"{m:0{digits}x}" for m in c)])
        assert cards[h - 1] == [q, a, b, p, g, w0, table]
    for h in range(1, cap + 1):
        check_rule(h)
    for h in range(1, cap + 1):
        for w in range(1, cap + 1):
            assert recipe(h, w)[0] == recipe(w, h)[0]
    for h in range(1, min(5, cap) + 1):
        for w in range(1, 7):
            assert tiny(h, w) == latest(h, w)
    print("Paths, periods, transposes and independent tiny instances OK")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument(
        "--height", type=int, default=max(RULES), choices=range(1, max(RULES) + 1)
    )
    run(p.parse_args().height)
