"""Generate the finite search without reading any target scores."""

from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from itertools import product
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from examples import FACES, ROOTS, ROWS, TRUNK, near, old_sites

SRC = Path(__file__).resolve().parent


@lru_cache(None)
def bare_ranges():
    # For an upper bound on M alone, delete old targets, then prune.
    # There are no optional arms on this side, so ROOTS includes every
    # start here. A path may also begin on the other side.
    sites = {
        v for row in ROWS[1::2] for v in row if (v[0] > 2 or v[1] > 2) and v not in TRUNK
    } - {(16, 0)}
    adj = {v: near(v) & sites for v in FACES if near(v).isdisjoint(TRUNK)}

    def step(corners):
        return set().union(*(a for a in adj.values() if a & corners))

    ends = set().union(*(a for v, a in adj.items() if v not in old_sites()))
    b = {1: ends}
    for k in range(2, 9):
        b[k] = step(b[k - 1])
    return b, step


def arms(r):
    return {(2 * r + dx, (15 - 2 * r) * y) for dx in (-2, 2) for y in (4, 6)}


def sequence(r, lower, faces):
    # The order only affects time and space. Check it against the full set.
    if not lower:

        def key(f):
            x, y = f
            band = y if y <= 5 and (x != r or y == 4) else 6
            return band, x + y if x != r else 30, -y

        order = sorted(faces, key=key)
    else:
        order = []
        for x in range(r + 1, 16):
            edge = min(x - r + 5, 8) if x <= 11 else min(x - 3, 10)
            order.extend((x, y) for y in range(10, edge - 1, -1))
        partial = set(order)
        order += [
            (x, y) for y in range(9, 5, -1) for x in range(r + 1, 16) if (x, y) not in partial
        ]
        order += [(r + 1, 5), (r + 2, 5), (r + 1, 4)]
        order += sorted(faces - set(order), key=lambda f: (-f[1], f[0]))
    assert sorted(order) == sorted(faces)
    return order


def task(side, lower, case, mode="normal"):
    # The right upper panel is translated one column to use the same
    # coordinates as the left. verify.py checks coverage of all legal cells.
    shift = 0 if lower else 8 - side
    r = side + shift
    sign = 15 - 2 * side
    # x = i/2, y = abs(j)/2.  The top can be translated to r=8.
    assert (lower and r in (7, 8)) or (not lower and r == 8)
    grid = list(product(range(1, 15), range(1, 10)))
    xs = range(r + 1, 16) if lower else range(2, r + 1)
    faces = {(x, y) for x in xs for y in range(2, 11) if x not in (r, r + 1) or y > 3}
    order = sequence(r, lower, faces)
    free = {
        t
        for x, y in faces
        for t in product((x - 1, x), (y - 1, y))
        if t in grid and t[0] >= (r if lower else 2)
    }

    masks = dict.fromkeys(grid, 1)
    for x, y in free:
        # Distance to the nearest possible 9, allowing all other 9s as well.
        distance = max(1, x - 9 if lower else 7 - x, 2 - y, y - 3)
        masks[x, y] = (1 << (10 - distance)) - 1
    masks[r, 3] = 1 << 9
    for y in (2, 3):
        masks[r + (1 if lower else -1), y] |= 1 << 9
    if case == 0:
        masks[r, 4] = 1 << 8
    elif case == 1:
        masks[r, 4] = 1
    else:
        assert case == 2
        masks[r, 4] = 254  # 1..7
        masks[r, 5] = 1
        # This face contains both 9 and a positive label below 8.
        order.remove((r + int(lower), 4))

    if lower and r == 7:
        for x in range(12, 15):
            for y in range(1, 10):
                distance = min(x - 8, max(x - 9, y + 2))
                masks[x, y] &= (1 << (10 - distance)) - 1
    kinds = {}
    for x, y in order:
        v = (2 * (x - shift) - 1, (2 * y - 1) * sign)
        if v in old_sites():
            kinds[x, y] = 1

    if mode == "bare":
        back, step = bare_ranges()
        # Keep all optional starts on the other side.
        starts = ROOTS | arms(15 - side)
        reach = {9: starts}
        for k in range(8, 0, -1):
            reach[k] = step(reach[k + 1])
        for x, y in grid:
            mask = masks[x, y]
            if not mask & (mask - 1):
                continue
            v = 2 * (x - shift), 2 * sign * y
            for k in range(1, 10):
                if v not in reach[k] or (k < 9 and v not in back[k]):
                    mask &= ~(1 << k)
            if mask == 1 and ((lower and y == 1) or (x == r and y > 4)):
                # Leave room for the usual flags on both cuts.
                mask = 5
            masks[x, y] = mask
    elif mode in ("A", "B"):
        assert side == 8 and not lower
        for z in [(5, 1), (5, 2), (6, 1), (6, 2), (7, 1)]:
            masks[z] = 1
        if mode == "B":
            masks[5, 3] = masks[7, 2] = 1
        for x in range(5, 8):
            if x > 5 or mode == "A":
                kinds[x, 2] = 2
            if mode == "B":
                kinds[x, 3] = 2
    else:
        assert mode == "normal"
    return (
        f"{r} {int(lower)} {len(order)}\n"
        + " ".join(str(masks[v]) for v in grid)
        + "\n"
        + "".join(f"{x} {y}\n" for x, y in order)
        + f"{int(mode == 'bare')} {len(kinds)}\n"
        + "".join(f"{x} {y} {v}\n" for (x, y), v in sorted(kinds.items()))
    )


def compute(folder, jobs=1, families=("bare", "normal", "bend"), cleanup=True):
    def run(tool, *args, data=None, split=False):
        p = subprocess.run(
            ["./" + tool, *map(str, args)],
            input=data,
            capture_output=True,
            text=True,
            cwd=folder,
        )
        if split and p.returncode == 2 and p.stderr.strip() == "overflow":
            return None
        if p.returncode:
            raise RuntimeError((tool, args, p.returncode, p.stderr))
        return p.stdout

    def combine(stage, target, inputs):
        print(run("combine", stage, target, *inputs), end="", flush=True)
        if cleanup:
            for f in inputs:
                (folder / f).unlink()

    for family in families:
        assert family in ("normal", "bend", "bare")
        for r in (8,) if family == "bend" else (8, 7):
            halves = []
            for c in range(3):
                tag = f"{family}{r}{c}"
                inputs = []
                for mode in ("A", "B") if family == "bend" else (family,):
                    filename = "upper" + mode + str(r) + str(c)
                    bits = {
                        "normal": (26, 27, 27),
                        "bare": (25, 25, 25),
                        "A": (26, 27, 26),
                        "B": (25, 25, 25),
                    }[mode][c]
                    data = task(r, 0, c, mode)
                    print(run("scan", "-", filename, bits, 1, 0, data=data), end="", flush=True)
                    inputs.append(filename)
                cut = "cut" + tag
                combine("top", cut, inputs)
                mask = task(r, 1, c, "bare" if family == "bare" else "normal")
                if family == "bare":
                    mod = 1 if r == 8 else (2, 4, 4)[c]
                    bits = 25 if r == 8 else 26
                else:
                    mod = (
                        (24, 36, 28) if r == 7 else (3, 5, 8) if family == "bend" else (3, 4, 6)
                    )[c]
                    bits = 26

                def block(m, b):
                    filename = f"lower{tag}-{m}-{b}"
                    result = run("scan", cut, filename, bits, m, b, data=mask, split=True)
                    if result is None:
                        assert m < 4096, "Increase table capacity"
                        return block(2 * m, b) + block(2 * m, b + m)
                    print(result, end="", flush=True)
                    return [filename]

                with ThreadPoolExecutor(jobs) as pool:
                    parts = sum(pool.map(lambda j: block(mod, j), range(mod)), [])
                halves.append("half" + tag)
                combine("bottom", halves[-1], parts)
                if cleanup:
                    (folder / cut).unlink()
            combine("bottom", family + str(r), halves)


def joins(folder):
    paths = []
    for mode, l, r in [
        ("straight", "normal8", "normal7"),
        ("bend", "bend8", "normal7"),
        ("new", "bare8", "normal7"),
        ("new", "normal8", "bare7"),
        ("new", "bare8", "bare7"),
    ]:
        result = subprocess.run(
            ["./seam", l, r, mode], cwd=folder, text=True, capture_output=True, check=True
        )
        print("Join", l, r, mode, flush=True)
        lines = result.stdout.splitlines()
        print(*lines[:2], sep="\n", flush=True)
        if mode == "new":
            assert len(lines) == 3 and lines[-1].startswith("limit ")
            yield int(lines[-1].split()[1])
        else:
            bound = []
            for row in lines[2:]:
                if row.startswith("path "):
                    paths.append(tuple(map(int, row.split()[1:])))
                else:
                    bound.append(tuple(map(int, row.split())))
            assert bound and all(i == m for i, (m, _) in enumerate(bound))
            yield [e for _, e in bound]

    yield sorted(paths)


def search(jobs):
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        for tool in ("scan", "combine", "seam"):
            subprocess.run(
                ["c++", "-O3", "-std=c++17", SRC / (tool + ".cpp"), "-o", folder / tool],
                check=True,
            )
        compute(folder, jobs)
        return tuple(joins(folder))
