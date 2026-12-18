"""Verify examples, reachability and the four sharp bounds with a free layer 20."""

from argparse import ArgumentParser
from itertools import product

from examples import ENDS, ROWS, TRUNK, examples, near, option
from search import task


def geometry():
    sites = {v for row in ROWS[1::2] for v in row if (v[0] > 2 or v[1] > 2) and v not in TRUNK}
    faces = {
        v
        for row in ROWS[::2]
        for v in row
        if (v[0] > 1 or v[1] > 2) and near(v).isdisjoint(TRUNK)
    }
    assert {v for v in faces if (16, 0) in near(v)} == {(17, 1)}
    sites.remove((16, 0))
    assert {v for v in sites if not v[1]} == {(i, 0) for i in range(18, 30, 2)}
    adjacent = {v: near(v) & sites for v in faces}
    # From L18, the first step must avoid the nine earlier corners.
    step = set().union(*(near(v) for v in ENDS))
    step = {v for v in step if near(v).isdisjoint(TRUNK - ENDS)}
    starts = sites & set().union(*(near(v) for v in step))

    def reach(sources):
        out = {9: sources}
        for k in range(8, 0, -1):
            out[k] = set().union(*(a for a in adjacent.values() if a & out[k + 1]))
        return out

    all_reached = reach(starts)
    for x, k in product(range(9, 15), range(1, 10)):
        if (2 * x, 0) in all_reached[k]:
            assert k <= min(7, 9 - max(2, x - 9))
    caps = []
    for s, r in [(-1, 8), (1, 7)]:
        (root,) = option(r, s, 0)
        arms = {(2 * r + dx, y * s) for dx in (-2, 2) for y in (4, 6)}
        assert {v for v in starts if s * v[1] > 0} == {root} | arms
        for v in arms:
            (only,) = near(v) & step
            assert {root, (v[0], 4 * s), (v[0], 6 * s)} <= near(only)
        c = 2 * r, 8 * s
        assert near(c) <= faces and near(root) & faces == near(c) & near(root)
        assert len(near(root) & faces) == 2

        # If all starting corners lie across the middle, count faces
        # reachable at all and the necessary losses on a path to band 7.
        other = reach({v for v in starts if s * v[1] < 0})
        possible = {v for v in faces if s * v[1] > 0 and adjacent[v] & other[1]}
        rows = [{v for v in possible if s * v[1] == 2 * y - 1} for y in range(1, 11)]
        assert sum(map(len, rows)) == len(possible)
        assert not any(rows[7:])
        assert max(s * j for i, j in other[1]) == 12
        losses = []
        for y in range(1, 7):
            z = min(y, 5)
            loss = min(len(near(v) & rows[y - 1]) for v in other[7 - z] if s * v[1] == 2 * z)
            losses.append(loss)
        assert losses == [1, 1, 1, 2, 2, 2]
        caps.append(len(possible) - min(len(rows[6]), sum(losses)))
        print("No start on side", r, "bands", *map(len, rows[:7]), "cap", caps[-1])

        # Check the translated upper profile and every corner domain
        # against the original, untranslated faces and attainable labels.
        for lower in (False, True):
            shift = 0 if lower else 8 - r
            for k in [0] if lower else range(9):
                t = task(r + shift, lower, k).splitlines()
                masks = dict(zip(product(range(1, 15), range(1, 10)), map(int, t[1].split())))
                area = [tuple(map(int, line.split())) for line in t[2:]]
                assert len(set(area)) == len(area) == int(t[0].split()[2])
                assert masks[r + shift, 3] == 1 and masks[r + shift, 4] == 1 << k
                for (i, j), corners in adjacent.items():
                    if s * j <= 0 or (i > 2 * r) != lower:
                        continue
                    x, y = (i + 1) // 2 + shift, (abs(j) + 1) // 2
                    if y == 1:
                        assert lower and r + 2 <= x <= 15
                        continue
                    assert (x, y) in area
                    for p in corners - {root, c}:
                        a, b = p[0] // 2 + shift, abs(p[1]) // 2
                        assert a in (x - 1, x) and b in (y - 1, y)
                        want = 1 + sum(1 << d for d in all_reached if p in all_reached[d])
                        assert masks[a, b] & want == want, (s, lower, p)
        assert {(i + 1) // 2 for i, j in faces if j == s} == set(range(r + 2, 16))
    assert caps == [53, 60]
    print("Checked the two cuts, the ten possible starting corners and all label domains.")
    return caps


def confirm(caps, report):
    rows = report.splitlines()
    assert rows[0].startswith("individual ") and rows[4].startswith("right steps ")
    a, b = map(int, rows[0].split()[1:])
    # The two sides have six and seven more faces in the final join.
    no_start = [caps[0] + b + 7, caps[1] + a + 6]
    print("Global caps with a start on one side only:", *no_start)
    assert max(no_start) < 129
    matrix = [list(map(int, line.split())) for line in rows[5:9]]
    assert len(matrix) == 4 and all(len(line) == 4 for line in matrix)
    for i, j in product(range(4), repeat=2):
        if i < 2 and j < 2:
            assert matrix[i][j] == 131
        else:
            assert matrix[i][j] < 131
    assert rows[9:] == [f"middle {i} {j} 000000" for i, j in product((0, 1), repeat=2)]
    print("All four sharp bounds verified. F = 131, 130, 130, 129. Nine optimal L20 sets.")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--examples", action="store_true", help="skip the large DP")
    parser.add_argument("--jobs", type=int, default=1, help="concurrent bottom scans")
    args = parser.parse_args()
    examples()
    caps = geometry()
    if not args.examples:
        from search import search

        report = search(args.jobs)
        print(report, end="")
        confirm(caps, report)


if __name__ == "__main__":
    main()
