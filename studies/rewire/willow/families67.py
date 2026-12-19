"""Exact open-cell families for all candidates. Keep the distance of (16,2) free."""

from collections import Counter

from pool import candidates

# isort: split
import family
from model import CELLS, INDEX, N, bits, domains, rules


class Builder(family.Builder):
    def component(self, key, clauses):
        if not clauses:
            return super().component(key, clauses)
        if (key, clauses) in self.memo:
            return self.memo[key, clauses]
        # As in ember, but branch from the center line outward. A missing old
        # goal can leave both halves free while still linking their clocks.
        grade = Counter()
        for row in clauses:
            for v, _ in row:
                grade[v] += 60 // len(row)

        def priority(pair):
            v, m = pair
            return -abs(CELLS[v][1]), -m.bit_count(), grade[v]

        v, m = max(key, key=priority)
        children = []
        for b in bits(m):
            values = dict(key)
            values[v] = b
            rest = family.reduce_tests(values, clauses)
            if rest is not None:
                children.append(self.combine(values, rest))
        answer = self.fold(children, True)
        self.memo[key, clauses] = answer
        return answer


def compile_all():
    builder = Builder()
    families = []
    for j, (t, z) in enumerate(candidates(), 1):
        d = domains(z)
        assert d[INDEX[16, 2]] == 1 << t
        families.append(builder.build(d, rules(d)))
        if j % 500 == 0:
            print("compiled", j, flush=True)
    builder.memo.clear()
    nodes, roots = family.prune(builder.nodes, {67: families})
    return nodes, roots[67]


def counts(nodes, roots):
    ways = [1] * (N + 1)
    lo = [0] + [1 << j for j in range(N)]
    hi = lo[:]
    for j, row in enumerate(nodes, N + 1):
        a, b = row[:2]
        assert 0 <= a < j and 0 <= b < j and a != b
        if len(row) == 3:
            ways.append(ways[a] + ways[b])
            lo.append(lo[a] & lo[b])
        else:
            assert not hi[a] & hi[b]
            ways.append(ways[a] * ways[b])
            lo.append(lo[a] | lo[b])
        hi.append(hi[a] | hi[b])
    amounts = Counter()
    for r, (t, z) in zip(roots, candidates(), strict=True):
        amounts[t + 1, len(z) - 67] += ways[r]
    return amounts, [(lo[r], hi[r]) for r in roots]
