"""Check the exact optima for 68 new sites and the 99-point fork."""

import json
import lzma
import sys
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory

from examples import ENDS, ROOT, check

sys.path.append(str(ROOT.parent / "pier"))
from geometry import geometry
from middle import face, fork, roles, seam_goals, unpack
from right import build, run, search
from search import compute

# Keys are (presence of the upper extra arm, last right seam label).
# Values are the old-site bounds away from the seam for >=36 and >=37 new.
BOUNDS = {(0, 0): (11, -1), (0, 1): (12, -1), (1, 0): (15, 9), (1, 1): (16, 10)}


def rows(text):
    return sorted(tuple(map(int, line.split())) for line in text.splitlines())


def tables(folder, full, jobs):
    edges = lzma.decompress((ROOT / "edges.txt.xz").read_bytes()).decode()
    left = (ROOT / "count.txt").read_text()
    a, b = rows(edges), rows(left)
    assert len(a) == len({r[:3] for r in a}) == 6741
    assert len(b) == len({r[:3] for r in b}) == 801
    for side, c, key, *scores in a:
        assert side in (0, 1) and 0 <= c < 3 and key >= 0 and len(scores) == 4
        assert (
            scores == sorted(scores, reverse=True)
            and scores[0] >= 0
            and scores[-1] >= -1
        )
        if side:
            assert key & 63
    assert all(m == 32 and c == 1 and k >= 0 and v >= 0 for m, c, k, v in b)
    if full:
        compute(folder, jobs, merge_right=False)
        assert rows(run(folder, "filter", "extract")) == a
        compute(folder, jobs, True)
        assert rows(run(folder, "filter", "left")) == b
    print(
        "Verified summaries." if full else "Reading stored summaries from 094 and pier."
    )
    return edges + left


def join(folder, data):
    both = rows(run(folder, "filter", "both", data=data))
    counted = rows(run(folder, "filter", "count", data=data))
    assert len(both) == 9 and len(counted) == 7
    print("Pairs at O+d >=35:", len(both))
    for c, r, n, l, k, w, u, g, v, h in both + counted:
        assert (c, r, n) == (1, 1, 32)
        m = tuple(w >> (3 * i) & 7 for i in range(6))
        assert m[:3] == (3, 4, 4) and m[3] <= 6 and m[4] <= 5 and m[5] <= 4
        a, gg = roles(l, False, m)
        b, hh = roles(k, True, m)
        assert (a | b, gg, hh) == (4095, g, h)
        y = unpack(k, True)[0]
        assert y[:6] == [2, 0, 0, 0, 2, 0] and y[-1] in (0, 1)
        # The y=1 faces give each 2 its predecessor but no private successor.
        line = [0, *m, 0]
        for j in [0, 4]:
            pairs = [
                face(*y[t : t + 2], *line[t : t + 2])
                for t in range(max(0, j - 1), j + 1)
            ]
            assert any(up == 2 for up, _, _ in pairs)
            assert all(down != 2 for _, down, _ in pairs)
        fork(m, l, k)
    assert max(u + g for *_, u, g, v, h in both) == 17
    assert max(v + h for *_, u, g, v, h in both) == 20
    print("Pairs at O+d_R >=33:", len(counted))
    assert max(u + g for *_, u, g, v, h in counted) == 14
    return counted


def resolve(counted, bounds):
    winners = []
    maxima = {}
    for c, r, n, l, k, w, u, g, v, h in counted:
        m = tuple(w >> (3 * i) & 7 for i in range(6))
        z = unpack(k, True)[0][-1]
        for arm in range(2):
            right = bounds[arm, z][0] + h
            maxima[arm, z] = max(maxima.get((arm, z), -1), right)
            assert u + g + right <= 31
            if u + g + right == 31:
                assert arm == 1 and (u + g, right) == (14, 17)
                assert seam_goals(m, l, False) == {29}
                assert seam_goals(m, k, True) == ({27, 29} if m[-2] == 0 else {29})
                winners.append(m[3:])
    assert maxima == {(z, t): 13 + 4 * z for z in range(2) for t in range(2)}
    assert sorted(winners) == sorted(ENDS)
    print("Right maxima with and without (12,6): 17, 13.")
    print(
        "At M=68: O<=31, F<=99. Equality: 14+17 old, 32+36 new, ends", sorted(winners)
    )


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--quick", action="store_true", help="use all stored DP bounds")
    mode.add_argument(
        "--full", action="store_true", help="also rebuild the 094 and pier excerpts"
    )
    parser.add_argument("--jobs", type=int, default=1, help="parallel jobs for --full")
    args = parser.parse_args()
    assert args.jobs > 0
    geometry()
    data = check()
    html = (ROOT / "dusk.html").read_text(encoding="utf-8")
    assert data == json.loads(
        html.split('<script id="data" type="application/json">')[1].split("</script>")[
            0
        ]
    )
    with TemporaryDirectory() as name:
        folder = Path(name)
        build(folder, "filter")
        counted = join(folder, tables(folder, args.full, args.jobs))
        if args.quick:
            print("Reading four stored right bounds.")
        else:
            assert search(folder) == BOUNDS
        resolve(counted, BOUNDS)


if __name__ == "__main__":
    main()
