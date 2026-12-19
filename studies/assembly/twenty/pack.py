"""Reconstruct the new pack from the edited tile, 23 old tiles and both additions."""

import argparse
from collections import Counter

from patch import HERE, leaf

# isort: split
# patch adds the sibling shift/ directory to the import path.
from find import pack, step
from tiles import library, measure

POOL = (
    5,
    7,
    8,
    78,
    89,
    93,
    130,
    167,
    262,
    735,
    801,
    2519,
    2535,
    2551,
    2555,
    2566,
    2572,
    2582,
    2674,
    2685,
    2713,
    2785,
    2790,
    4372,
    4373,
)


def prune(states):
    def cost(key):
        w, b, c, _, z, _ = key
        return 2039 * ((w + 1) * (b + c + 2) + z * (c + 1)) - 20000 * states[key]

    cutoff = min(map(cost, states)) + 7 * 20000
    return {key: n for key, n in states.items() if cost(key) <= cutoff}


def search():
    rows = library()
    states, links = {}, [{}]
    for i in POOL:
        key, score = measure(rows[i])
        states[key] = score
        links[0][key] = rows[i]
    edited = leaf()
    depth = 15
    for k in range(1, depth + 1):
        states, trace = step(prune(states), False)
        if k == 2:
            key, score = measure(edited)
            assert score > states.get(key, 0)
            states[key] = score
            trace[key] = edited
        links.append(trace)

    roots, total = pack(states)
    w, b = roots[0][:2]
    records, seen = [], {}

    def emit(k, key):
        if (k, key) not in seen:
            entry = links[k][key]
            if not isinstance(entry, str):
                left, right, l, r, z = entry
                entry = f"{emit(k - 1, left)} {emit(k - 1, right)} {l} {r} {z} +"
            seen[k, key] = len(records)
            records.append(entry)
        return seen[k, key]

    ids = [emit(depth, root) for root in roots]
    mult = Counter(ids)
    for i in reversed(range(len(records))):
        if records[i].endswith(" +"):
            for j in map(int, records[i].split()[:2]):
                mult[j] += mult[i]
    n = mult[records.index(edited)]
    print("depth", depth, "W", w, "B", b, "total", total, "nodes", len(records), "copies", n)
    return "\n".join([f"{w} {b} {len(records)}", " ".join(map(str, ids))] + records) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the tree file")
    args = parser.parse_args()
    data = search()
    path = HERE / "pack.txt"
    if args.write:
        path.write_text(data)
    else:
        assert data == path.read_text()
