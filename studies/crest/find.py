"""Replay the heuristic construction. The proof in verify.py never calls this."""

from collections import defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path

from verify import HEIGHT, OLD, decode, stem

# Zero-based indices of the 17 seeds from 076, route A, in original order.
SUBSET = (55, 69, 62, 2784, 91, 2797, 135, 734, 21, 209, 807, 2789, 4, 130, 0, 751, 2581)


# The fork search and the eight-root packer follow 076 (summit).
def can_use(gap, dl, dr, l, r):
    s, t = 12 + gap, 12
    end = max(s + dl, t + dr)
    for u, e, h in [(s, dl, l), (t, dr, r)]:
        if e == -4 and not h & 2 or end > u and not h & 1:
            return False
    try:
        stem(s, t, dl, dr)
    except AssertionError:
        return False
    return True


rules = {
    (l, r): [
        (gap, dl, dr)
        for gap, dl, dr in product([0, 2], [0, -2, -4], [0, -2, -4])
        if can_use(gap, dl, dr, l, r)
    ]
    for l, r in product(range(4), repeat=2)
}


def step(f):
    idx = defaultdict(list)
    for v, n in f.items():
        x, b, c, d, r = v
        idx[b, c, d].append((v, n))
    g, choice = {}, {}
    for v, n in f.items():
        x, b, c, d, l = v
        s = b + 2
        w = s + c
        for gap in (0, 2):
            t = s - gap
            if t < 12:
                continue
            for diff in range(-4, 5, 2):
                for u, k in idx.get((t, w - t, d + gap + diff), ()):
                    r = u[4]
                    m = ((r & 4) >> 2) | ((l & 4) >> 1) | ((l & 24) >> 1) | (r & 16)
                    for a, dl, dr in rules[l & 3, r & 3]:
                        if a != gap or dl - dr != diff:
                            continue
                        z = w, x, u[0], d + s + dl, m
                        if n + k > g.get(z, 0):
                            g[z] = n + k
                            choice[z] = (v, u, dl, dr)
    by_shape = defaultdict(list)
    for v, n in g.items():
        by_shape[v[:4]].append((v[4], n))
    keep = {
        v: n
        for v, n in g.items()
        if not any(m | v[4] == m and m != v[4] and k >= n for m, k in by_shape[v[:4]])
    }
    return keep, choice


def packs(g):
    opt = {}
    for v, n in g.items():
        if n > opt.get(v[:4], (0,))[0]:
            opt[v[:4]] = n, v
    for w, b, c, d in opt:
        if b != c:
            continue
        keys = [(w - 2 * (m & 1), b - (m & 2), b - 2 * (m >> 2), d) for m in range(8)]
        if all(z in opt for z in keys):
            yield Fraction(sum(opt[z][0] for z in keys), 8 * w * b), [opt[z][1] for z in keys]


def build():
    seeds = Path("library.txt").read_text().splitlines()
    current, choices = {}, [{}]
    for j in SUBSET:
        row = seeds[j]
        (w, b, c, d, f, flags), _ = decode(row)
        v = (w, b, c, d, sum(bit << k for k, bit in enumerate(flags)))
        if f > current.get(v, 0):
            current[v] = f
            choices[0][v] = row

    best = OLD
    candidates = {}
    for k in range(1, HEIGHT + 1):
        expanded, links = step(current)
        # Keep shapes losing at most 2.8 more than the best.
        p, q = best.numerator, best.denominator
        loss = {
            v: p * (v[0] + 1) * ((v[1] + v[2] + 2) // 2) - q * f for v, f in expanded.items()
        }
        cutoff = min(loss.values()) + 14 * q // 5
        current = {v: f for v, f in expanded.items() if loss[v] <= cutoff}
        ratio, roots = max(packs(current), key=lambda t: t[0], default=(Fraction(0), None))
        best = max(best, ratio)
        if k >= 20 and roots:
            center = roots[0][3]
            current = {v: f for v, f in current.items() if abs(v[3] - center) <= 12}
        choices.append({v: links[v] for v in current})

        # A root does not have to survive pruning to serve at this height.
        for r, group in packs(expanded):
            w, b = group[0][:2]
            if r > OLD and (w * b not in candidates or r > candidates[w * b][0]):
                candidates[w * b] = r, k, group
                choices[k].update((v, links[v]) for v in group)
    records = []
    value = OLD
    for area, (r, k, group) in sorted(candidates.items()):
        if r > value:
            records.append((k, group))
            value = r
    return records, choices


def certificate(records, choices):
    order = []
    ids = {}

    def emit(z, k):
        if (z, k) in ids:
            return ids[z, k]
        if k:
            l, r, a, b = choices[k][z]
            row = f"{emit(l, k - 1)} {emit(r, k - 1)} {a} {b} +"
        else:
            row = choices[0][z]
        ids[z, k] = len(order)
        order.append(row)
        return ids[z, k]

    headers = []
    for k, group in records:
        w, b = group[0][:2]
        headers.append(" ".join(map(str, [k, w, b] + [emit(v, k) for v in group])))
    lines = [f"{len(records)} {len(order)}"] + headers + order
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    result = certificate(*build())
    assert result == Path("tree.txt").read_text()
    print("Reproduced tree.txt.")
