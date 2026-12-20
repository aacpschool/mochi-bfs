"""Exclude unlisted 11-cell projections. Keep every reachable cell up to D."""

from collections import defaultdict
from tempfile import TemporaryDirectory

from elbow import BEND, CELLS, EXTRA, STUDIES, Q, gates, kind, words
from model import Formula
from prove import build, validate
from verify import FOUR, family


def formula(n, d, group):
    zsets = [
        z ^ p
        for (x, t), z in family(n)[2].items()
        if t == 55 and kind(n, x) == group
        for p in (set(), FOUR)
    ]
    f = Formula()
    select = [f.var() for targets in zsets]
    f.add(*select)
    possible = set().union(*zsets)
    forced = frozenset.intersection(*zsets)
    opened = {p: f.var() for p in CELLS}
    source = (2, 0)
    k = d // 2
    faces, touch = gates.grid(42, 30, 32 if n == 281 else 30)
    labels = {}
    up = defaultdict(list)
    for v in sorted(touch):
        i, j = v
        if v == source:
            levels = [k]
        elif touch[v] & forced:
            levels = [0, 1]
        else:
            levels = range(k + 2 - max(i, abs(j)) // 2)
        z = labels[v] = {a: f.var() for a in levels}
        f.choice(list(z.values()))
        # A gate corner could also be open but farther than D.
        if v in opened:
            f.add(z[0], opened[v])
    score = {}
    codes = {}
    for p in sorted(faces):
        near = sorted(faces[p])
        levels = set().union(*(labels[v].keys() for v in near)) - {0}
        flags = []
        for a in sorted(levels):
            if (a == 1 and p not in possible) or (a > 1 and p in forced):
                continue
            face = codes[p, a] = f.var()
            flags.append(face)
            # A predecessor is required. No requirement for children.
            f.add(-face, *(labels[v][a] for v in near if a in labels[v]))
            if a == 1:
                score[p] = face
            for v in near:
                z = labels[v]
                f.add(-face, *(x for j, x in z.items() if j in (0, a, a - 1)))
                if a > 1:
                    if a - 1 in z:
                        up[v, a - 1].append(face)
                    if v in opened:
                        f.add(-face, -opened[v], -z[0])
            if p in opened:
                f.add(-face, opened[p])
        if p in opened:
            for v in near:
                # Adjacent to an active corner, an open face is within D.
                zero = [labels[v][0]] if v != source else []
                f.add(-opened[p], *zero, *flags)
    for v, z in labels.items():
        if v != source:
            for a, s in z.items():
                if a:
                    f.add(-s, *up[v, a])
    for p in sorted(possible):
        if p in forced:
            f.add(score[p])
        else:
            for selector, targets in zip(select, zsets):
                f.add(-selector, score[p] if p in targets else -score[p])

    # One clause for each correct word AND its claimed times. A board
    # with even one wrong time would survive all of these clauses.
    def at(v, t):
        if v in labels:
            return labels[v][(d + 1 - t) // 2]
        return codes[v, (d + 2 - t) // 2]

    known = []
    for w in sorted(words(group, d)):
        mandatory = [at(gates.A, 16), at(gates.L, d - 33), at(Q, d - 31)]
        if group != "bend":
            mandatory.append(at(gates.R, d - 33))
        if w in EXTRA[d]:
            mandatory.extend(at(p, d - 34 + i) for i, p in enumerate(BEND))
        known.append(
            [v if w >> i & 1 else -v for i, v in enumerate(opened.values())] + mandatory
        )
    return f, known, len(select)


def prove():
    from pysat.solvers import Solver

    with TemporaryDirectory() as tmp:
        rup = build(tmp, STUDIES.parent / "frontiers/bloom" / "rup.cpp")
        for n, group in [(281, "base"), (281, "bend"), (281, "locked"), (272, "small")]:
            for d in (53, 55):
                f, known, count = formula(n, d, group)
                with Solver(name="glucose42", bootstrap_with=f.clauses) as s:
                    for good in known:
                        assert s.solve(assumptions=good)
                for good in known:
                    f.add(*(-lit for lit in good))
                validate(rup, f)
                print("RUP", n, group, d, count, len(known), len(f.clauses))


if __name__ == "__main__":
    prove()
