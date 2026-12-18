"""Recompute the bounds and the 2,160 physical witnesses. Python 3.10+, C++17."""
from argparse import ArgumentParser
from collections import Counter, defaultdict, deque
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

if not __debug__:
    raise RuntimeError("Enable assertions")

ROOT = Path(__file__).resolve().parent
OPTIONS = [(a, b) for b in range(4) for a in range(4) if min(a, b) < 2]
ROWS = [[(i, j) for j in range(-19, 20) if (i - j) % 2 == 0] for i in range(1, 30)]
EARLY = {(i, 0) for i in range(2, 16, 2)} | {(16, -2), (14, 2)}
TRUNK = EARLY | {(16, -4), (14, 4)}
ROOTS = {(16, -6), (14, 6)}
FACES = {p for row in ROWS[::2] for p in row if p[0] > 1 or p[1] > 2}


def near(p):
    i, j = p
    return {(i + a, j + b) for a, b in product((-1, 1), repeat=2)}


def branch(s, lower, option):
    x = 14 - 2*s + 4*lower
    return {(x, (2*s - 1)*y) for bit, y in enumerate((6, 4)) if option >> bit & 1}


def extra(s, a):
    return set().union(*(branch(s, h, t) for h, t in enumerate(OPTIONS[a])))


def decode(row, s, old=False):
    assert len(row) == 126
    order = range(-9, 0) if old and not s else range(1, 10)
    sign = 1 if old or s else -1
    return {(2*x, sign*2*y): int(c, 20 if old else 10)
            for (x, y), c in zip(product(range(1, 15), order), row) if c != '0'}


def assemble(left, right):
    k = {(i, 0): 19 - i//2 for i in range(2, 16, 2)}
    k.update({(16, -2): 11, (14, 2): 11, (16, -4): 10, (14, 4): 10})
    k.update(left)
    k.update(right)
    p = set(k) | {(1, -1)}
    for v in FACES:
        levels = {k[u] for u in near(v) if u in k}
        if levels and (levels == {1} or max(levels) - min(levels) == 1):
            p.add(v)
    return p


def bfs(p, i, j):
    """Ignore the labels. Work in Cartesian coordinates in the original game."""
    assert {z for z in p if z[0] <= 2 and z[1] <= 2} == {(1, -1), (2, 0)}
    assert all(0 < x < 30 and abs(y) < 20 and (x-y) % 2 == 0 for x, y in p)
    cells = {((a+b)//2, (a-b)//2) for a, b in p}
    dist = {(0, 0): 0}
    todo = deque(dist)
    while todo:
        x, y = todo.popleft()
        for v in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
            if v in cells and v not in dist:
                dist[v] = dist[x, y] + 1
                todo.append(v)
    assert len(dist) == len(p)+1 and max(dist.values()) == 37
    d = {(x+y, x-y): t for (x, y), t in dist.items()}

    def layer(t):
        return {v for v in d if d[v] == t}

    assert all(d[t] < 18 for t in EARLY)
    assert layer(18) == TRUNK - EARLY
    assert layer(20) == ROOTS | extra(0, i) | extra(1, j)
    return layer(37)


def reference():
    rows = json.loads((ROOT / 'old.json').read_text())
    sets = {frozenset(bfs(assemble(decode(x, 0, True), decode(y, 1, True)), 0, 0))
            for x, y in product(*rows)}
    assert len(sets) == 96 and {len(t) for t in sets} == {131}
    assert len(frozenset.intersection(*sets)) == 119
    return frozenset.union(*sets)


U = reference()
assert len(U) == 143


def blocked(add):
    return {v for t in add for v in near(t) if v in U}


def curve(a, side):
    top, bottom = OPTIONS[a]
    bonus = top.bit_count() + (bottom == 3)
    return (int(top == 1) + 2*(top == 3), 2 if top else int(bottom == 3),
            1 + bonus, 2 + bonus, 3 + bonus + int(side == 1 and a == 11))


def optimum(i, j, e):
    l, r = curve(i, 0), curve(j, 1)
    return max((l[t] + r[e-t], t) for t in range(e+1))


def read_witnesses():
    halves = {}
    for line in (ROOT / 'halves.txt').read_text().splitlines():
        s, a, e, m, row = line.split()
        s, a, e = int(s), int(a), int(e)
        assert int(m) == curve(a, s)[e] and (s, a, e) not in halves
        halves[s, a, e] = decode(row, s)
    assert len(halves) == 120
    return halves


def witness(halves, i, j, l, r):
    p = assemble(halves[0, i, l], halves[1, j, r])
    end = bfs(p, i, j)
    for s, a, loss, base in ((0, i, l, 63), (1, j, r, 68)):
        side = {z for z in end if z[1]*(2*s-1) > 0}
        assert len(side & U) == base - len(blocked(extra(s, a))) - loss
        assert len(side - U) == curve(a, s)[loss]
    return p


def diagram(p):
    return [''.join('#' if z in p else '.' for z in row) for row in ROWS]


def examples():
    halves = read_witnesses()
    assert set(halves) == set(product(range(2), range(12), range(5)))
    for s in range(2):
        assert sum(v[1]*(2*s-1) > 0 for v in U) == (68, 75)[s]
        for a, (x, y) in enumerate(OPTIONS):
            prices = (0, 2, 2, 3)
            assert len(blocked(extra(s, a))) == prices[x] + prices[y]
    n = 0
    for i, j, l, r in product(range(12), range(12), range(5), range(5)):
        if l+r <= 4:
            witness(halves, i, j, l, r)
            n += 1
    assert n == 2160
    for i, j, e, name in [(3, 3, 3, 'six'), (3, 3, 4, 'seven'), (3, 11, 4, 'eight')]:
        _, t = optimum(i, j, e)
        p = witness(halves, i, j, t, e-t)
        assert diagram(p) == (ROOT / (name + '.txt')).read_text().splitlines()
    print('Verified 96 reference sets and', n, 'physical combinations by four-neighbour BFS.')
    for e in range(5):
        new, scores = Counter(), Counter()
        for i, j in product(range(12), repeat=2):
            m, _ = optimum(i, j, e)
            if e == 3:
                a, b = OPTIONS[i]
                c, d = OPTIONS[j]
                assert m == 2 + a.bit_count() + c.bit_count() + int(3 in (b, d))
            if e == 4:
                assert m == optimum(i, j, 3)[0] + 1 + (j == 11 and OPTIONS[i][0] != 2)
            new[m] += 1
            scores[131 - len(blocked(extra(0, i) | extra(1, j))) - e + m] += 1
        assert max(new) == (4, 4, 5, 6, 8)[e]
        print('e', e, 'M by frequency', sorted(new.items()), 'best F', max(scores))


# Loss accounting and path pruning from study 086, with budget four.
SMALL = [{v for v in U if v[0] <= 7-2*s and v[1]*(2*s-1) > 0 and abs(v[1]) <= 13}
         for s in range(2)]
TIP = {v for v in U if v[0] >= 7 and v[1] >= 13}
BOTTOM = {(25, -3), (25, 1)} | set(product((27, 29), (-3, -1, 1)))
PATCHES = SMALL + [TIP, BOTTOM]
FREE = {p for row in ROWS[1::2] for p in row if p[0] > 2 or p[1] > 2} - TRUNK
CORNERS = {v: near(v) for v in FACES if not near(v) & TRUNK}
ALL_EXTRA = set.union(*(branch(s, b, 3) for s, b in product(range(2), repeat=2)))
LIMITS = (3, 3, 4, 2)


def check_patches():
    assert list(map(len, PATCHES)) == [14, 14, 30, 8]
    assert len(blocked(ALL_EXTRA)) == 12 and len(set.union(blocked(ALL_EXTRA), *PATCHES)) == 78
    assert U <= CORNERS.keys() and not blocked(ROOTS)
    assert sum((16, 0) in t for t in CORNERS.values()) == 1
    assert (U | BOTTOM) <= CORNERS.keys() and BOTTOM <= U
    # Overestimate reachability using every possible branch simultaneously.
    move = {v: set() for v in FREE}
    for n in CORNERS.values():
        for v in n & FREE:
            move[v].update(n & FREE)
    for patch, minimum in zip(PATCHES, LIMITS):
        for loss in combinations(patch, minimum - 1):
            keep = patch.difference(loss)
            disallowed = set.union(*(CORNERS[p] for p in keep))
            reached = ROOTS | ALL_EXTRA
            for _ in range(7):  # 9 down to 2
                reached |= set.union(*(move[v] for v in reached)) - disallowed
            final = set.union(*(move[v] for v in reached))
            assert any(not final & CORNERS[t] for t in keep)
    print('Minimum losses in four disjoint patches:', LIMITS)


def cost(z):
    return (sum(max(0, len(r & z) - n) for r, n in zip(PATCHES, LIMITS))
            + len(z.difference(*PATCHES)))


def domains(s, a):
    add = extra(s, a)
    roots = ROOTS | add
    other = branch(1-s, 0, 3) | branch(1-s, 1, 3)
    targets = U - blocked(add | other)
    available = FREE - {(16, 0)}
    for low, h in enumerate(OPTIONS[a]):
        if h:
            available -= branch(s, low, 3) - roots
    hits = {v: near(v) & targets for v in available}
    paths = {v: {frozenset()} for v in roots | other}
    masks = {v: 512 if v in roots else 1 for v in available}
    for k in range(8, 0, -1):
        ways = {}
        for n in CORNERS.values():
            if k < 8 and n & roots:
                continue
            for v in (n & available) - roots:
                for u in (n & paths.keys()) - {v}:
                    for p in paths[u]:
                        q = p | hits[v] if k > 1 else p
                        if cost(q) > 4:
                            continue
                        options = ways.setdefault(v, set())
                        if not any(m <= q for m in options):
                            ways[v] = {m for m in options if not q < m} | {q}
        for v in ways:
            masks[v] |= 1 << k
        paths = ways
    return masks


def task(s, a):
    masks = domains(s, a)
    sign = 2*s-1
    targets = U - blocked(extra(s, a))
    faces = []
    for v in CORNERS:
        i, j = v
        if j*sign < 0:
            continue
        x, y = (i+1)//2, (abs(j)+1)//2
        k = next((h for h, group in enumerate((SMALL[s], TIP, BOTTOM), 1) if v in group), 4)
        order = (0, x, y) if x <= 8-s else (1, x, -y) if x <= 9 and y >= 4 else (2, -y, x)
        faces.append((order, x, y, k if v in targets else 0))
    grid = [masks.get((i, sign*j), 1) for i in range(2, 30, 2) for j in range(0, 20, 2)]
    assert grid.count(512) == 1 + len(extra(s, a))
    return (f'{s} {a} 4\n' + ' '.join(map(str, grid)) + f'\n{len(faces)}\n'
            + ''.join(f'{x} {y} {k}\n' for _, x, y, k in sorted(faces)))


LABEL_BITS = sum(60 << (6*k) for k in range(6))


def read_side(exe, s, a):
    lines = subprocess.check_output([exe], text=True, input=task(s, a)).splitlines()
    side, which, size, peak, visits = map(int, lines[0].split())
    assert (side, which) == (s, a) and len(lines) == size + 1 and size > 0
    out = defaultdict(dict)
    for line in lines[1:]:
        state, m = map(int, line.split())
        loss = sum((state >> h) & 15 for h in range(0, 16, 4)) - (5, 7)[s]
        codes = [(state >> h) & 63 for h in range(16, 52, 6)]
        label = (state >> 16) & LABEL_BITS
        flags = sum(((t & 3) if t else 3) << (2*k) for k, t in enumerate(codes))
        key = loss, flags
        out[label][key] = max(out[label].get(key, -1), m)
    print('side', s, 'option', a, 'states', size, 'peak', peak, 'visits', visits, flush=True)
    return out, peak, visits


def join(left, right):
    limits = [-1]*5
    for code in left.keys() & right.keys():
        for (p, u), a in left[code].items():
            for (q, v), b in right[code].items():
                if u | v == 4095:
                    assert p+q >= 0
                    if p+q <= 4:
                        limits[p+q] = max(limits[p+q], a+b)
    # A saturated terminal set may lose old positions when a real board omits them.
    return [max(limits[:e+1]) for e in range(5)]


def verify(exe):
    check_patches()
    sides = {(s, a): read_side(exe, s, a) for s in range(2) for a in range(12)}
    for i, j in product(range(12), repeat=2):
        actual = join(sides[0, i][0], sides[1, j][0])
        assert actual == [optimum(i, j, e)[0] for e in range(5)], (i, j, actual)
    print('Visits', sum(v for _, _, v in sides.values()), 'peak', max(n for _, n, _ in sides.values()))
    print('All 720 upper bounds match. Maxima for losses 0 to 4: 4 4 5 6 8.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--examples', action='store_true')
    group.add_argument('--board', nargs=3, type=int, metavar=('LEFT', 'RIGHT', 'LOSS'))
    group.add_argument('--exe', type=Path)
    args = parser.parse_args()
    if args.board:
        i, j, e = args.board
        if not (0 <= i < 12 and 0 <= j < 12 and 0 <= e <= 4):
            parser.error('Expected two option numbers (0..11) and one loss (0..4)')
        _, t = optimum(i, j, e)
        p = witness(read_witnesses(), i, j, t, e-t)
        print(*diagram(p), sep='\n')
    else:
        examples()
        if args.exe:
            verify(args.exe.resolve())
        elif not args.examples:
            with TemporaryDirectory() as folder:
                exe = Path(folder) / 'scan'
                subprocess.run(['c++', '-O3', '-std=c++17', str(ROOT / 'scan.cpp'), '-o', exe],
                               check=True)
                verify(exe)
