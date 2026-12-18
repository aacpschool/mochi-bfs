"""Reconstruct 96 reference sets and run BFS on each equality witness."""
from collections import deque
from functools import lru_cache
from itertools import product
import json
from pathlib import Path

if not __debug__:
    raise RuntimeError("Enable assertions")

ROOT = Path(__file__).resolve().parent
OPTIONS = [(u, d) for d in range(4) for u in range(4) if not (u & d & 2)]
ROWS = [[(i, j) for j in range(-19, 20) if (i-j) % 2 == 0] for i in range(1, 30)]
EARLY = {(i, 0) for i in range(2, 16, 2)} | {(16, -2), (14, 2)}
TRUNK = EARLY | {(16, -4), (14, 4)}
ROOTS = {(16, -6), (14, 6)}
FACES = {p for row in ROWS[::2] for p in row if p[0] > 1 or p[1] > 2}

def near(v):
    i, j = v
    return {(i+a, j+b) for a, b in product((-1, 1), repeat=2)}


def extra(side, a):
    return {(14-2*side+4*h, (2*side-1)*y)
            for h, opt in enumerate(OPTIONS[a])
            for bit, y in enumerate((6, 4)) if opt >> bit & 1}


def cost(a):
    u, d = OPTIONS[a]
    return int(u != 0) + (0, 2, 2, 3)[d]


def gain(i, j):
    return int(j == 11 or (i in (10, 11) and j in (5, 6, 7, 10)))


def assemble(row):
    k = {(i, 0): 19-i//2 for i in range(2, 16, 2)}
    k.update({(16, -2): 11, (14, 2): 11, (16, -4): 10, (14, 4): 10})
    assert len(row) == 266
    for v, c in zip((p for r in ROWS[1::2] for p in r), row):
        if c != '0':
            assert v not in k and '1' <= c <= '9'
            k[v] = int(c)
    p = set(k) | {(1, -1)}
    for v in FACES:
        levels = {k[t] for t in near(v) if t in k}
        if levels and (levels == {1} or max(levels)-min(levels) == 1):
            p.add(v)
    return p


def check(p, i, j, deficit=0):
    assert {z for z in p if z[0] <= 2 and z[1] <= 2} == {(1, -1), (2, 0)}
    assert all(0 < a < 30 and abs(b) < 20 and (a-b) % 2 == 0 for a, b in p)
    cells = {((a+b)//2, (a-b)//2) for a, b in p}
    dist = {(0, 0): 0}
    todo = deque(dist)
    while todo:
        x, y = todo.popleft()
        for z in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
            if z in cells and z not in dist:
                dist[z] = dist[x, y]+1
                todo.append(z)
    assert len(dist) == len(p)+1 and max(dist.values()) == 37
    d = {(x+y, x-y): t for (x, y), t in dist.items()}

    def layer(t):
        return {v for v in d if d[v] == t}

    assert all(d[v] < 18 for v in EARLY)
    assert layer(18) == TRUNK - EARLY
    assert layer(20) == ROOTS | extra(0, i) | extra(1, j)
    end = layer(37)
    assert len(end) == 131-cost(i)-cost(j)+gain(i, j)-deficit
    return end


def diagram(p):
    return ''.join(''.join('#' if v in p else '.' for v in row)+'\n' for row in ROWS)


@lru_cache(None)
def old_sites():
    # The 96 sets in study 078, rechecked without trusting the labels.
    left, right = json.loads((ROOT / 'old.json').read_text())
    sets = set()
    for a, b in product(left, right):
        assert len(a) == len(b) == 126
        # Values A and B mark the fixed early branches. assemble() inserts them.
        row = ''.join(a[x:x+9]+'0'+b[x:x+9] for x in range(0, 126, 9))
        p = assemble(row.replace('A', '0').replace('B', '0'))
        sets.add(frozenset(check(p, 0, 0)))
    assert len(sets) == 96
    union = frozenset.union(*sets)
    assert len(union) == 143
    return union


def read(name='boards.txt'):
    rows = {}
    for line in (ROOT / name).read_text().splitlines():
        a, b, m, row = line.split()
        key = (int(a), int(b), int(m))
        assert key not in rows
        rows[key] = row
    return rows


def examples():
    union = old_sites()
    expected = set(product((3, 7), (3, 7, 11))) | {(11, 7)}
    possible = {}
    for i, j in product(range(12), repeat=2):
        added = extra(0, i) | extra(1, j)
        blocked = union & set().union(*(near(t) for t in added))
        difference = len(blocked) - cost(i) - cost(j) + gain(i, j)
        assert difference <= 4 and (difference == 4) == ((i, j) in expected)
        if difference == 4:
            possible[i, j] = set()
    rows = read()
    for (i, j, m), row in rows.items():
        p = assemble(row)
        end = check(p, i, j)
        added = extra(0, i) | extra(1, j)
        blocked = union & set().union(*(near(t) for t in added))
        assert not blocked & end
        e = 131 - len(blocked) - len(end & union)
        assert len(end - union) == m == e + 4
        possible[i, j].add(m)
        if (i, j, m) == (7, 7, 35):
            assert diagram(p) == (ROOT / 'last.txt').read_text()
    page = (ROOT / 'wharf.html').read_text(encoding='utf-8')
    data = json.loads(page.split('<script type="application/json" id="data">')[1].split('</script>')[0])
    assert data['boards'] == {'%d/%d/%d' % key: text for key, text in rows.items()}
    assert data['old'] == sorted(i*41+j+20 for i, j in union)
    assert len(rows) == 85
    more = read('plus.txt')
    assert set(more) == {(7, 7, m) for m in range(36, 41)}
    assert data['more'] == {'%d/%d/%d' % key: text for key, text in more.items()}
    for (i, j, m), row in more.items():
        p = assemble(row)
        end = check(p, i, j, deficit=1)
        blocked = union & set().union(*(near(t) for t in extra(0,i) | extra(1,j)))
        assert len(end - union)==m and 131-len(blocked)-len(end & union)==m-3
        if m == 40:
            assert diagram(p)==(ROOT / 'forty.txt').read_text()
    all_m = set().union(*possible.values())
    assert all_m == {4} | set(range(8, 36)) and (7, 7, 35) in rows
    print('Verified 96 reference sets and 143 old sites.')
    print('Four-neighbour BFS witnesses:', len(rows))
    print('Achieved e:', *sorted(m-4 for m in all_m))
    print('One point below maximum: 36 37 38 39 40')
    return possible


if __name__ == '__main__':
    examples()
