"""For each support of the four exits, test for neighbors that spoil a switch."""

from collections import Counter, deque
from itertools import product

from fence import bridges
from prefix import HERE
from problem import domains, encode, near, ports, problem
from run import scan


def geometry(c):
    pairs = bridges(c)
    between = set().union(*pairs.values())
    ends = ports(c, 15) | {(20, -14), (26, -14), (26, 14), (16, c - 16)}
    off = set().union(*(near(v) for v in between)) - ends
    assert len(ends) == 8 and len(off) == 16
    for p, pair in pairs.items():
        for q in pair:
            assert p in near(q) and len(near(q) & ends) == 2
    goals = {
        (x, y + s)
        for x, y in [(19, -14), (27, -14), (27, 14), (15, c - 16), (25, -14), (25, 14)]
        for s in (-3, 3)
    }
    assert len(goals) == 12 and all(near(q) & goals for q in off)
    return goals, off


def stress(c):
    values, faces = domains(c, 15)
    _, order, groups = problem(c, 15)
    goals, off = geometry(c)
    marks = {((x + 1) // 2, (y + 31) // 2): 2 for x, y in goals}
    data = encode(20, (c + 30) // 2 - 1, 9, values, faces, marks)
    tests = []
    for x, y in sorted(off):
        p = x // 2, 15 + y // 2
        assert values[p] & 2
        tests.append(f"{p[0]} {p[1]} -1")
    return data + str(len(tests)) + "\n" + "\n".join(tests) + "\n", order, groups


def graph():
    # One bit per bridge, two consecutive bits per exit.
    all_choices = {
        sum(a << (2 * i) for i, a in enumerate(choice))
        for choice in product((1, 2, 3), repeat=4)
    }
    assert len(all_choices) == 81
    counts = Counter(v.bit_count() for v in all_choices)
    assert counts == {4: 16, 5: 32, 6: 24, 7: 8, 8: 1}
    edges = diameter = 0
    for start in all_choices:
        D = {start: 0}
        todo = deque([start])
        while todo:
            v = todo.popleft()
            for i in range(8):
                u = v ^ (1 << i)
                if u not in all_choices:
                    continue
                if v == start:
                    edges += 1
                if u not in D:
                    D[u] = D[v] + 1
                    todo.append(u)
        assert len(D) == 81 and all(
            D[q] == (q ^ start).bit_count() for q in all_choices
        )
        diameter = max(diameter, max(D.values()))
    assert (edges, diameter) == (432, 8)
    print("switches", len(all_choices), edges // 2, diameter)


def verify(exe, frame):
    rows = [
        tuple(map(int, line.split()))
        for line in (HERE / "switches.txt").read_text().splitlines()
    ]
    assert [q[0] for q in rows] == [30, 32]
    for want in rows:
        c = want[0]
        if frame and frame != c:
            continue
        answer, stats, _ = scan(exe, *stress(c), 26)
        assert answer == ((272, 235, 0) if c == 30 else (281, 242, 0))
        assert (c, *answer, *stats) == want
        print("switch test", *want, flush=True)
