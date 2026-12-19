"""Turn one board into another while keeping its exact last layer."""

from collections import deque
from itertools import combinations, pairwise
from pathlib import Path

from classes import MOVES, RIGHT, Analysis, encode
from decode import read, unpack
from model import bfs, frame, last_layers


def shortest(edges, start, end):
    todo = deque([start])
    parent = {start: None}
    while todo:
        a = todo.popleft()
        if a == end:
            path = []
            while a != start:
                a, step = parent[a]
                path.append(step)
            return path[::-1]
        for b, w in edges.get(a, []):
            if b not in parent:
                todo.append(b)
                parent[b] = a, w
    raise ValueError("The allowed moves do not connect these boards")


def identify(z, parts, x):
    return next(i for i, u in enumerate(parts) if z.member(u, x))


def single(z, u, x, y):
    """Inside one component. Yield the XOR mask of each individual flip."""
    if x == y:
        return
    bit = 1 << z.var[u]
    a, b = int(bool(x & bit)), int(bool(y & bit))
    x, y = x & ~bit, y & ~bit
    sides = z.low[u], z.high[u]
    parts = tuple(z.components(side) for side in sides)
    start = a, identify(z, parts[a], x)
    end = b, identify(z, parts[b], y)
    if start != end:
        edges = {}
        for i, r in enumerate(parts[0]):
            for j, s in enumerate(parts[1]):
                if z.overlap(r, s):
                    edges.setdefault((0, i), []).append(((1, j), (r, s)))
                    edges.setdefault((1, j), []).append(((0, i), (r, s)))
        for r, s in shortest(edges, start, end):
            p = next((p for p in (x, y) if z.member(r, p) and z.member(s, p)), None)
            if p is None:
                p = z.bridge(r, s)
                assert p is not None
            yield from single(z, sides[a], x, p)
            yield bit
            x = p
            a ^= 1
    assert a == b
    yield from single(z, sides[a], x, y)


def permitted(x, delta):
    if delta.bit_count() == 1:
        return True
    if delta not in MOVES:
        return False
    if delta.bit_count() == 2:
        return (x & delta).bit_count() == 1
    left = encode(RIGHT[1][:1])
    return (x & delta) in (left, delta ^ left)


def crossings(z, u):
    cc = z.components(u)
    edges = {}
    for i, j in combinations(range(len(cc)), 2):
        for action in MOVES:
            if action & ~z.support(u):
                continue
            start = z.bridge(cc[i], cc[j], action)
            if start is not None:
                end = start ^ action
                assert permitted(start, action)
                assert z.member(cc[i], start) and z.member(cc[j], end)
                edges.setdefault(i, []).append((j, (start, end)))
                edges.setdefault(j, []).append((i, (end, start)))
    return edges


def generate(analysis, root, source, goal, only_single=False):
    z = analysis.z
    fixed, pieces = analysis.decompose(root)
    p = q = fixed
    for u in pieces:
        x, y = source & z.support(u), goal & z.support(u)
        p |= x
        q |= y
        if x == y:
            continue
        cc = z.components(u)
        i, j = identify(z, cc, x), identify(z, cc, y)
        if i != j:
            if only_single:
                raise ValueError("Different components under single-cell moves")
            for a, b in shortest(crossings(z, u), i, j):
                yield from single(z, u, x, a)
                yield a ^ b
                x = b
        yield from single(z, u, x, y)
    assert p == source and q == goal


def route(analysis, root, source, goal, only_single=False):
    # Erase cycles, preserving endpoints and the actual moves.
    states = [source]
    seen = {source}
    for flip in generate(analysis, root, source, goal, only_single):
        new = states[-1] ^ flip
        if new in seen:
            while states[-1] != new:
                seen.remove(states.pop())
        else:
            seen.add(new)
            states.append(new)
    assert states[-1] == goal
    return states


def check(states, last):
    for i, p in enumerate(states):
        if i:
            assert permitted(p, p ^ states[i - 1])
        assert bfs(unpack(p))[37] == last


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start", type=Path)
    parser.add_argument("end", type=Path)
    parser.add_argument(
        "--single", action="store_true", help="refuse simultaneous changes"
    )
    args = parser.parse_args()
    try:
        a, b = read(args.start), read(args.end)
        try:
            last = bfs(a)[37]
            other = bfs(b)[37]
        except AssertionError:
            raise ValueError("Invalid board") from None
        if last != other:
            raise ValueError("Different final layers")
        analysis = Analysis()
        m = len(last - frame.old_sites())
        if m not in analysis.book.groups:
            raise ValueError("Unsupported score")
        k = last_layers()[m].index(last)
        root = analysis.book.groups[m][k]
        states = route(analysis, root, encode(a), encode(b), args.single)
    except ValueError as exc:
        parser.error(str(exc))
    check(states, last)
    print(f"M {m} layer {k + 1} steps {len(states) - 1}")
    for i, (x, y) in enumerate(pairwise(states), 1):
        print(i, "close", sorted(unpack(x & ~y)), "open", sorted(unpack(y & ~x)))


if __name__ == "__main__":
    main()
