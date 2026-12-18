"""Check every attainable equality case. Use --examples to skip the large search."""
from argparse import ArgumentParser
from itertools import product
from examples import FACES, ROOTS, ROWS, TRUNK, examples, extra, gain, near, old_sites
from search import search, task


def geometry():
    # Independently list the centers in the original slanted coordinates.
    sites = {v for row in ROWS[1::2] for v in row
             if (v[0] > 2 or v[1] > 2) and v not in TRUNK}
    centers = {v: near(v) & sites for v in FACES if near(v).isdisjoint(TRUNK)}
    assert [v for v in centers if (16, 0) in centers[v]] == [(17, 1)]
    sites.remove((16, 0))
    assert {v for v in sites if not v[1]} == {(i, 0) for i in range(18, 30, 2)}
    sources = ROOTS | set().union(*(extra(s, i) for s, i in product(range(2), range(12))))

    # Reachability bound. Allow every starting point and ignore all blocking.
    reached = {9: sources}
    for k in range(8, 0, -1):
        reached[k] = sites & set().union(*(c for c in centers.values() if c & reached[k+1]))
    for x in range(9, 15):
        for k, domain in reached.items():
            if (2*x, 0) in domain:
                assert k <= min(7, 9-max(2, x-9))

    for s, r in enumerate((8, 7)):
        sign = 2*s-1
        turn = (2*r, 8*sign)
        fifth = (2*r, 10*sign)
        assert {v for v in centers if turn in centers[v]} == near(turn)
        for v in near(turn):
            if abs(v[1]) == 7:
                assert centers[v] & ROOTS
            else:
                assert fifth in centers[v] and not centers[v] & sources
        for lower in (False, True):
            shift = 0 if lower else 8-r
            for case in range(3):
                spec = task(r, lower, case).splitlines()
                masks = dict(zip(product(range(1, 15), range(1, 10)),
                                 map(int, spec[1].split())))
                size = int(spec[0].split()[2])
                faces = [tuple(map(int, row.split())) for row in spec[2:2+size]]
                old = {tuple(map(int, row.split())) for row in spec[2+size:]}
                assert old <= set(faces)
                assert len(set(faces)) == len(faces) == int(spec[0].split()[2])
                # The translated upper board may include extra sites on its edge.
                for (i, j), corners in centers.items():
                    if sign*j <= 0 or (i > 2*r) != lower:
                        continue
                    x, y = (i+1)//2, (abs(j)+1)//2
                    if y == 1:
                        assert lower and r+2 <= x <= 15 and (i, j) in old_sites()
                        continue
                    if case == 2 and (x, y) == (r+int(lower), 4):
                        continue
                    assert (x+shift, y) in faces
                    assert ((x+shift, y) in old) == ((i, j) in old_sites())
                    for p in corners & sites:
                        a, b = p[0]//2+shift, abs(p[1])//2
                        assert a in (x-1+shift, x+shift) and b in (y-1, y)
                        if p in ROOTS or p == (2*r-2, 6*sign):
                            expect = 1 << 9
                        elif p == turn:
                            expect = (256, 1, 254)[case]
                        elif case == 2 and p == fifth:
                            expect = 1
                        else:
                            expect = 1 + sum(1 << k for k in reached if p in reached[k])
                        assert masks[a, b] & expect == expect, (s, lower, case, p)
        actual = {(i+1)//2 for i, j in centers if j == sign}
        assert actual == set(range(r+2, 16))
    print('Checked both cuts, all three cases and label ranges from the original grid.')


def confirm(report, witnesses):
    found = {}
    assert report.startswith('keys ')
    for line in report.splitlines()[4:]:
        name, a, b, key, score, mark, *ms = line.split()
        i, j = int(a), int(b)
        assert (name, key, mark) == ('pair', 'cap', 'M')
        assert (i, j) not in found and int(score) == 131+gain(i, j)
        found[i, j] = set(map(int, ms))
    assert found == witnesses, (found, witnesses)
    print('All seven sets match exactly.')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--examples', action='store_true')
    parser.add_argument('--jobs', type=int, default=1, help='concurrent lower scans')
    args = parser.parse_args()
    witnesses = examples()
    geometry()
    if not args.examples:
        report = search(args.jobs)
        print(report, end='')
        confirm(report, witnesses)


if __name__ == '__main__':
    main()
