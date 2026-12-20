"""Recover the complete set of optimal ordered expressions from the finite bound."""

from collections import defaultdict, Counter
from functools import lru_cache
from bounds import TARGET
from geometry import combine, signature


def expand(k, f):
    x, y, b, d, h = k
    return x - 1, b, 2 * y - 2 - b, d, f, tuple(bool((h >> i) & 1) for i in range(5))


def collect(seeds, best, coarse, detail):
    # Keys are (x,y,b,d,h). Reconstruct in the opposite direction from the
    # upper-bound pass, checking every winning edge by the geometric rule.
    leaves = defaultdict(list)
    for i, (w, b, c, d, f, h) in enumerate(seeds):
        k = (w + 1, (b + c + 2) // 2, b, d, h)
        if k[:2] in detail and detail[k[:2]].get(k[2:]) == f:
            leaves[k].append(i)

    def options(k):
        x, y, b, d, h = k
        f = detail[x, y][b, d, h]
        for i in leaves[k]:
            yield [i]
        u = b + 1
        v = 2 * y - u
        a = x // 2
        A = (u, a)
        B = (v, a + 1)
        if A not in detail or B not in detail or best[A] + best[B] < f:
            return
        for (b1, d1, h1), f1 in sorted(detail[A].items()):
            s = b1 + 2
            l = d - s - d1
            if f1 + best[B] < f or l not in (-4, -2, 0) or l == -4 and not h1 & 2:
                continue
            for (t, d2, h2), f2 in sorted(detail[B].items()):
                if f1 + f2 != f or t < 12 or s - t not in (-2, 0, 2):
                    continue
                r = d - t - d2
                if r not in (-4, -2, 0) or r == -4 and not h2 & 2:
                    continue
                if s - t == -2 and not l == r == -2:
                    continue
                end = max(s + l, t + r)
                if end > s and not h1 & 1 or end > t and not h2 & 1:
                    continue
                if s == t and l == r == 0:
                    continue
                left = A + (b1, d1, h1)
                right = B + (t, d2, h2)
                root, _ = combine(expand(left, f1), expand(right, f2), l, r)
                if root == expand(k, f):
                    yield [visit(left), visit(right), l, r]

    nodes = []

    @lru_cache(None)
    def visit(k):
        ways = list(options(k))
        assert ways and len(set(map(tuple, ways))) == len(ways)
        f = detail[k[:2]][k[2:]]
        assert f > coarse.get(k[:2], 0)
        nodes.append([list(signature(expand(k, f))), ways])
        return len(nodes) - 1

    score = best[TARGET]
    assert coarse.get(TARGET, 0) < score
    roots = [visit(TARGET + stamp) for stamp, f in sorted(detail[TARGET].items()) if f == score]
    return nodes, roots


def composition(i):
    return 1, int(i == 4371), int(i == 4372), 0, 0


def add(L, R, turn):
    u, i, j, m, e = L
    v, t, s, w, d = R
    return u + v, i + t, j + s, m + w + turn, max(d, e) + 1


def scan(nodes, roots):
    # Each histogram key records leaf count, uses of the two new leaves,
    # reversed junctions and height. The rank table also stores the first
    # concrete expression with this key.
    hist = []
    ranks = []
    sizes = []
    for stamp, ways in nodes:
        out = Counter()
        starts = {}
        size = 0
        for z in ways:
            if len(z) == 1:
                tag = composition(z[0])
                out[tag] += 1
                starts.setdefault(tag, size)
                size += 1
            else:
                p, q, l, r = z
                turn = int(nodes[p][0][1] + 2 < nodes[q][0][1])
                for left, n in hist[p].items():
                    for right, m in hist[q].items():
                        tag = add(left, right, turn)
                        out[tag] += n * m
                        starts.setdefault(
                            tag, size + ranks[p][left] * sizes[q] + ranks[q][right]
                        )
                size += sizes[p] * sizes[q]
        assert size == sum(out.values())
        hist.append(out)
        ranks.append(starts)
        sizes.append(size)
    counter = Counter()
    total = 0
    first = {}
    for j in roots:
        counter.update(hist[j])
        for key, rank in ranks[j].items():
            first.setdefault(key, total + rank)
        total += sizes[j]
    assert total == sum(counter.values())
    return counter, total, first, sizes


def unpack(graph, seeds, number):
    nodes, roots = graph
    counter, total, first, sizes = scan(*graph)
    if not 0 <= number < total:
        raise ValueError(number)
    rows = []
    names = {}

    def visit(j, rank):
        assert 0 <= rank < sizes[j]
        if (j, rank) in names:
            return names[j, rank]
        old = rank
        for z in nodes[j][1]:
            size = 1 if len(z) == 1 else sizes[z[0]] * sizes[z[1]]
            if rank >= size:
                rank -= size
                continue
            if len(z) == 1:
                line = seeds[z[0]]
            else:
                p, q, l, r = z
                a, b = divmod(rank, sizes[q])
                line = f"{visit(p, a)} {visit(q, b)} {l} {r} +"
            names[j, old] = len(rows)
            rows.append(line)
            return len(rows) - 1
        raise AssertionError

    for j in roots:
        if number < sizes[j]:
            visit(j, number)
            return rows
        number -= sizes[j]
    raise AssertionError
