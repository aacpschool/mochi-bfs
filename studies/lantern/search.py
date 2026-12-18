"""Build the three interfaces and optimize the two sides of the frame."""

from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

SRC = Path(__file__).resolve().parent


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


def task(r, lower, c=0):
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
    # Special corners handled by the solver.
    masks[r, 3] = 1
    masks[r, 4] = 1 << c
    for y in (2, 3):
        masks[r + (1 if lower else -1), y] |= 1 << 9
    if lower and r == 7:
        # Even the nearest possible 9 needs at least six moves.
        for y in (8, 9):
            masks[14, y] &= 15
    return (
        f"{r} {int(lower)} {len(order)}\n"
        + " ".join(str(masks[t]) for t in grid)
        + "\n"
        + "".join(f"{x} {y}\n" for x, y in order)
    )


def compute(folder, jobs):
    def run(*args, data=None, split=False):
        p = subprocess.run(args, cwd=folder, input=data, text=True, capture_output=True)
        if split and p.returncode == 2 and p.stderr.strip() == "overflow":
            return None
        if p.returncode:
            raise RuntimeError((args, p.returncode, p.stderr))
        return p.stdout

    def join(name, files, top=False):
        print(run("./combine", "top" if top else "low", name, *files), end="", flush=True)
        for path in files:
            (folder / path).unlink()

    def block(r, m, b):
        name = f"low{r}-{m}-{b}"
        result = run(
            "./scan", "cut", name, "26", str(m), str(b), data=task(r, True), split=True
        )
        if result is None:
            # These two residue classes partition the input to the failed scan.
            assert m < 512
            return block(r, 2 * m, b) + block(r, 2 * m, b + m)
        return [(name, result)]

    for stem in ("scan", "combine", "seam"):
        run("g++", "-std=c++17", "-O3", str(SRC / f"{stem}.cpp"), "-o", stem)
    files = []
    for c in range(9):
        name = f"high{c}"
        print(
            run("./scan", "-", name, "27", "1", "0", data=task(8, False, c)), end="", flush=True
        )
        files.append(name)
    join("cut", files, top=True)

    with ThreadPoolExecutor(jobs) as workers:
        for r, m in [(8, 1), (7, 24)]:
            files = []
            for group in workers.map(lambda b: block(r, m, b), range(m)):
                for path, stats in group:
                    print(stats, end="", flush=True)
                    files.append(path)
            join(f"side{r}", files)
    return run("./seam", "side8", "side7")


def search(jobs):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with TemporaryDirectory() as td:
        return compute(Path(td), jobs)
