"""Build the three interfaces and optimize the two sides of the frame."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from examples import old_sites

SRC = Path(__file__).resolve().parent


def sequence(r, lower, faces):
    # The order only affects time and space. Check it against the full set.
    if not lower:
        def key(f):
            x, y = f
            band = y if y <= 5 and (x != r or y == 4) else 6
            return band, x+y if x != r else 30, -y
        order = sorted(faces, key=key)
    else:
        order = []
        for x in range(r+1, 16):
            edge = min(x-r+5, 8) if x <= 11 else min(x-3, 10)
            order.extend((x, y) for y in range(10, edge-1, -1))
        partial = set(order)
        order += [(x, y) for y in range(9, 5, -1) for x in range(r+1, 16)
                  if (x, y) not in partial]
        order += [(r+1, 5), (r+2, 5), (r+1, 4)]
        order += sorted(faces-set(order), key=lambda f: (-f[1], f[0]))
    assert sorted(order) == sorted(faces)
    return order


def task(side, lower, case):
    r = side if lower else 8
    # x = i/2, y = abs(j)/2.  The top can be translated to r=8.
    assert (lower and r in (7, 8)) or (not lower and r == 8)
    grid = list(product(range(1, 15), range(1, 10)))
    xs = range(r+1, 16) if lower else range(2, r+1)
    faces = {(x, y) for x in xs for y in range(2, 11)
             if x not in (r, r+1) or y > 3}
    order = sequence(r, lower, faces)
    free = {t for x, y in faces for t in product((x-1, x), (y-1, y))
            if t in grid and t[0] >= (r if lower else 2)}

    masks = dict.fromkeys(grid, 1)
    for x, y in free:
        # Distance to the nearest possible 9, allowing all other 9s as well.
        distance = max(1, x-9 if lower else 7-x, 2-y, y-3)
        masks[x, y] = (1 << (10-distance)) - 1
    masks[r, 3] = 1 << 9
    for y in (2, 3):
        masks[r+(1 if lower else -1), y] |= 1 << 9
    if not lower:
        masks[r-1, 3] = 1 << 9  # All three options have the outer corner.
    if case == 0:
        masks[r, 4] = 1 << 8
    elif case == 1:
        masks[r, 4] = 1
    else:
        assert case == 2
        masks[r, 4] = 254  # 1..7
        masks[r, 5] = 1
        # This face contains both 9 and a positive label below 8.
        order.remove((r+int(lower), 4))
    # Right top is translated up by one in x. Translate its old sites too.
    shift = r - side
    old = sorted(((i+1)//2 + shift, (abs(j)+1)//2) for i, j in old_sites()
                 if j*(15-2*side) > 1 and ((i+1)//2 > side) == lower)
    return (f'{r} {int(lower)} {len(order)}\n'
            + ' '.join(str(masks[t]) for t in grid) + '\n'
            + ''.join(f'{x} {y}\n' for x, y in order)
            + ''.join(f'{x} {y}\n' for x, y in old))


def compute(folder, jobs):
    def run(*args, data=None, split=False):
        p = subprocess.run(args, cwd=folder, input=data, text=True, capture_output=True)
        if split and p.returncode == 2 and p.stderr.strip() == 'overflow':
            return None
        if p.returncode:
            raise RuntimeError((args, p.returncode, p.stderr))
        return p.stdout

    def join(name, inputs, top=False):
        print(run('./combine', 'top' if top else 'low', name, *inputs), end='', flush=True)
        for x in inputs:
            (folder / x).unlink()

    def block(case, r, m, b):
        out = f'part-{r}-{case}-{m}-{b}'
        result = run('./scan', f'cut{r}-{case}', out, '26', str(m), str(b),
                     data=task(r, True, case), split=True)
        if result is None:
            # b mod m is the disjoint union of b and b+m mod 2m.
            assert m < 256
            return block(case, r, 2*m, b) + block(case, r, 2*m, b+m)
        return [(out, result)]

    for stem in ('scan', 'combine', 'seam'):
        run('g++', '-std=c++17', '-O3', str(SRC / f'{stem}.cpp'), '-o', stem)
    with ThreadPoolExecutor(jobs) as workers:
        for r in (8, 7):
            for c in range(3):
                print(run('./scan', '-', 'top', '26', '1', '0',
                          data=task(r, False, c)), end='', flush=True)
                join(f'cut{r}-{c}', ['top'], top=True)
                m = (10, 12, 14)[c] if r == 7 else (1, 1, 4)[c]
                pairs = [(m, b) for b in range(m)]
                if (r, c) == (7, 0):
                    pairs = [(20, 0), (20, 10)] + pairs[1:]
                if (r, c) == (7, 1):
                    pairs = [(48, 0), (48, 24), (24, 12), (12, 1), (24, 2),
                             (24, 14)] + pairs[3:]
                period = max(d for d, _ in pairs)
                assert all(0 <= b < d and not period % d for d, b in pairs)
                assert all(sum(x % d == b for d, b in pairs) == 1 for x in range(period))
                inputs = []
                for group in workers.map(lambda pair: block(c, r, *pair), pairs):
                    for name, stats in group:
                        print(stats, end='', flush=True)
                        inputs.append(name)
                join(f'side{r}-{c}', inputs)
            join(f'side{r}', [f'side{r}-{c}' for c in range(3)])
    return run('./seam', 'side8', 'side7')


def search(jobs=1):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with TemporaryDirectory() as td:
        return compute(Path(td), jobs)
