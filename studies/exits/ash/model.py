"""Generate a necessary CNF for an unknown layer with at most three lost core targets."""

from collections import defaultdict
from itertools import combinations, product
from subprocess import check_output

from verify import family


def routes(n, exe, lo=-28, hi=30):
    core = family(n)[1]
    lines = [f"42 30 {32 if n == 281 else 30} {len(core)} {lo} {hi}"]
    lines.extend(f"{i} {j}" for i, j in sorted(core))
    return check_output([exe], input="\n".join(lines) + "\n", text=True)


def entries(n, log, lo=-28, hi=30):
    # Cross-check all shifts and allowed corners independently of routes.cpp.
    front = []
    top = 32 if n == 281 else 30
    core = family(n)[1]
    for h in range(-28, top, 2):
        if not lo <= h <= hi:
            continue
        lost = {
            p
            for p in core
            if (p[0] == 1 and p[1] <= h + 2) or (p[0] == 3 and abs(p[1] - h) == 1)
        }
        if len(lost) <= 3:
            front.append((h, 3 - len(lost)))
    stream = iter(log.splitlines())
    seen = []
    for line in stream:
        kind, *fields = line.split()
        if kind == "entry":
            h, r, depth, count, rows = map(int, fields)
            seen.append((h, r))
            assert 1 <= depth <= 127 and count >= rows >= 1
            corners = {
                (i, j)
                for i in range(2, 42, 2)
                for j in range(-28, top, 2)
                if i > 2 or j > h + 2 or j == h
            }
            previous = 0
        else:
            assert kind == "time"
            d, size = map(int, fields)
            assert d % 2 and d >= 41 and d > previous and d < 127
            previous = d
            data = {}
            for _ in range(size):
                i, j, mask = map(int, next(stream).split())
                assert mask >= 0 and mask % 2 == 0 and mask.bit_length() <= d // 2 + 1
                data[i, j] = mask
            assert data.keys() == corners and data[2, h] == 2
            yield h, d, data
    assert seen == front


class Formula:
    def __init__(self):
        self.n = 0
        self.clauses = []

    def var(self):
        self.n += 1
        return self.n

    def add(self, *clause):
        self.clauses.append(list(clause))

    def choice(self, values):
        self.add(*values)
        if len(values) <= 8:
            for a, b in combinations(values, 2):
                self.add(-a, -b)
        else:
            # Each prefix flag is set if any member is present.
            prev = None
            for x in values:
                flag = self.var()
                self.add(-x, flag)
                if prev is not None:
                    self.add(-prev, flag)
                    self.add(-x, -prev)
                prev = flag

    def at_least(self, xs, k):
        # Backward implications suffice. A demanded flag (i,j) requires
        # j hits in the first i places. Don't build unreachable states.
        if k == 0:
            return
        if k == len(xs):
            for x in xs:
                self.add(x)
            return
        assert 1 <= k < len(xs)
        prev = {}
        for i, x in enumerate(xs, 1):
            flags = {}
            for j in range(max(1, k - len(xs) + i), min(k, i) + 1):
                y = flags[j] = self.var()
                t = [prev[j]] if j in prev else []
                self.add(-y, x, *t)
                if j > 1:
                    self.add(-y, prev[j - 1], *t)
            prev = flags
        self.add(prev[k])


def exclusion(n, h, d, data, loss, *, block=True):
    _, core, known = family(n)
    allowed = len(core) - loss
    need = n - allowed
    f = Formula()
    source = (2, h)
    z = {}
    for v, mask in data.items():
        labels = [] if v == source else [0]
        labels.extend(j for j in range(1, d // 2 + 1) if (mask >> (d // 2 + 1 - j)) & 1)
        z[v] = {j: f.var() for j in labels}
        f.choice(list(z[v].values()))
    score = {}
    up = defaultdict(list)
    down = defaultdict(list)
    for i in range(1, 42, 2):
        for j in range(-29, 32 if n == 281 else 30, 2):
            if i == 1 and j <= h + 2:
                continue
            around = [
                (i + x, j + y)
                for x, y in product((-1, 1), repeat=2)
                if (i + x, j + y) in z
            ]
            labels = set().union(*(z[v].keys() for v in around))
            for a in sorted(labels - {0}):
                b = a - 1
                upper = [v for v in around if a in z[v]]
                lower = [v for v in around if b in z[v]]
                if a > 1 and (not lower or len(set(upper + lower)) < 2):
                    continue
                face = f.var()
                f.add(-face, *(z[v][a] for v in upper))
                if a > 1:
                    f.add(-face, *(z[v][b] for v in lower))
                    for v in lower:
                        up[v, b].append(face)
                else:
                    score[i, j] = face
                for v in around:
                    f.add(-face, *(x for e, x in z[v].items() if e in (0, a, b)))
                    if a == 1:
                        for e, x in z[v].items():
                            if e > 1:
                                f.add(-face, -x)
                # A private outgoing face has just one upper corner.
                for v in upper:
                    p = f.var()
                    down[v, a].append(p)
                    f.add(-p, face)
                    for w in upper:
                        if w != v:
                            f.add(-p, -z[w][a])
    for v, options in z.items():
        for a, x in options.items():
            if not a:
                continue
            if v != source:
                f.add(-x, *up[v, a])
            f.add(-x, *down[v, a])

    old = [x for p, x in score.items() if p in core]
    new = [x for p, x in score.items() if p not in core]
    if len(old) < allowed or len(new) < need:
        return None
    f.at_least(old, allowed)
    f.at_least(new, need)
    if h == 0 and block:
        for (_, t), targets in known.items():
            if t == d:
                # Block only subsets of each listed set, never a strict superset.
                f.add(*(x for p, x in score.items() if p not in targets))
    return f, score, z
