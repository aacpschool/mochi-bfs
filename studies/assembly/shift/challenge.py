"""Print a frequent tile or substitute a board and replay the entire eight-root pack."""

import argparse
import os
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from tiles import ROOT, bfs, decode


def draw(data, i):
    if not data[i].endswith(" +"):
        return decode(data[i])
    a, b, l, r, z = map(int, data[i].split()[:-1])
    B, bl, cl, left = draw(data, a)
    C, br, cr, right = draw(data, b)
    s, t = bl + 2, br - z
    assert s + cl == t + cr
    start = {(1, -1), (2, 0)}
    cells = {(s + y, -x) for x, y in left - start}
    cells.update((t + y, x) for x, y in right - start)
    ends = {s + l + 1, t + r + 1}
    h = s - 2 * (l == -4)
    cells.update([(s + l + 1, -1), (h, -2), (t + r + 1, 1), (t - 2 * (r == -4), 2)])
    for x in range(1, max(s + l, t + r), 2):
        cells.add((x + 1, 0))
        if x not in ends:
            conflict = abs(x - h) == 1 and abs(x - (s + l + 2)) != 1
            cells.add((x, 1 if conflict else -1))
    return s + cl, B, C, cells


def positions(w, b, c):
    return [[(i, j) for j in range(1 - b, c) if (i + j) % 2 == 0] for i in range(1, w)]


def inspect_tile(node):
    top, roots, *data = (ROOT / "large.txt").read_text().splitlines()
    w, b, c, points = draw(data, node)
    dist = bfs(w, b, c, points)
    d = max(dist.values())
    f = sum(t == d for t in dist.values())
    count = Counter(map(int, roots.split()))
    for i in reversed(range(len(data))):
        if data[i].endswith(" +"):
            for j in map(int, data[i].split()[:2]):
                count[j] += count[i]
    return (w, b, c, d, f, count[node]), points, [top, roots], data


def replace(node, path):
    (w, b, c, d, f, n), _, header, data = inspect_tile(node)
    board = path.read_text().splitlines()
    expected = positions(w, b, c)
    if list(map(len, board)) != list(map(len, expected)) or set("".join(board)) - {"#", "."}:
        raise ValueError("Expected a #/. board with the same row lengths as the example")
    points = {p for row, line in zip(expected, board) for p, ch in zip(row, line) if ch == "#"}
    dist = bfs(w, b, c, points)
    assert max(dist.values()) == d, f"Need D={d}"
    g = sum(t == d for t in dist.values())
    print("node", node, "D", d, "F", g, "copies", n, "predicted gain", (g - f) * n, flush=True)
    bits = "".join(board).replace("#", "1").replace(".", "0")
    text = format(int(bits, 2), "x").zfill((len(bits) + 3) // 4)
    data[node] = f"{w} {b} {c} {text}"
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
        result = subprocess.run(
            [str(exe)],
            check=False,
            input="\n".join(header + data) + "\n",
            text=True,
            capture_output=True,
        )
        print(result.stdout, end="")
        if result.returncode:
            raise ValueError("Full replay failed. Check the entrance, contacts and final score.")
        assert f"total {35987766 + (g - f) * n} area 177008640\n" in result.stdout
        assert all(" D 9453 " in line for line in result.stdout.splitlines()[1:9])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("node", type=int, choices=[15, 25])
    parser.add_argument("--replace", type=Path)
    args = parser.parse_args()
    if args.replace:
        replace(args.node, args.replace)
    else:
        (w, b, c, *_), points, _, _ = inspect_tile(args.node)
        for row in positions(w, b, c):
            print("".join("#" if p in points else "." for p in row))
