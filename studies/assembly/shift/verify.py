"""Check the worked example, the provenance of each tree, and both full BFS runs."""

import json
import os
import subprocess
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

from challenge import draw, inspect_tile
from tiles import ROOT, comparison, library, measure


def inspect(rows, name):
    small = name == "small"
    header, root_line, *data = (ROOT / (name + ".txt")).read_text().splitlines()
    W, B, n = map(int, header.split())
    roots = list(map(int, root_line.split()))
    assert n == len(data) and len(roots) == 8 and min(roots) >= 0 and max(roots) < n
    state, depth, children = [], [], []
    for i, line in enumerate(data):
        if not line.endswith(" +"):
            (w, b, c, d, z, _), f = measure(line)
            children.append(())
            depth.append(0)
        else:
            x, y, l, r, z = map(int, line.split()[:-1])
            assert 0 <= x < i and 0 <= y < i and depth[x] == depth[y]
            b, u, v, a, f, p = state[x]
            c, j, k, e, g, q = state[y]
            s, t = u + 2, j - z
            assert p == -q and z in (-2, 0, 2)
            if small:
                assert s - t in (0, 2) and t >= 12
            w, d = s + v, s + l + a
            assert w == t + k and d == t + r + e
            f += g
            depth.append(depth[x] + 1)
            children.append((x, y))
        state.append((w, b, c, d, f, z))

    mult = Counter(roots)
    shifts, leaves = Counter(), Counter()
    for i in reversed(range(n)):
        assert mult[i] > 0
        if children[i]:
            shifts[state[i][-1]] += mult[i]
            for j in children[i]:
                mult[j] += mult[i]
        else:
            leaves[rows.index(data[i])] += mult[i]
    h = depth[roots[0]]
    D = state[roots[0]][3]
    for m, i in enumerate(roots):
        assert depth[i] == h and state[i][-1] == 0
        assert state[i][:4] == (W - 2 * (m & 1), B - (m & 2), B - 2 * (m >> 2), D)
    assert sum(leaves.values()) == 8 << h and shifts[-2] == shifts[2]
    if small:
        assert leaves == {2519: 728, 5: 1576, 2790: 1320, 7: 472}
        assert state[4] == (42, 30, 30, 55, 271, 0)
    else:
        assert len(leaves) == 21 and max(leaves) == 4372

    # Independent size and score accounting from the leaf frequencies.
    X = Y = F = 0
    for line_number, m in leaves.items():
        (w, b, c, *_), f = measure(rows[line_number])
        X += (w + 1) * m
        Y += ((b + c + 2) // 2) * m
        F += f * m
    assert F == sum(state[i][4] for i in roots)
    assert X * Y == (8 << h) * 8 * W * B
    value = Fraction(F, 8 * W * B)
    assert value == (Fraction(37563, 185152) if small else Fraction(5997961, 29501440))
    print(
        name,
        "height",
        h,
        "leaf types",
        len(leaves),
        "copies",
        sum(leaves.values()),
        "opposite pairs",
        shifts[2],
        flush=True,
    )
    return [(D, state[i][4]) for i in roots], value


def check():
    rows = library()
    example_board, _, _ = comparison(rows)
    _, _, *small = (ROOT / "small.txt").read_text().splitlines()
    assert draw(small, 4) == (42, 30, 30, example_board)
    assert inspect_tile(15)[0] == (42, 30, 30, 51, 271, 40090)
    assert inspect_tile(25)[0] == (42, 30, 32, 53, 280, 42848)
    page = (ROOT / "shift.html").read_text(encoding="utf-8")
    example = page.split('<script type="application/json" id="tiles">')[1].split("</script>")[0]
    assert json.loads(example) == [rows[i] for i in [625, 2519, 5]]
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "replay"
        subprocess.run(
            [
                os.environ.get("CXX", "c++"),
                "-O3",
                "-std=c++17",
                str(ROOT / "replay.cpp"),
                "-o",
                str(exe),
            ],
            check=True,
        )
        for name in ("small", "large"):
            targets, value = inspect(rows, name)
            with (ROOT / (name + ".txt")).open() as tree:
                result = subprocess.run(
                    [str(exe)], stdin=tree, check=True, capture_output=True, text=True
                )
            lines = result.stdout.splitlines()
            assert len(lines) == 11
            for line, (d, f) in zip(lines[1:9], targets):
                assert line.endswith(f" D {d} F {f}")
            assert lines[-1] == f"lower {value}"
            print(result.stdout, end="")
    print("All checks passed.")


if __name__ == "__main__":
    check()
