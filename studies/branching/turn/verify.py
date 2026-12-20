"""Check the finite inequalities, the physical wires and attached payloads."""

import os
import subprocess
import tempfile
from pathlib import Path

from wire import bfs, build, port_count, verify

HERE = Path(__file__).resolve().parent


def payloads(depth, turns, pitch):
    base, indices = build(depth, turns, pitch)
    drop = len(base) - 1
    # Three equal-distance terminals, with an empty separator on the right.
    seed = ["###..", "..#..", ".###.", "..#.."]
    assert pitch > len(seed[0])
    raw = [bytearray(int(c == "#") for c in line) for line in seed]
    template = bfs(raw)[0]
    width = len(base[0])
    grid = base[:-1] + [bytearray(width) for _ in seed]
    for index in indices:
        x = pitch * index
        for row, data in zip(grid[drop:], raw):
            row[x : x + len(data)] = data
    dist, edges, sites = bfs(grid)
    assert edges + 1 == sites
    offset = width - pitch + drop
    for index in indices:
        for k, d in enumerate(template):
            if d >= 0:
                i, j = divmod(k, len(seed[0]))
                assert dist[(i + drop) * width + index * pitch + j] == offset + d
    assert dist.count(max(dist)) == 3 * len(indices)
    return 3 * len(indices)


def report():
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "audit"
        subprocess.run(
            [
                os.environ.get("CXX", "c++"),
                "-std=c++17",
                "-O3",
                HERE / "audit.cpp",
                "-o",
                exe,
            ],
            check=True,
        )
        yield from subprocess.check_output([exe], text=True).splitlines()

    for pitch, stop in [(4, 12), (6, 9), (10, 7)]:
        tested = total = sites = 0
        for d in range(1, stop + 1):
            for r in range(d):
                _, _, size, ports = verify(d, r, pitch)
                tested += 1
                sites += size
                total += ports
        yield f"pitch {pitch} trees {tested} sites {sites} ports {total}"

    cases = [payloads(d, a, 8) for d in range(1, 10) for a in range(d)]
    yield f"with tiles {len(cases)} goals {sum(cases)}"
    for d, r in [(3, 1), (6, 2), (16, 10), (64, 42), (256, 154), (1024, 580)]:
        num = port_count(d, r)
        yield f"depth {d} turns {r} retained ppm {num * 1_000_000 // (1 << d)}"


def main():
    if not __debug__:
        raise SystemExit("Enable assertions.")
    data = "".join(row + "\n" for row in report())
    print(data, end="")
    assert (HERE / "report.txt").read_text() == data


if __name__ == "__main__":
    main()
