"""Generate the finite search without reading any target scores."""

import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from itertools import product
from pathlib import Path

from frame38 import FACES, ROOTS, ROWS, TRUNK, near, old_sites

SRC = Path(__file__).resolve().parent


@lru_cache(None)
def bare_ranges():
    # For an upper bound on M alone, delete old targets, then prune.
    # There are no optional arms on this side, so ROOTS includes every
    # start here. A path may also begin on the other side.
    sites = {
        v
        for row in ROWS[1::2]
        for v in row
        if (v[0] > 2 or v[1] > 2) and v not in TRUNK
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
            (x, y)
            for y in range(9, 5, -1)
            for x in range(r + 1, 16)
            if (x, y) not in partial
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


def compute(folder, jobs=1, focus=False, *, merge_right=True):
    def run(tool, *args, data=None, split=False):
        p = subprocess.run(
            ["./" + tool, *map(str, args)],
            input=data,
            capture_output=True,
            check=False,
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
        for f in inputs:
            (folder / f).unlink()

    ford = SRC.parents[1] / "ford"
    compiler = ["c++", "-I", ford, "-O3", "-std=c++17"]
    exe = "count" if focus else "scan"
    for name in ["combine", "scan"]:
        source = ford if name == "combine" else SRC
        flags = ["-DCOUNT_OLD_ONLY"] if focus and name == "scan" else []
        subprocess.run(
            compiler
            + flags
            + [
                source / (name + ".cpp"),
                "-o",
                folder / (exe if name == "scan" else name),
            ],
            check=True,
        )

    def lower_parts(tag, cut, lower, mod):
        def block(m, b):
            name = f"lower{tag}-{m}-{b}"
            result = run(exe, cut, name, 26, m, b, data=lower, split=True)
            if result is None:
                assert m < 4096, "Increase table capacity"
                return block(2 * m, b) + block(2 * m, b + m)
            print(result, end="", flush=True)
            return [name]

        with ThreadPoolExecutor(jobs) as pool:
            return [
                name
                for batch in pool.map(lambda j: block(mod, j), range(mod))
                for name in batch
            ]

    # Keep P=2 and P=6 at extraction time. All three right cases
    # together give the normal7 frontier used by both directions.
    # The left side keeps the three C cases separate.
    for side in (8,) if focus else (7, 8):
        halves = []
        for c in (1,) if focus else range(3):
            tag = (
                ("focus" if focus else "normal" if side == 7 else "bend")
                + str(side)
                + str(c)
            )
            inputs = []
            for mode in ("normal",) if side == 7 else ("A", "B"):
                name = "upper" + mode + str(side) + str(c)
                bits = {"normal": (26, 27, 27), "A": (26, 27, 26), "B": (25, 25, 25)}[
                    mode
                ][c]
                print(
                    run(exe, "-", name, bits, 1, 0, data=task(side, 0, c, mode)),
                    end="",
                    flush=True,
                )
                inputs.append(name)
            cut = "cut" + tag
            combine("top", cut, inputs)
            lower = task(side, 1, c)
            mod = ((24, 36, 28) if side == 7 else (3, 5, 8))[c]

            parts = lower_parts(tag, cut, lower, mod)
            halves.append("half" + tag)
            combine("bottom", halves[-1], parts)
            (folder / cut).unlink()
        if side == 7 and merge_right:
            combine("bottom", "normal7", halves)
