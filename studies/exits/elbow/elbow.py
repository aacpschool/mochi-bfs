"""Construct the 11-cell projections and all minimum edits between the two times."""

import sys
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent
sys.path.insert(0, str(STUDIES.parent / "assembly/maple"))
import gates

sys.path.insert(0, str(STUDIES / "ash"))
from verify import bfs, boards

CELLS = gates.SWITCHES
FAR = {286, 287, 798, 799}
SIDE = {414, 415, 926, 927}
BEND = ((17, 3), (18, 4), (19, 5))
Q = (20, 6)
REGULAR = {
    53: {w for w in range(2048) if gates.local(w) == (4, 4)},
    55: {w for w in range(2048) if gates.local(w) == (6, 6)},
}
EXTRA = {53: {w - 64 for w in REGULAR[53]}, 55: {685, 941, 1709}}


def kind(n, x):
    if n == 272:
        return "small"
    if x[1] == "1":
        return "locked"
    if x[2] == "1":
        return "bend"
    return "base"


def words(group, d):
    if group in ("small", "locked"):
        if d != 55:
            return set()
        return {w for w in REGULAR[d] if not w & 8}
    return REGULAR[d] | (EXTRA[d] if group == "bend" else set())


def build(p, d, w):
    cells = gates.apply(p, w)
    if w in EXTRA[d]:
        cells.update(BEND[:2])
        if w in FAR | SIDE:
            cells.add((21, 1))
        if w in FAR:
            cells.add((22, 2))
    return cells


def check(c, p, z, d):
    dist = bfs(42, 30, c, p)
    assert {v for v, t in dist.items() if t == d} == z
    assert (dist[gates.A], dist[gates.L], dist[Q]) == (16, d - 33, d - 31)
    return max(dist.values())


@lru_cache(None)
def edits(group):
    candidates = defaultdict(list)
    for a, b in product(sorted(words(group, 53)), sorted(words(group, 55))):
        changed = [p for j, p in enumerate(CELLS) if (a ^ b) >> j & 1]
        assert changed
        if len(changed) > 2:
            continue
        if a in EXTRA[53] and b & 10 == 10:
            # Otherwise the path via (17,1), (18,2), BEND stays open.
            if len(changed) == 2:
                continue
            for cell in BEND:
                candidates[a].append((b, frozenset([*changed, cell])))
        else:
            assert len(changed) == 2
            candidates[a].append((b, frozenset(changed)))
        assert a & b == b
    return candidates


def audit_pairs(group):
    E = edits(group)
    families = {a: {p for b, p in pairs} for a, pairs in E.items()}
    assert all(len(pairs) == len(families[a]) for a, pairs in E.items())
    changes = set.union(*families.values())
    base = {
        frozenset((CELLS[i], CELLS[j])) for i, j in ((1, 4), (3, 4), (4, 6), (2, 6))
    }
    expected = base.copy()
    if group == "bend":
        expected.update(frozenset((CELLS[i], p)) for i in (2, 4) for p in BEND)
    assert expected == changes
    # Every two-cell reader must hit all four differences. This already
    # confines it to cells in their union, even if the whole board is allowed.
    union = set().union(*base)
    assert not set.intersection(*map(set, base))
    probes = [
        {i, j}
        for i, j in combinations(sorted(union), 2)
        if all({i, j} & pair for pair in base)
    ]
    assert len(probes) == 2
    readers = []
    for pair in probes:
        mask = sum(1 << CELLS.index(v) for v in pair)
        early, late = [{w & mask for w in words(group, d)} for d in (53, 55)]
        if early.isdisjoint(late):
            assert early == {mask}
            readers.append(sorted(pair))
    assert len(readers) == (1 if group == "bend" else 2)
    assert max(map(len, E.values())) == (8 if group == "bend" else 4)
    assert sorted([CELLS[2], CELLS[4]]) in readers
    print(
        group,
        "records",
        sum(map(len, E.values())),
        "edits",
        len(changes),
        "max",
        max(map(len, E.values())),
        "readers",
        readers,
    )
    return families


def show_cuts(p, z, group):
    # All choices in a single physical board. Every single deletion
    # delays exactly one of two fixed and complementary groups.
    code = 2047 if group == "base" else 1983
    u = build(p, 53, code)
    if group == "bend":
        u.add((21, 5))
    assert check(32, u, z, 53) == 53
    left = ((18, 0), (19, -1))
    right = ((17, 1), (18, 2)) + (((19, 3),) if group == "base" else BEND)
    sets = []
    for controls in (left, right):
        for v in controls:
            dist = bfs(42, 30, 32, u - {v})
            assert {dist[q] for q in z} == {53, 55} and max(dist.values()) == 55
            later = {q for q, t in dist.items() if t == 55}
            assert later <= z
            if v == controls[0]:
                sets.append(later)
            assert later == sets[-1]
    assert [len(v) for v in sets] == [131, 150] and sets[0] | sets[1] == z
    expected = {pair for _, pair in edits(group)[code]}
    for a, b in product(left, right):
        diff = frozenset([a, b])
        if diff in expected:
            assert check(32, u - diff, z, 55) == 55
        else:
            assert a == left[0] and b in right[:2]
            assert z.isdisjoint(bfs(42, 30, 32, u - diff, connected=False))
    return u, left, right


def verify():
    assert set.isdisjoint(REGULAR[53], EXTRA[53]) and set.isdisjoint(
        REGULAR[55], EXTRA[55]
    )
    assert len(REGULAR[53]) == 64 and len(REGULAR[55]) == 22
    options = {g: audit_pairs(g) for g in ("base", "bend")}
    tally = Counter()
    count = 0
    for n, x, d, escape, z, (_, _, c, p) in boards():
        group = kind(n, x)
        for word in sorted(words(group, d)):
            u = build(p, d, word)
            assert gates.mask(u) == word
            far = check(c, u, z, d)
            if d == 53 and word in FAR:
                assert (23, 1) in z and (21, 1) not in z
                assert far == 56
            else:
                assert far == d
            tally[group, d, far] += 1
        if group == "bend":
            word = 30 if d == 53 else 685
            u = build(p, d, word)
            assert gates.R in u and bfs(42, 30, c, u)[gates.R] == d - 31
            assert check(c, u - {gates.R}, z, d) == d
        if d == 53:
            show_cuts(p, z, group)
            for a, changes in edits(group).items():
                u = build(p, d, a)
                if any(diff - set(CELLS) for b, diff in changes):
                    u.add((21, 5))
                assert gates.mask(u) == a and check(c, u, z, 53) == 53
                for b, diff in changes:
                    assert diff <= u and len(diff) == 2 and gates.mask(u - diff) == b
                    assert check(c, u - diff, z, 55) == 55
                    count += 1
                assert len(changes) == len(options[group][a])
    for key, v in sorted(tally.items()):
        print(*key, v)
    print("total", sum(tally.values()), "shortest edits", count)
    assert sum(tally.values()) == 8088 and count == 1560


if __name__ == "__main__":
    verify()
