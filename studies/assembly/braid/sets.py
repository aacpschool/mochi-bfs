"""Count distinct sets by a zero-suppressed decision diagram (ZDD).

0 denotes the empty family, 1 denotes the family containing the empty set.
The two children of (i, lo, hi) contain sets omitting i and sets with i
removed from them. Children are created before parents.
"""


class Sets:
    def __init__(self, size):
        self.size = size
        self.rows = [(size, 0, 0), (size, 0, 0)]
        self.index = {}
        self.count = [0, 1]
        self.cache = [{}, {}]

    def make(self, v, l, h):
        if h == 0:
            return l
        key = v, l, h
        k = self.index.get(key)
        if k is not None:
            return k
        assert self.rows[l][0] > v and self.rows[h][0] > v
        k = len(self.rows)
        self.index[key] = k
        self.rows.append(key)
        self.count.append(self.count[l] + self.count[h])
        return k

    def singleton(self, ids):
        s = 1
        for v in sorted(ids, reverse=True):
            s = self.make(v, 0, s)
        return s

    def apply(self, a, b, product):
        # The alternatives of a node use union. The factors of one
        # alternative occupy disjoint sites, so use the Cartesian product.
        # A stack avoids a Python recursion limit on grids of thousands of cells.
        cache = self.cache[product]
        stack = [(a, b)]
        while stack:
            x, y = stack[-1]
            key = x, y
            if key in cache:
                stack.pop()
                continue
            if product:
                if x < 2 or y < 2:
                    cache[key] = 0 if x == 0 or y == 0 else max(x, y)
                    continue
            elif x == 0 or y == 0 or x == y:
                cache[key] = max(x, y)
                continue
            i, l, h = self.rows[x]
            j, u, v = self.rows[y]
            if i < j:
                low = l, y
                high = (h, y) if product else None
                top = h
            elif i > j:
                low = x, u
                high = (x, v) if product else None
                top = v
            else:
                assert not product
                low = l, u
                high = h, v
            if low not in cache:
                stack.append(low)
            elif high is not None and high not in cache:
                stack.append(high)
            else:
                cache[key] = self.make(
                    min(i, j), cache[low], top if high is None else cache[high]
                )
        return cache[a, b]

    def compact(self, live):
        keep = set(live)
        for i in range(len(self.rows) - 1, 1, -1):
            if i in keep:
                keep.update(self.rows[i][1:])
        rows = self.rows
        self.__init__(self.size)
        rep = {0: 0, 1: 1}
        for i in sorted(keep - {0, 1}):
            v, l, h = rows[i]
            rep[i] = self.make(v, rep[l], rep[h])
        return rep

    def range(self, root):
        # Recover mandatory and possible variables independently from the
        # final diagram by counting the sets containing each variable.
        freq = [0] * self.size
        ways = {root: 1}
        for k in range(root, 1, -1):
            if k not in ways:
                continue
            i, l, h = self.rows[k]
            freq[i] += ways[k] * self.count[h]
            for j in (l, h):
                ways[j] = ways.get(j, 0) + ways[k]
        assert ways[1] == self.count[root]
        assert all(0 < n < self.count[root] for n in freq)
        return freq
