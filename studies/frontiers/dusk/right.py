"""Resolve the two remaining right boundaries, with and without (12,6)."""

import subprocess
from pathlib import Path

from search import SRC, task


def build(folder, name, count=False):
    source = SRC if name == "scan" else Path(__file__).resolve().parent
    subprocess.run(
        ["c++", "-I", SRC.parents[1] / "ford", "-O3", "-std=c++17"]
        + (["-DCOUNT_OLD_ONLY"] if count else [])
        + [source / (name + ".cpp"), "-o", folder / name],
        check=True,
    )


def upper(arm):
    # The upper right panel in 094 is shifted one column.
    # P is late, so (13,3) is early. Its two upper neighbours
    # (12,2), (12,4) cannot have a late label.
    lines = task(7, 0, 1).splitlines()
    masks = list(map(int, lines[1].split()))
    assert len(masks) == 14 * 9
    i = 6 * 9
    assert masks[i] & 1 and masks[i + 1] & 1 and masks[i + 2] == 1023
    masks[i : i + 3] = [1, 1, 512 if arm else 511]
    lines[1] = " ".join(map(str, masks))
    return "\n".join(lines) + "\n"


def run(folder, exe, *args, data=""):
    return subprocess.run(
        [folder / exe, *map(str, args)],
        input=data,
        capture_output=True,
        text=True,
        cwd=folder,
        check=True,
    ).stdout


def search(folder):
    build(folder, "scan", True)
    build(folder, "right")
    table = {}
    for arm in (0, 1):
        path = "cut" + str(arm)
        print(
            run(folder, "scan", "-", path, 26, 1, 0, data=upper(arm)),
            end="",
            flush=True,
        )
        for tail in (0, 1):
            s = run(folder, "right", path, tail, data=task(7, 1, 1))
            a, b, peak, visits = map(int, s.split())
            print(
                "Right:",
                arm,
                tail,
                "old for >=36, >=37",
                a,
                b,
                "peak",
                peak,
                "visits",
                visits,
                flush=True,
            )
            table[arm, tail] = a, b
    return table
