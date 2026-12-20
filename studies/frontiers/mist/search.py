"""Generate the finite search without reading any target scores."""

import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from frame38 import old_sites

SRC = Path(__file__).resolve().parent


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

    if not lower and side == 7:
        # The physical corner (2,2) violates the inlet condition.
        masks[2, 1] = 1
    if mode in ("Y", "Z", "G"):
        assert not lower and side == (7 if mode == "G" else 8)
        for x in {"Y": (6, 7), "Z": (4, 5, 6, 7), "G": (4, 5)}[mode]:
            masks[x + shift, 1] = 1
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
        + f"0 {len(kinds)}\n"
        + "".join(f"{x} {y} {v}\n" for (x, y), v in sorted(kinds.items()))
    )


def compile_tools(folder, full):
    ford = SRC.parents[1] / "ford"
    for name in ("scan", "combine", "join", "cover") if full else ("join",):
        source = ford if name == "combine" else SRC
        subprocess.run(
            [
                "c++",
                "-I",
                ford,
                "-std=c++17",
                "-O3",
                source / (name + ".cpp"),
                "-o",
                folder / name,
            ],
            check=True,
        )


def program(folder, tool, *args, data=None, split=False):
    p = subprocess.run(
        ["./" + tool, *map(str, args)],
        cwd=folder,
        input=data,
        capture_output=True,
        check=False,
        text=True,
    )
    if p.returncode == 2 and split and p.stderr.strip() == "overflow":
        return None
    if p.returncode:
        raise RuntimeError((tool, args, p.returncode, p.stderr))
    return p.stdout


def merge(folder, stage, name, parts):
    print(program(folder, "combine", stage, name, *parts).strip(), flush=True)
    for part in parts:
        (folder / part).unlink()


def upper(folder, side, c, mode):
    tag = f"{side}{c}{mode}"
    sources = []
    for variant in ("A", "B") if mode == "X" else (mode,):
        data = task(side, False, c, "normal" if variant == "R" else variant)
        for capacity in ((2000, 3100, 2270)[c], 3400):
            filename = "up" + tag + variant
            report = program(
                folder, "scan", "-", filename, capacity, 1, 0, data=data, split=True
            )
            if report:
                break
        if not report:
            raise MemoryError("Increase the upper table size")
        print(report.strip(), flush=True)
        sources.append(filename)
    merge(folder, "top", "cut" + tag, sources)


def parts(folder, side, c, mode, jobs, bins=None):
    tag = f"{side}{c}{mode}"
    boundary = "cut" + tag
    data = task(side, True, c)
    mod = ((24, 36, 28) if side == 7 else (3, 5, 8))[c]

    def block(m, j):
        name = f"lo{tag}-{m}-{j}"
        result = program(
            folder,
            "scan",
            boundary,
            name,
            1550 if side == 7 else 1130,
            m,
            j,
            data=data,
            split=True,
        )
        if result is None:
            assert m < 64000, "Increase the lower table size"
            return block(2 * m, j) + block(2 * m, j + m)
        print(result.strip(), flush=True)
        return [name]

    if mode == "residual":
        assert (side, c) == (7, 1)
        mod = 2
    indices = list(range(mod) if bins is None else bins)
    with ThreadPoolExecutor(jobs) as pool:
        return dict(zip(indices, pool.map(lambda j: block(mod, j), indices)))


def lower(folder, side, c, mode, jobs):
    tag = f"{side}{c}{mode}"
    upper(folder, side, c, mode)
    slices = parts(folder, side, c, mode, jobs)
    name = "half" + tag
    merge(folder, "bottom", name, [f for files in slices.values() for f in files])
    (folder / ("cut" + tag)).unlink()
    return name


def side_table(folder, mode, jobs):
    names = [lower(folder, 8, c, mode, jobs) for c in range(3)]
    merge(folder, "bottom", mode, names)


def right(folder, jobs):
    basic = lower(folder, 7, 0, "R", jobs)
    narrow = lower(folder, 7, 0, "G", jobs)
    both = lower(folder, 7, 2, "R", jobs)
    for mode in ("R", "G"):
        upper(folder, 7, 1, mode)
    # Use the full R table on case 2 and as much of case 1 as possible.
    # The selection of bins affects sharpness only. Recomputing G in
    # every bin is also safe, but much slower.
    refine = [4, 22, 29, 34]
    raw = parts(folder, 7, 1, "R", jobs)
    data = program(folder, "cover", "cut71G", "cut71R", "cut71residual", *refine)
    print(data.strip(), flush=True)
    tight = parts(folder, 7, 1, "G", jobs, refine)
    rescue = parts(folder, 7, 1, "residual", jobs)
    shared = [f for j, files in raw.items() if j not in refine for f in files]
    for name, groups in [("half71R", [raw]), ("half71G", [tight, rescue])]:
        args = [f for g in groups for files in g.values() for f in files]
        if name == "half71G":
            args += shared
        print(program(folder, "combine", "bottom", name, *args).strip(), flush=True)
    for d in (raw, tight, rescue):
        for files in d.values():
            for f in files:
                (folder / f).unlink()
    for name in ("cut71R", "cut71G", "cut71residual"):
        (folder / name).unlink()
    print(
        program(folder, "combine", "bottom", "R", basic, "half71R", both).strip(),
        flush=True,
    )
    merge(folder, "bottom", "G", [narrow, "half71G", both])
    for name in (basic, "half71R"):
        (folder / name).unlink()


def join(folder, left, right):
    mode = "bend" if left == "X" else "straight"
    data = program(folder, "join", left, right, mode)
    lines = data.splitlines()
    assert lines[0].startswith("left ") and lines[1].startswith("right ")
    answers = []
    for line in lines[2:]:
        m, o = map(int, line.split())
        assert m == len(answers)
        answers.append(o)
    assert answers and answers == sorted(answers, reverse=True)
    return answers
