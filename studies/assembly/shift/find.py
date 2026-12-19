"""A deterministic, pruned search for the two packs. The proof only uses replay.cpp."""

import argparse
from collections import defaultdict
from functools import lru_cache
from itertools import product

from tiles import ROOT, library, measure

# One-based lines of 091, followed by the two lines of braid.
FOUR = (5, 7, 2519, 2790)
POOL = (
    4,
    5,
    7,
    11,
    77,
    78,
    87,
    130,
    167,
    210,
    735,
    752,
    2519,
    2520,
    2527,
    2551,
    2555,
    2566,
    2572,
    2582,
    2685,
    2785,
    2790,
    4372,
)


@lru_cache(None)
def offsets(gap, p, a, b):
    """Relative fork tests. p is the first child's shift. Its sibling has shift -p."""
    s, t = gap, 0
    result = []
    for l, r in product((0, -2, -4), repeat=2):
        if (l == -4 and not a & 2) or (r == -4 and not b & 2):
            continue
        if gap == l == r == 0:
            continue
        q = max(s + l, t + r)
        if q > min(s, t) + 2 or (q > s and not a & 1) or (q > t and not b & 1):
            continue
        if p:
            if gap * p > 0 or q > min(s, t):
                continue
            if p < 0 and s - 2 * (l == -4) > t and not b & 1:
                continue
            if p > 0 and t - 2 * (r == -4) > s and not a & 1:
                continue
        result.append((l, r))
    return result


def step(states, small):
    # Keys are (W, B, C, D, shift, flags). Index by sum and left width.
    index = defaultdict(list)
    for key in states:
        _, b, c, d, z, h = key
        index[b + c, b, z].append((key, d, h))
    scores, choice = {}, {}
    for left, f in states.items():
        u, b, c, d, p, a = left
        s, w = b + 2, b + 2 + c
        for z in (0, -2, 2):
            for gap in (0, 2) if small else (-4, -2, 0, 2, 4):
                t = s - gap
                if min(s, t) < (12 if small else 8):
                    continue
                for right, e, h in index.get((w + z, t + z, -p), ()):
                    if abs(e - d - gap) > 4:
                        continue
                    for l, r in offsets(gap, p, a & 3, h & 3):
                        if d + s + l != e + t + r:
                            continue
                        flags = ((a & 28) >> 1) | (h & 16) | ((h & 4) >> 2)
                        if z < 0:
                            flags |= 1
                        parent = w, u, right[0], d + s + l, z, flags
                        score = f + states[right]
                        if score > scores.get(parent, 0):
                            scores[parent] = score
                            choice[parent] = left, right, l, r, z
    # Only keep maximal flag sets at or above each score.
    groups = defaultdict(list)
    keep = {}
    for key in sorted(scores, key=lambda k: (-scores[k], -k[5], k)):
        flags = groups[key[:5]]
        if any(key[5] & mask == key[5] for mask in flags):
            continue
        flags.append(key[5])
        keep[key] = scores[key]
    return keep, choice


def prune(states, slack):
    def cost(key):
        w, b, c, _, z, _ = key
        return 127 * ((w + 1) * (b + c + 2) + z * (c + 1)) - 1250 * states[key]

    cutoff = min(map(cost, states)) + 1250 * slack
    return {key: n for key, n in states.items() if cost(key) <= cutoff}


def pack(states):
    best = {}
    for key in states:
        w, b, c, d, z, _ = key
        pos = w, b, c, d
        if z == 0 and (pos not in best or states[key] > states[best[pos]]):
            best[pos] = key
    value, size, roots = 0, 1, None
    for w, b, c, d in sorted(best):
        if b != c:
            continue
        keys = [(w - 2 * (i & 1), b - (i & 2), b - 2 * (i >> 2), d) for i in range(8)]
        if not all(key in best for key in keys):
            continue
        group = [best[key] for key in keys]
        total = sum(states[key] for key in group)
        if total * size > value * w * b:
            value, size, roots = total, w * b, group
    assert roots and value * 2500 > 507 * 8 * size
    return roots, value


def search(rows, small):
    states = {}
    links = [{}]
    for i in FOUR if small else POOL:
        key, score = measure(rows[i])
        states[key] = score
        links[0][key] = rows[i]
    depth = 9 if small else 16
    for _ in range(depth):
        states, trace = step(prune(states, 15 if small else 9), small)
        links.append(trace)
    roots, total = pack(states)
    w, b = roots[0][:2]
    records, seen = [], {}

    def emit(k, key):
        if (k, key) not in seen:
            entry = links[k][key]
            if k:
                left, right, l, r, z = entry
                entry = f"{emit(k - 1, left)} {emit(k - 1, right)} {l} {r} {z} +"
            seen[k, key] = len(records)
            records.append(entry)
        return seen[k, key]

    ids = [emit(depth, root) for root in roots]
    print("depth", depth, "W", w, "B", b, "total", total, "nodes", len(records))
    return "\n".join([f"{w} {b} {len(records)}", " ".join(map(str, ids))] + records) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the two tree files")
    args = parser.parse_args()
    rows = library()
    for small, name in [(True, "small.txt"), (False, "large.txt")]:
        data = search(rows, small)
        if args.write:
            (ROOT / name).write_text(data)
        else:
            assert data == (ROOT / name).read_text()
