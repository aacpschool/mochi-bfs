"""Check the two witnesses, compute the three maxima and replay both complete packs."""

import json
import os
import subprocess
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

from fringe import problem
from patch import ADD, HERE, REMOVE, SHIFT, bfs, boards, encode, inspect_tile, leaf


def run(exe, data):
    return subprocess.run(
        [str(exe)], text=True, input=data, stdout=subprocess.PIPE, check=True
    ).stdout


def examples():
    (w, b, c, d), old, new = boards()
    other = boards(True)[2]
    a, z = (36, -2), (38, -2)
    assert new ^ other == {a, z} and z in new
    x, y = (bfs(w, b, c, s) for s in (new, other))
    assert {p for p in x.keys() | y.keys() if x.get(p) != y.get(p)} == {a, z}
    assert x[z] == y[a] == 52
    common = new & other
    dist = bfs(w, b, c, common, connected=False)
    assert common - dist.keys() == {(37, -1)} and max(dist.values()) == d
    assert list(dist.values()).count(d) == 280
    both = bfs(w, b, c, new | other)
    assert max(both.values()) == d and list(both.values()).count(d) == 281
    page = (HERE / "twenty.html").read_text(encoding="utf-8")
    data = page.split('<script type="application/json" id="data">')[1].split("</script>")[0]
    raw, opened, closed = json.loads(data)
    assert raw == encode(w, b, c, old).split()[-1]
    assert set(map(tuple, opened)) == ADD and set(map(tuple, closed)) == REMOVE
    print("common 19 disconnected 1 upper 20 lower 20 both 21")


def check():
    examples()
    with tempfile.TemporaryDirectory() as tmp:
        sweep, replay = Path(tmp) / "sweep", Path(tmp) / "replay"
        for exe, src in [(sweep, HERE / "fringe.cpp"), (replay, SHIFT / "replay.cpp")]:
            subprocess.run(
                [os.environ.get("CXX", "c++"), "-std=c++17", "-O3", str(src), "-o", str(exe)],
                check=True,
            )
        for k in (7, 8, 9):
            result = run(sweep, f"{k} " + problem(k))
            final = "280 kept 280 edits 0 ways 1" if k == 7 else "281 kept 275 edits 20 ways 2"
            assert result.endswith(f"last {k} best {final}\n")
            print(result, end="", flush=True)

        info, _, header, rows = inspect_tile(25)
        rows[25] = leaf()
        old_pack = "\n".join(header + rows) + "\n"
        new_pack = (HERE / "pack.txt").read_text()
        for stage, data, n, d, total, area in [
            ("replace", old_pack, info[-1], 9453, 35987766 + info[-1], 177008640),
            ("repack", new_pack, 44774, 6753, 18215557, 89409760),
        ]:
            _, roots, *nodes = data.splitlines()
            mult = Counter(map(int, roots.split()))
            for i in reversed(range(len(nodes))):
                if nodes[i].endswith(" +"):
                    for j in map(int, nodes[i].split()[:2]):
                        mult[j] += mult[i]
            assert nodes.count(leaf()) == 1 and mult[nodes.index(leaf())] == n
            print(stage, "copies", n, flush=True)
            report = run(replay, data)
            assert report.count(f" D {d} F ") == 8
            value = Fraction(total, area)
            assert value > Fraction(407, 2000)
            assert report.endswith(f"total {total} area {area}\nlower {value}\n")
            print(report, end="", flush=True)


if __name__ == "__main__":
    check()
