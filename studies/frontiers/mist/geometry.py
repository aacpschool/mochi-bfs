"""Check the geometrical domain and the cuts against the original board."""

from itertools import product

from frame38 import EARLY, FACES, ROOTS, ROWS, TRUNK, near, old_sites
from route import validate
from search import arms, task


def geometry():
    sites = {
        v
        for row in ROWS[1::2]
        for v in row
        if (v[0] > 2 or v[1] > 2) and v not in TRUNK
    }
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

    # Match the physical domains, undoing the shift of the upper right.
    for r in (7, 8):
        s = 15 - 2 * r
        assert {i for i, j in faces if j == s} == {2 * x - 1 for x in range(r + 2, 16)}
        for low, c in product((0, 1), range(3)):
            shift = 0 if low else 8 - r
            text = task(r, low, c).splitlines()
            n = int(text[0].split()[2])
            masks = dict(
                zip(product(range(1, 15), range(1, 10)), map(int, text[1].split()))
            )
            area = {tuple(map(int, line.split())) for line in text[2 : 2 + n]}
            kinds = {
                (x, y): t
                for x, y, t in (map(int, line.split()) for line in text[3 + n :])
            }
            assert len(area) == n and tuple(map(int, text[2 + n].split())) == (
                0,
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
                    else:
                        expected = 1 + sum(1 << k for k in forward if v in forward[k])
                    assert masks[a, b] & expected == expected, (r, low, c, v)
    assert validate(task) == {"A": 9, "B": 1}
    check_paths()


def check_paths():
    """Every step to (16,-2) increases i. Let the walk ignore other early cells."""
    minimum = {(14, 2): 16, (14, 4): 18, (16, -4): 18}
    possible = set()
    count = 0
    for delta in product((-1, 1), repeat=14):
        if sum(delta) != -2:
            continue
        path = {(2, 0)}
        j = 0
        for i, d in enumerate(delta, 3):
            j += d
            path.add((i, j))
        if any(
            i < minimum.get((i, j), 0)
            or any(i + 1 < minimum.get(q, 0) for q in near((i, j)))
            for i, j in path
        ):
            continue
        count += 1

        def allowed(v, path=path):
            if v in path or not near(v).isdisjoint(path):
                return False
            return sum(near(f).isdisjoint(TRUNK | path) for f in near(v) & FACES) >= 2

        row = frozenset(
            s * x
            for s in (-1, 1)
            for x in range(2, 7 + (s < 0))
            if allowed((2 * x, 2 * s))
        )
        possible.add(row)
        assert not row.intersection({-7, -6, 6})
        assert not row.intersection({-5, -4}) or not row.intersection({4, 5})

    maximal = {tuple(sorted(a)) for a in possible if not any(a < b for b in possible)}
    assert maximal == {
        (2, 3, 4, 5),
        (-5, -4, -3, -2),
        (-5, 2, 3),
        (-5, -4, 2),
        (-2, 4, 5),
        (-3, -2, 5),
    }
    assert count == 1254 and len(possible) == 31
    print(
        "Checked 1,254 path prefixes and six maximal sets of possible near-axis corners."
    )
    for mode, r, xs in [("Y", 8, (6, 7)), ("Z", 8, (4, 5, 6, 7)), ("G", 7, (4, 5))]:
        for c in range(3):
            a = task(r, False, c).splitlines()
            masks = a[1].split()
            for x in xs:
                masks[(x + 8 - r - 1) * 9] = "1"
            a[1] = " ".join(masks)
            assert a == task(r, False, c, mode).splitlines()
    print("Checked cut domains, middle caps and the two suffix cases.")
