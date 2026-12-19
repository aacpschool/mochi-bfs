"""Compile and run the optional-source upper bound."""

import os
import subprocess

from problem import HERE, problem
from tiny import cases


def build(folder):
    exe = folder / "scan"
    subprocess.run(
        [
            os.environ.get("CXX", "c++"),
            "-std=c++17",
            "-O3",
            str(HERE / "scan.cpp"),
            "-o",
            str(exe),
        ],
        check=True,
    )
    return exe


def scan(exe, data, seq, args=(), bits=16, plain=False):
    order = exe.with_suffix(".txt")
    order.write_text("".join(f"{x} {y}\n" for x, y in seq))
    cmd = [str(exe), str(order), str(bits), *map(str, args)]
    if plain:
        cmd.append("--plain")
    out = subprocess.run(
        cmd, input=data, stdout=subprocess.PIPE, text=True, check=True
    ).stdout.splitlines()
    top = out[0].split()
    n, width = map(int, top[1::2])
    assert top[::2] == ["faces", "width"] and n == len(seq) == len(out) - 2
    words = out[1].split()
    assert words[::2] == [
        "best",
        "corners",
        "failures",
        "work",
        "peak",
        "rejected",
        "erased",
    ]
    f, m, errors, work, peak, _, _ = map(int, words[1::2])
    row = list(map(int, out[2:]))
    assert sum(row) == work and max(row) == peak and row[-1] == 1
    return (f, m, errors), (n, width, work, peak), row


def small(exe):
    total = 0
    for idx, (raw, seq, expected, n) in enumerate(cases(), 1):
        total += n
        for order in [seq, seq[::-1]]:
            answer = scan(exe, raw, order)
            assert answer[0] == expected == scan(exe, raw, order, plain=True)[0]
            # If two nonadjacent faces meet, pin a shared label across the gap.
            for i in range(1, len(order) - 1):
                if any(
                    max(abs(x - a), abs(y - b)) <= 1
                    for x, y in order[:i]
                    for a, b in order[i + 1 :]
                ):
                    grouped = scan(exe, raw, order, [i, i, 1])
                    assert grouped[0] == expected
                    break
    print("tiny", idx, total, flush=True)


def large(exe, c, mask):
    data, seq, args = problem(c, mask)
    score, stats, row = scan(exe, data, seq, args, 26)
    assert score[2] == 0, (c, mask, score)
    return (c, mask, *score[:2], *stats), row
