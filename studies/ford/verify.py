"""Check the entire loss curve. Use --examples to skip the large DP."""

from argparse import ArgumentParser
from itertools import product
import json

from examples import (
    EARLY,
    FACES,
    ROOT,
    ROOTS,
    ROWS,
    TRUNK,
    diagram,
    near,
    old_sites,
    unpack,
    witnesses,
    other_route,
)
from route import validate
from search import arms, search, task


def geometry():
    sites = {v for row in ROWS[1::2] for v in row if (v[0] > 2 or v[1] > 2) and v not in TRUNK}
    faces = {v for v in FACES if near(v).isdisjoint(TRUNK)}
    assert {v for v in faces if (16, 0) in near(v)} == {(17, 1)}
    sites.remove((16, 0))
    adj = {v: near(v) & sites for v in faces}
    assert {v for v in sites if v[1] == 0} == {(2 * x, 0) for x in range(9, 15)}

    # Enumerate all candidates for distance 19, and hence 20.
    step = {v for z in TRUNK - EARLY for v in near(z) if near(v).isdisjoint(EARLY)}
    starts = sites & set().union(*(near(v) for v in step))
    assert starts == ROOTS | arms(7) | arms(8)
    assert {v for v in faces if abs(v[1]) == 1} <= old_sites()
    groups = []
    for r in (7, 8):
        s = 15 - 2 * r
        z = (2 * r, 4 * s)
        assert near(z) & step == {(2 * r + i, 5 * s) for i in (-1, 1)}
        assert near(z) - step == {(2 * r + i, 3 * s) for i in (-1, 1)}
        for j in (-1, 1):
            middle = (2 * r + j, 5 * s)
            pair = [(2 * r + 2 * j, y * s) for y in (4, 6)]
            assert all(near(v) & step == {middle} for v in pair)
            assert (2 * r, 6 * s) in near(middle)
            block = [old_sites() & near(v) for v in pair]
            assert list(map(len, block)) == [2, 2]
            groups.append(block[0] | block[1])
        turn = (2 * r, 8 * s)
        assert near(turn) <= faces
        for f in near(turn):
            if abs(f[1]) == 7:
                assert adj[f] & ROOTS
            else:
                assert (2 * r, 10 * s) in adj[f] and not adj[f] & starts
    assert all(len(g) == 3 for g in groups) and len(set().union(*groups)) == 12

    def step2(corners):
        return set().union(*(a for a in adj.values() if a & corners))

    def reach(initial):
        out = {9: initial}
        for k in range(8, 0, -1):
            out[k] = step2(out[k + 1])
        return out

    forward = reach(starts)
    for x, k in product(range(9, 15), range(1, 10)):
        if (2 * x, 0) in forward[k]:
            assert k <= min(7, 9 - max(2, x - 9))

    # Cross-check each generated mask in physical coordinates. In the bare
    # run only this side is restricted. The other may have all four arms.
    back = {1: set().union(*(a for v, a in adj.items() if v not in old_sites()))}
    for k in range(2, 9):
        back[k] = step2(back[k - 1])
    for r in (7, 8):
        s = 15 - 2 * r
        assert {i for i, j in faces if j == s} == {2 * x - 1 for x in range(r + 2, 16)}
        bare = reach(starts - arms(r))
        for mode, low, c in product(("normal", "bare"), (0, 1), range(3)):
            shift = 0 if low else 8 - r
            text = task(r, low, c, mode).splitlines()
            n = int(text[0].split()[2])
            masks = dict(zip(product(range(1, 15), range(1, 10)), map(int, text[1].split())))
            area = {tuple(map(int, line.split())) for line in text[2 : 2 + n]}
            kinds = {
                (x, y): t for x, y, t in (map(int, line.split()) for line in text[3 + n :])
            }
            assert len(area) == n and tuple(map(int, text[2 + n].split())) == (
                int(mode == "bare"),
                len(kinds),
            )
            assert all(v == 1 for v in kinds.values())
            for (i, j), corners in adj.items():
                if j * s <= 0 or (i > 2 * r) != bool(low) or abs(j) == 1:
                    continue
                x, y = (i + 1) // 2 + shift, (abs(j) + 1) // 2
                if c == 2 and (x, y) == (r + shift + low, 4):
                    assert (x, y) not in area
                    continue
                assert (x, y) in area and ((x, y) in kinds) == ((i, j) in old_sites())
                for v in corners:
                    a, b = v[0] // 2 + shift, abs(v[1]) // 2
                    assert a in (x - 1, x) and b in (y - 1, y)
                    if v in ROOTS:
                        expected = 1 << 9
                    elif v == (2 * r, 8 * s):
                        expected = (256, 1, 254)[c]
                    elif c == 2 and v == (2 * r, 10 * s):
                        expected = 1
                    elif mode == "normal":
                        expected = 1 + sum(1 << k for k in forward if v in forward[k])
                    else:
                        expected = 1 + sum(
                            1 << k for k in bare if v in bare[k] and (k == 9 or v in back[k])
                        )
                        assert masks[a, b] < 512
                    assert masks[a, b] & expected == expected, (r, low, c, v, mode)
    assert validate(task) == {"A": 9, "B": 1}
    print("Verified the two cuts, old sites, arm costs, domains and 10 allowed path suffixes.")


def read():
    rows = (ROOT / "bounds.txt").read_text().splitlines()
    first, second, limits = [list(map(int, s.split())) for s in rows[:3]]
    assert len(limits) == 3
    return first, second, *limits, [tuple(map(int, s.split())) for s in rows[3:]]


def confirm(report, examples):
    plain, bend, left, right, neither, paths = report
    assert len(plain) == 69 and len(bend) == 70
    assert paths == [(32, 37, 2, 3, 4, 4, 101), (33, 36, 6, 5, 4, 3, 103)]
    assert all(b == sorted(b) for b in (plain, bend))
    assert len(examples) == 132
    for e, (m, d, code) in enumerate(examples):
        cap = max(n for curve in (plain, bend) for n, t in enumerate(curve) if t <= e)
        if e >= 128:
            cap = min(cap, max(left, right))
        if e >= 130:
            cap = min(cap, neither)
        assert cap == m, (e, cap, m)
    print("Seam bounds:", len(plain) - 1, len(bend) - 1)
    print("No optional arms on left, right, both:", left, right, neither)
    print("At M=69, the two splits, four labels and minimum losses:", paths)
    print("Matched all 132 losses and 25 extra route witnesses with four-neighbour BFS.")
    print("Max M:", *(m for m, d, code in examples))


def main():
    arg = ArgumentParser(description=__doc__)
    arg.add_argument(
        "--examples",
        action="store_true",
        help="check geometry, examples and stored bounds only",
    )
    arg.add_argument("--jobs", type=int, default=1, help="concurrent lower panels")
    args = arg.parse_args()
    assert args.jobs >= 1
    geometry()
    examples = witnesses()
    for e, name in ((39, "first"), (101, "high"), (127, "pure"), (131, "last")):
        assert (ROOT / (name + ".txt")).read_text() == diagram(unpack(examples[e][2]))
    page = (ROOT / "ford.html").read_text(encoding="utf-8")
    data = json.loads(
        page.split('<script type="application/json" id="data">')[1].split("</script>")[0]
    )
    assert data["curve"] == [list(x) for x in examples]
    assert data["back"] == other_route(examples)
    assert data["old"] == sorted(41 * i + j + 20 for i, j in old_sites())
    report = read()
    if not args.examples:
        calculated = search(args.jobs)
        assert calculated == report, (calculated, report)
    confirm(report, examples)


if __name__ == "__main__":
    main()
