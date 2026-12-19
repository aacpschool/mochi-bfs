"""Find exactly which openings admit each of the 162 last layers from ash."""

import importlib.util
import sys
from collections import Counter

from history import Book, reach, selected
from ring import HERE, near


def ash():
    path = HERE.parent / "ash" / "verify.py"
    spec = importlib.util.spec_from_file_location("old_examples", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod.boards()


def records(books):
    counts = Counter()
    tables = {c: {} for c in books}
    for f, x, d, escape, z, (_, _, c, cells) in ash():
        b = books[c]
        n = b.rank(cells)
        assert not b.lookup(n).missing and b.lookup(n).d == d
        counts[c, d] += 1
        key = x + ("+" if escape else "")
        tail = frozenset(q for q, t in reach(c, cells).items() if t > d - 17)
        rec = (frozenset(z), tail)
        assert tables[c].setdefault(key, rec) == rec
    assert counts == {(30, 55): 42, (32, 53): 60, (32, 55): 120}
    print("ash", sum(counts.values()))
    return tables


def verify(books):
    for c, rows in records(books).items():
        b = books[c]
        starts = set.union(*(set(p.times) | p.faces.keys() for p in b.plans)) - b.ring.P
        assert (
            len(rows)
            == len({z for z, tail in rows.values()})
            == (42 if c == 30 else 120)
        )
        hit = Counter()
        starts_by_class = {}
        total = 0
        for x, (z, tail) in sorted(rows.items()):
            assert b.ring.T <= z
            # Necessity only uses the targets. Sufficiency checks a full continuation.
            no = {p for p in starts if p in z or near(p) & z}
            assert no == {p for p in starts if p in tail or near(p) & tail}
            kind = 0 if c == 30 else 2 if (17, 3) in z else int((17, 5) in z)
            assert (
                no
                == [set(), {(17, 5), (18, 4)}, {(17, 3), (17, 5), (18, 2), (18, 4)}][
                    kind
                ]
            )
            hit[kind] += 1
            assert no <= set(b.keys)
            if kind not in starts_by_class:
                by_time = Counter()
                for k, j in b.which.items():
                    if not no & selected(b.keys, k):
                        by_time[b.plans[j].d] += 1
                starts_by_class[kind] = by_time
            total += sum(starts_by_class[kind].values()) * b.unit
            for d in starts_by_class[kind]:
                i = next(
                    i
                    for i, m in enumerate(b.order)
                    if b.plans[b.which[m]].d == d and not no & selected(b.keys, m)
                )
                cells = b.prefix(i * b.unit) | tail
                dist = reach(c, cells)
                assert (
                    max(dist.values()) == d
                    and {p for p, t in dist.items() if t == d} == z
                )
                assert b.rank(cells) == i * b.unit
        print("assemblies", c, len(rows), total)
        for k in sorted(hit):
            by_time = starts_by_class[k]
            print("kind", k, hit[k], by_time[53], by_time[55])
        assert total == (1138755891091392 if c == 30 else 311621453371676160)
        assert dict(hit) == ({0: 42} if c == 30 else {0: 30, 1: 30, 2: 60})


if __name__ == "__main__":
    verify({c: Book(c) for c in (30, 32)})
