"""Read a complete layer profile or trace a single terminal in pack.txt."""

from argparse import ArgumentParser
from collections import Counter

from tree import Pack


def copies(nodes, roots):
    weight = Counter(roots)
    for v in reversed(nodes):
        for a in v.arms:
            weight[a.child] += weight[v]
    return weight


def profile(pack, roots):
    """Half-open intervals (start, stop, layer size), including time zero."""
    assert not pack.slots
    event = Counter()

    def add(i, j, n):
        event[i] += n
        event[j] -= n

    weights = copies(pack.nodes, roots)
    add(0, 3, len(roots))
    for v, n in weights.items():
        if not n:
            continue
        # Every occurrence of a given node is shifted by the same amount.
        t = pack.d - v.d
        if v.arms:
            add(t + 3, t + v.lo, n)
            t += v.lo
            for s in v.dist.values():
                add(t + s, t + s + 1, n)
        else:
            for s in v.dist.values():
                if s >= 3:
                    add(t + s, t + s + 1, n)
    total = last = 0
    result = []
    for t, delta in sorted(event.items()):
        if delta:
            if t > last:
                assert total > 0
                result.append((last, t, total))
            total += delta
            last = t
    assert not total and last == pack.d + 1
    assert sum((j - i) * n for i, j, n in result) == sum(r.cells + 1 for r in roots)
    return result


def trace(pack, k, t):
    i, v, rank = pack.split(k)
    q = v.point(rank, t)
    assert pack.lookup(i, q) == (t, k if t == pack.d else None)
    return i, q


def main():
    pack = Pack()
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--goal", type=int, metavar="K", help="Zero-based index in the eight roots"
    )
    mode.add_argument("--lookup", nargs=3, type=int, metavar=("ROOT", "I", "J"))
    mode.add_argument(
        "--layers",
        nargs="?",
        const=8,
        type=int,
        metavar="ROOT",
        help="Print [start,stop) counts for one root or all eight together",
    )
    parser.add_argument(
        "--time", type=int, default=pack.d, help="Step along the path to --goal"
    )
    args = parser.parse_args()
    if args.goal is not None:
        if not (0 <= args.goal < pack.base and 0 <= args.time <= pack.d):
            parser.error(f"Need 0 <= K < {pack.base} and 0 <= time <= {pack.d}")
        i, q = trace(pack, args.goal, args.time)
        print("root", i, "time", args.time, "i", q[0], "j", q[1])
    elif args.lookup:
        i, x, y = args.lookup
        if i not in range(8):
            parser.error("Root out of range")
        found = pack.lookup(i, (x, y))
        if found is None:
            print("absent")
        else:
            d, k = found
            print("time", d, "goal", k if k is not None else "-")
    else:
        if not 0 <= args.layers <= 8:
            parser.error("Root out of range")
        roots = pack.roots if args.layers == 8 else [pack.roots[args.layers]]
        for interval in profile(pack, roots):
            print(*interval)


if __name__ == "__main__":
    main()
