"""Integer checks for the 4, 9 and 12 score bounds. No LP solver required."""

from argparse import ArgumentParser
from collections import defaultdict
from itertools import combinations

from scale import (
    ANCHORS,
    FIXED,
    FLEX,
    NINE,
    PAIRS,
    ROOT,
    RULES,
    SIDES,
    SIX,
    TABLES,
    TESTS,
    UNITS,
    Atlas,
    D,
    cover,
    critical,
    cycle,
    decode,
    index,
    parse,
    scores,
    test,
)

CYCLE = [("64b", "67b"), ("67a", "69a"), ("67b", "69b"), ("68b", "69a"), ("67a", "69b")]
HUB = ("64a", "68a")
UNORDERED = {tuple(sorted(t)) for t in PAIRS}


def signed(e):
    return "".join(e)


def opposite(e, t):
    a, b = e
    c, d = t
    return max(cycle(a, b, c, d), cycle(a, b, d, c)) < D[e] + D[t]


def anchors():
    all_pairs = set()
    rows = []
    for x, fee, y in ANCHORS:
        assert 0 <= fee <= D[x, y]
        low = {i: min(fee + D[i, x], D[i, y]) for i in SIDES}
        found = [
            (i, j)
            for i in SIDES
            for j in (x, y)
            if i != j and low[i] - low[j] == D[i, j]
        ]
        all_pairs.update(tuple(sorted(t)) for t in found)
        rows.append(f"{x}+{fee} {y} " + " ".join(map(signed, found)))
    assert all_pairs == UNORDERED
    assert len(CYCLE) % 2 == 1
    for i, t in enumerate(CYCLE):
        assert opposite(HUB, t) and opposite(t, CYCLE[i - 1])
    return rows


def linear(identify):
    patch = decode.encode([(10, 4)])
    a, b = [decode.encode([p]) for p in FIXED]
    states = []
    for row in (ROOT / "local.txt").read_text().splitlines():
        i, j, x, y = row.split()
        p, q = parse(x), parse(y)
        assert not (p | q) & (patch | a | b)
        assert (p ^ q).bit_count() == D[i, j] - 1
        u, v = p | patch | a, p | patch | b
        w, z = q | patch, q | a | b
        assert [identify(t) for t in (u, v, w, z)] == [i, i, j, j]
        assert [(t ^ s).bit_count() for t in (u, v) for s in (w, z)] == [
            D[i, j],
            D[i, j] + 1,
        ] * 2
        states.append((i, j))
    assert len(states) == 10 and set(states) == {t for t in PAIRS if critical(*t)}


def upper(atlas):
    out = []
    reached = defaultdict(set)
    bank = scores()
    for i, score in enumerate(bank, 1):
        if i in TABLES:
            assert RULES[score.code] in (0, UNITS)
        b = score.bounds(atlas)
        found = cover(b)
        assert found
        for a, c in PAIRS:
            assert max(b[a][0] - b[c][1], b[c][0] - b[a][1]) <= D[a, c]
        ordinary = score.bounds(atlas, True) if score.code == "or" else None
        if ordinary:
            for x, y in found:
                if critical(x, y):
                    assert ordinary[x][0] - ordinary[y][1] == 2 * D[x, y] - 1
        out.append((i, b, found, ordinary))
        for p in found:
            reached[tuple(sorted(p))].add(i)

    for pair in PAIRS:
        available = reached[pair]
        assert available.intersection(TABLES) and available.intersection(FLEX)
        if not critical(*pair):
            assert any(bank[i - 1].code == "-" for i in available)
        else:
            assert any(bank[i - 1].code == "or" for i in available)
    return out


def groups(filename, identify):
    records = defaultdict(list)
    for row in (ROOT / filename).read_text().splitlines():
        i, s, j, *raw = row.split()
        i, j = int(i), int(j)
        assert s in ("+", "-") and 1 <= i < j <= 12 and len(raw) == 4
        p, q, r, t = map(parse, raw)
        x, y = test(i)
        a, b = test(j) if s == "+" else test(j)[::-1]
        assert [identify(k) for k in (p, q, r, t)] == [x, y, a, b]
        # Which cells cancel for a direct or crossed pairing?
        u = (p ^ q) & (r ^ t) & (p ^ r)
        v = (p ^ t) & (r ^ q) & (p ^ r)
        base = (p ^ q).bit_count() + (r ^ t).bit_count() - 2 * u.bit_count()
        assert base + 2 * v.bit_count() == (p ^ t).bit_count() + (r ^ q).bit_count()
        deficit = D[x, y] + D[a, b] - base
        assert deficit > 0
        records[i, s, j].append((deficit, u, v))
    return records


def bits(mask):
    while mask:
        yield mask & -mask
        mask &= mask - 1


def rule_out(records, restricted):
    if restricted:
        assert len(records) == 1
        d, u, v = records[0]
        assert 2 * min((u & UNITS).bit_count(), (v & UNITS).bit_count()) < d
        return
    possible = None
    for d, u, v in records:
        assert not u & v
        # For at most two read-together sites, recovering a positive
        # deficit requires choosing one site from each cancellation set.
        if d > 2:
            return
        allowed = {x | y for x in bits(u) for y in bits(v)}
        possible = allowed if possible is None else possible & allowed
    assert possible == set()


def lower(identify):
    assert len({test(i) for i in TABLES}) == len(TESTS) == 12
    fixed = groups("opposite.txt", identify)
    flex = groups("free.txt", identify)
    seen = set()
    cross = 0
    for i, j in combinations(TABLES, 2):
        x, y = test(i)
        for s in "+-":
            a, b = test(j) if s == "+" else test(j)[::-1]
            key = i, s, j
            if cycle(x, y, a, b) < D[x, y] + D[a, b]:
                cross += 1
                continue
            seen.add(key)
            rule_out(fixed[key], True)
    assert set(fixed) == seen and (cross, len(fixed)) == (57, 75)
    assert set(SIX) == {i for i in NINE if not critical(*test(i))}
    assert {key for key in seen if key[0] in SIX and key[2] in SIX} == set(flex)
    for v in flex.values():
        rule_out(v, False)
    assert len(flex) == 19 and sum(map(len, flex.values())) == 26
    assert len(set(NINE)) == 9 and set(NINE) <= set(TABLES)
    assert len(FLEX) == len(set(FLEX)) == 9
    assert len(SIX) == 6


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    atlas = Atlas()
    identify = index(atlas)
    rows = anchors()
    linear(identify)
    data = upper(atlas)
    lower(identify)
    for i, b, edges, _ in data:
        limits = " ".join(f"{b[k][0]}..{b[k][1]}" for k in SIDES)
        rows.append(f"{i} {limits} " + " ".join(map(signed, edges)))
    rows.extend(
        [
            "additive 18 exact, 10 half short",
            "12 fixed: 57 crossed + 75 direct tests",
            "9 free: 19 extra tests, 26 quartets",
            "4 unrestricted: one hub and an odd cycle",
        ]
    )
    report = "\n".join(rows) + "\n"
    path = ROOT / "report.txt"
    if args.write:
        path.write_text(report)
    else:
        assert path.read_text() == report
    from display import viewer

    viewer(data, ANCHORS, args.write)
    print(report, end="")


if __name__ == "__main__":
    main()
