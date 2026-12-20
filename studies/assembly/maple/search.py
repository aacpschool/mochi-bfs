"""Deterministic pruned search from the 21 distinct leaves in pack.txt.

Nothing about pruning is needed to certify the bound. Run verify.py for that.
"""

from gates import HERE, leaves, measure

# isort: split
# Imported from the sibling shift/ folder put on sys.path by gates.
from find import pack, step


def prune(states, slack):
    costs = {}
    for key, points in states.items():
        w, b, c, _, z, _ = key
        costs[key] = 20378 * ((w + 1) * (b + c + 2) + z * (c + 1)) - 200000 * points
    cutoff = min(costs.values()) + 200000 * slack
    return {key: f for key, f in states.items() if costs[key] <= cutoff}


def search(rows):
    states, links = {}, [{}]
    for row in rows:
        key, points = measure(row)
        assert key not in states
        states[key] = points
        links[0][key] = row

    depth = 16
    for i in range(depth):
        states, trace = step(prune(states, 6 if i < 11 else 24), False)
        links.append(trace)
    roots, total = pack(states)

    records, ids = [], {}

    def emit(level, key):
        if (level, key) not in ids:
            item = links[level][key]
            if level:
                a, b, l, r, z = item
                item = f"{emit(level - 1, a)} {emit(level - 1, b)} {l} {r} {z} +"
            ids[level, key] = len(records)
            records.append(item)
        return ids[level, key]

    top = [emit(depth, key) for key in roots]
    w, b, _, d, _, _ = roots[0]
    print("search", len(rows), "leaves", depth, "steps", w, b, d, total)
    return (
        "\n".join([f"{w} {b} {len(records)}", " ".join(map(str, top)), *records]) + "\n"
    )


if __name__ == "__main__":
    assert search(leaves()) == (HERE / "pack.txt").read_text()
