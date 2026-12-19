"""Verify the small boards, the local projection and the eight explicit roots."""

import os
import subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import gates
from gates import HERE, SHIFT, apply, bfs, decode, examples, leaves, measure, targets
from search import search


def sources():
    tiles = examples()
    old = (HERE.parent / "twenty/pack.txt").read_text().splitlines()
    original = tiles[281, 53]
    assert decode(old[2 + 7]) == original
    assert targets(original, 53) == targets(tiles[281, 55], 55)
    w, b, c, cells = tiles[281, 55]

    # Move the far edge from 32 to 30 and replace two parts.
    def patch(x, y):
        return (x <= 18 and y >= 3) or (x == 19 and y >= 17) or (x >= 21 and y >= 13)

    new = {p for p in cells if not patch(*p)}
    library = (HERE.parent.parent / "crest/library.txt").read_text().splitlines()
    for i, sign in [(2519, -1), (6, 1)]:
        for x, y in decode(library[i - 1])[3]:
            p = (20 + sign * x, 14 + y)
            if patch(*p):
                new.add(p)
    assert (w, b, c - 2, new) == tiles[272, 55]
    print("inputs twenty 7 crest 2519 6")

    # Independent controls when both paths are installed.
    goals = targets(original, 53)
    late = []
    for word in (2046, 2030, 1982, 1966):
        dist = bfs(w, b, c, apply(cells, word))
        later = {v for v in goals if dist[v] == 55}
        assert {dist[v] for v in goals} <= {53, 55}
        print(
            "mask",
            word,
            "original at 53",
            len(goals) - len(later),
            "at 55",
            len(later),
            "all at 53",
            Counter(dist.values())[53],
        )
        late.append(later)
    assert list(map(len, late)) == [0, 131, 150, 281]
    assert late[1] | late[2] == goals


def copies(data):
    header, ids, *nodes = data.splitlines()
    assert header == "11018 8132 330" and len(nodes) == 330
    depth = []
    for i, line in enumerate(nodes):
        if line.endswith(" +"):
            a, b = map(int, line.split()[:2])
            assert 0 <= a < i and 0 <= b < i and depth[a] == depth[b]
            depth.append(depth[a] + 1)
        else:
            depth.append(0)
    count = Counter(map(int, ids.split()))
    assert len(count) == 8 and {depth[i] for i in count} == {16}
    scores = Counter()
    for i in reversed(range(len(nodes))):
        assert count[i] > 0
        if depth[i]:
            for j in map(int, nodes[i].split()[:2]):
                count[j] += count[i]
        else:
            (_, _, _, d, _, _), f = measure(nodes[i])
            scores[f, d] += count[i]
    assert sum(scores.values()) == 8 * 2**16
    assert sum(k[0] * v for k, v in scores.items()) == 146067138
    chosen = [scores[k] for k in [(281, 53), (281, 55), (272, 55)]]
    assert chosen == [134471, 143712, 103685]
    print("leaves", len(leaves()), "copies", sum(scores.values()), "selected", *chosen)


def replay(data):
    with TemporaryDirectory() as temp:
        exe = Path(temp) / "replay"
        subprocess.run(
            [
                os.environ.get("CXX", "c++"),
                "-O3",
                "-std=c++17",
                str(SHIFT / "replay.cpp"),
                "-o",
                str(exe),
            ],
            check=True,
        )
        out = subprocess.run(
            [str(exe)], input=data, capture_output=True, text=True, check=True
        ).stdout
    assert out.count(" D 19079 ") == 8
    assert out.endswith("total 146067138 area 716787008\nlower 10433367/51199072\n")
    print("maple replay")
    print(out, end="")


if __name__ == "__main__":
    sources()
    gates.verify()
    data = (HERE / "pack.txt").read_text()
    copies(data)
    assert search(leaves()) == data
    replay(data)
