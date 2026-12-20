"""Independent reader and middle-line join for the 32 + 37 case."""

from itertools import product
from struct import Struct

from frame38 import TRUNK, near

# The binary format is local to one execution of the C++ programs.
# Sorted text rows make the two snapshots platform independent.
HEADER = Struct("=QI")


def read(path, need):
    """Return (boundary, largest old score for at least need fresh)."""
    data = path.read_bytes()
    pos = 0
    while pos < len(data):
        key, word = HEADER.unpack_from(data, pos)
        pos += HEADER.size
        old = (word & 255) - 1
        new = word >> 8 & 255
        n = word >> 16
        assert 2 <= n <= 128 and n % 2 == 0 and pos + n <= len(data)
        curve = [(new - data[j + 1], old - data[j]) for j in range(pos, pos + n, 2)]
        assert curve[0][1] == old and curve[-1][0] == new
        assert all(m >= 0 and o >= 0 for m, o in curve)
        for i in range(1, len(curve)):
            a, b = curve[i - 1]
            c, d = curve[i]
            assert a < c and b > d
        if new >= need:
            yield key, next(o for m, o in curve if m >= need)
        pos += n


def excerpt(root, focus):
    records = []
    for n, p in [(32, 2), (33, 6)]:
        if focus:
            records.extend((n, 1, k, a) for k, a in sorted(read(root / "halffocus81", n)))
            continue
        for c in range(3):
            records.extend((n, c, k, a) for k, a in sorted(read(root / f"halfbend8{c}", n)))
        records.extend(
            (n, 3, k, a)
            for k, a in sorted(read(root / "normal7", 69 - n))
            if (k >> 2) & 15 == p
        )
    return records


def face(a, b, c, d):
    positive = [k for k in (a, b, c, d) if k]
    if not positive:
        return 0, 0, 0
    hi = max(positive)
    unique = positive.count(hi) == 1
    if hi == 1:
        return 0, int(unique), 1
    if min(positive) != hi - 1:
        return 0, 0, 0
    return hi - 1, hi if unique else 0, 0


def unpack(key, right):
    raw = [(key >> (6 * j)) & 63 for j in range(6 + right)]
    assert not key >> (6 * len(raw))
    return [d >> 2 for d in raw], [d & 3 for d in raw]


def roles(key, right, m):
    """Finish the side corners. Return middle roles and the old gain."""
    side, done = unpack(key, right)
    # Include the extra face (17,1) on the right, and end at i=29.
    mid = [0] * right + list(m) + [0]
    have = [0 if k else 3 for k in mid]
    side.append(0)
    done.append(3)
    gain = 0
    for j in range(len(side) - 1):
        up, down, goal = face(*side[j : j + 2], *mid[j : j + 2])
        gain += goal
        for t in (j, j + 1):
            for k, got in [(side[t], done), (mid[t], have)]:
                got[t] |= 3 if not k else (k == up) + 2 * (k == down)
        if done[j] != 3:
            return None
    return sum(b << (2 * i) for i, b in enumerate(have[int(right) : -1])), gain


def solve(n, left, right):
    # The split theorem in 094 fixes P and the first three middle labels.
    p, stem = {32: (2, (3, 4, 4)), 33: (6, (5, 4, 3))}[n]
    # The next three labels are bounded by distance to a possible start.
    for suffix in product(range(7), range(6), range(5)):
        m = (*stem, *suffix)
        available = []
        for case, k, a in right:
            assert case == 3 and k >> 2 & 15 == p
            if (s := roles(k, True, m)) is not None:
                available.append((k, a, *s))
        if not available:
            continue
        for case, k, base in left:
            assert case in (0, 1, 2)
            if (q := roles(k, False, m)) is None:
                continue
            have, gain = q
            for other, b, status, plus in available:
                if have | status == 4095:
                    yield case, m, k, other, base, gain, b, plus


def fork(m, l, r):
    """Check the forced two-step paths, allowing all compatible faces."""
    labels = {(2 * x, 0): k for x, k in enumerate(m, 9)}
    for right, key in [(False, l), (True, r)]:
        s = 1 if right else -1
        for x, k in enumerate(unpack(key, right)[0], 9 - right):
            labels[2 * x, 2 * s] = k
    labels[16, 0] = 0
    # The middle angles need a way in, and the leftmost one also
    # needs a private successor. Both requirements survive minimization.
    for v, expected in [
        ((20, 0), ((21, -1), (20, -2))),
        ((22, 0), ((21, -1), (20, -2))),
        ((18, 0), ((19, 1), (20, 0))),
        ((24, 0), ((23, -1), (22, 0))),
    ]:
        parents = set()
        successors = set()
        for f in near(v):
            if near(f) & TRUNK:
                continue
            assert near(f) <= labels.keys()
            up, down, _ = face(*(labels[w] for w in near(f)))
            if up == labels[v]:
                parents.update((f, w) for w in near(f) if labels[w] == up + 1)
            if down == labels[v]:
                successors.update((f, w) for w in near(f) if labels[w] == down - 1)
        assert parents == {expected}
        if v == (18, 0):
            assert successors == {((17, 1), (16, 2))}


def reverse_stem(m, l, r):
    left, _ = unpack(l, False)
    right, _ = unpack(r, True)
    assert left[:4] == [0, 0, 0, 2] and right[:4] == [6, 0, 0, 2]
    # At Q=(20,0), both routes of length two from (18,0) are possible.
    # From Q to (22,0), (21,1) touches label 2, leaving only (21,-1).
    assert m[:3] == (5, 4, 3)
    assert face(m[1], m[2], left[1], left[2])[0] == 3
    assert face(m[1], m[2], right[2], right[3])[0] == 0


def seam_goals(m, key, right):
    a = unpack(key, right)[0] + [0]
    line = [0] * int(right) + list(m) + [0]
    return {
        19 - 2 * int(right) + 2 * j
        for j in range(len(a) - 1)
        if face(*a[j : j + 2], *line[j : j + 2])[2]
    }


def verify_split(n, original, focused, ends):
    rev = n - 32
    left = [(c, k, a) for q, c, k, a in original if q == n and c < 3]
    right = [(c, k, a) for q, c, k, a in original if q == n and c == 3]
    actual = [(c, k, a) for q, c, k, a in focused if q == n]
    assert [sum(c == i for c, k, a in left + right) for i in range(4)] == (
        [0, 156, 0, 21] if rev else [18, 823, 18, 8]
    )
    assert actual and all(c == 1 for c, k, a in actual)
    before = list(solve(n, left, right))
    assert len(before) == (8 if rev else 11)
    assert max(sum(t[4:]) for t in before) == 30 - 2 * rev
    for c, m, k, r, *_ in before:
        assert c == 1
        (reverse_stem if rev else fork)(m, k, r)

    # Change the left score from O_L + d_L to O_L and repeat the join.
    # The right score is still O_R + d_R, even if its maximizing row changed.
    after = list(solve(n, actual, right))
    best = max(sum(t[4:]) for t in after)
    assert best == 27 - 2 * rev
    assert max(v[4] + v[5] for v in after) == 14 - rev
    assert max(v[6] + v[7] for v in after) == 13 - rev
    winners = [v for v in after if sum(v[4:]) == best]
    assert len(winners) == 3 + rev
    assert sorted(m[3:] for _, m, *_ in winners) == sorted(ends)
    print(f"Split {n}+{69 - n}. Compatible by C: 0 {len(before)} 0. Max O + d_R: {best}.")
    for c, m, k, r, base, gain, b, plus in sorted(winners):
        assert (base, gain, b + plus) == (13 - rev, 1, 13 - rev)
        i = 29 - 2 * rev
        assert seam_goals(m, k, False) == {i}
        assert seam_goals(m, r, True) == ({27, 29} if m[3:] == (3, 0, 1) else {i})
        lval = unpack(k, False)[0]
        rval = unpack(r, True)[0]
        if rev:
            assert lval[3] == rval[3] == 2
            if not m[3]:
                assert rval[4] == 2
        else:
            assert lval[4] == rval[4] == 2
        print(" ", *m, "left", base, gain, "right", b, plus)
    print("Upper bounds on O and F:", best - 2, best - 2 + 69)
