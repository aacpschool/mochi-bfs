"""Construct both boards for every pair and run Cartesian four-neighbour BFS."""
from collections import Counter, deque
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
RIM = ({(29, j) for j in range(-19, 20, 2) if abs(j) > 1}
       | {(i, -19) for i in range(17, 29, 2)} | {(i, 19) for i in range(15, 29, 2)})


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


def read():
    halves = (ROOT / 'pairs.txt').read_text().splitlines()
    switches = {}
    for line in (ROOT / 'bends.txt').read_text().splitlines():
        pair, data = line.split()
        key = tuple(map(int, pair.split('-')))
        assert key not in switches
        switches[key] = data
    assert len(halves) == 24 and len(switches) == 20
    return halves, switches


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


def build(halves, switches, i, j, free):
    if free and (i, j) in switches:
        return assemble(switches[i, j])
    a, b = halves[i], halves[12+j]
    assert len(a) == len(b) == 126
    return assemble(''.join(a[t:t+9][::-1]+'0'+b[t:t+9] for t in range(0, 126, 9)))


def check(p, i, j, bonus):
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
    if bonus:
        middle = {(x, 0) for x in range(18, 30, 2)} & p
        if j == 11:
            assert not middle
        else:
            assert len(middle) == 3 and d[28, 0] == 36
        assert [d[v] for v in ((16, 8), (15, 9), (14, 8))] == [22, 23, 24]
    else:
        assert layer(22) == {(16, -8), (14, 8)}
    end = layer(37)
    assert RIM <= end and len(end) == 131-cost(i)-cost(j)+bonus
    return end


def diagram(p):
    return ''.join(''.join('#' if v in p else '.' for v in row)+'\n' for row in ROWS)


def old_sites():
    # The 96 sets in study 078, rechecked without trusting the labels.
    left, right = json.loads((ROOT / 'old.json').read_text())
    sets = set()
    for a, b in product(left, right):
        assert len(a) == len(b) == 126
        # Values A and B mark the fixed early branches. assemble() inserts them.
        row = ''.join(a[x:x+9]+'0'+b[x:x+9] for x in range(0, 126, 9))
        p = assemble(row.replace('A', '0').replace('B', '0'))
        sets.add(frozenset(check(p, 0, 0, 0)))
    assert len(sets) == 96
    union = frozenset.union(*sets)
    assert len(union) == 143
    return union


def examples():
    union = old_sites()
    max_difference = set()
    halves, switches = read()
    data = (ROOT / 'harbor.html').read_text().split('id="data">')[1].split('</script>')[0]
    assert json.loads(data) == {
        'pairs': halves,
        'bends': {f'{i}-{j}': row for (i, j), row in switches.items()},
        'old': sorted(i*41+j+20 for i, j in union)
    }
    counts = Counter()
    assert len(RIM) == 31
    for i, j in product(range(12), repeat=2):
        assert gain(i, j) == ((i, j) in switches)
        p = build(halves, switches, i, j, False)
        q = build(halves, switches, i, j, True)
        old = check(p, i, j, 0)
        new = check(q, i, j, gain(i, j))
        assert len(new)-len(old) == gain(i, j)
        t = 2+len(extra(0, i))+len(extra(1, j))
        counts[t, len(new)] += 1
        blocked = union & set().union(*(near(v) for v in extra(0, i) | extra(1, j)))
        assert not blocked & new
        delta = len(blocked)-cost(i)-cost(j)+gain(i, j)
        assert delta <= 4
        if delta == 4:
            max_difference.add((i, j))
        if (i, j) == (3, 11):
            assert diagram(q) == (ROOT / 'nine.txt').read_text()
            assert (len(new & union), len(new - union), len(blocked)) == (118, 9, 8)
            assert 131-len(blocked)-len(new & union) == 5
        if (i, j) == (10, 5):
            assert (len(old-new), len(new-old)) == (30, 31)
            assert diagram(p) == (ROOT / 'plain.txt').read_text()
            assert diagram(q) == (ROOT / 'across.txt').read_text()
        if (i, j) == (0, 11):
            assert diagram(q) == (ROOT / 'delay.txt').read_text()
    assert max_difference == set(product((3, 7), (3, 7, 11))) | {(11, 7)}
    print('Verified 96 reference sets, their union and an e=5, M=9 board.')
    print('Verified 144 pairs in both modes by four-neighbour BFS.')
    print('L20    pairs    maximum    attaining')
    for t in range(2, 9):
        top = max(f for a, f in counts if a == t)
        assert top == 131-max((t-1)//2, 2*t-10)
        print(f'{t:>3}{sum(v for (a, _), v in counts.items() if a == t):>9}'
              f'{top:>11}{counts[t, top]:>13}')


if __name__ == '__main__':
    examples()
