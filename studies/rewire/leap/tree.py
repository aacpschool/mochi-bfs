"""Keep the same connectivity at every batch size for any allowed set of scores."""

from collections import Counter, defaultdict, deque
from itertools import combinations


def subsets(labels):
    for k in range(1, len(labels) + 1):
        yield from combinations(labels, k)


def tree(vertices, allowed, edges):
    """Kruskal in an induced subgraph. Edges are sorted by cost."""
    parent = {i: i for i, v in enumerate(vertices) if v.m in allowed}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    out = []
    for cost, i, j in edges:
        if i not in parent or j not in parent:
            continue
        u, v = find(i), find(j)
        if u != v:
            parent[u] = v
            out.append((cost, i, j))
            if len(out) + 1 == len(parent):
                break
    assert len(out) + 1 == len(parent)
    return out


def path(edges, start, end):
    adj = defaultdict(list)
    for cost, i, j in edges:
        adj[i].append((j, cost))
        adj[j].append((i, cost))
    prev = {start: None}
    q = deque([start])
    while q:
        u = q.popleft()
        for v, c in adj[u]:
            if v not in prev:
                prev[v] = (u, c)
                q.append(v)
    out = []
    while end != start:
        u, c = prev[end]
        out.append((u, end, c))
        end = u
    return out[::-1]


def levels(t):
    n = len(t) + 1
    out = {1: n}
    for d, k in sorted(Counter(w for w, _, _ in t).items()):
        n -= k
        out[d] = n
    return out
