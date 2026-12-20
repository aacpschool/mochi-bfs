"""Check surviving joins and the forced fork using the tests from pier."""

from frame38 import TRUNK, near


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


def seam_goals(m, key, right):
    a = unpack(key, right)[0] + [0]
    line = [0] * int(right) + list(m) + [0]
    return {
        19 - 2 * int(right) + 2 * j
        for j in range(len(a) - 1)
        if face(*a[j : j + 2], *line[j : j + 2])[2]
    }
