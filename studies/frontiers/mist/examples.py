"""Select a witness board by its new and old score."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from frame38 import bfs, diagram, measure, old_sites, unpack


def records():
    out = []
    for line in (ROOT / "boards.txt").read_text().splitlines():
        m, o, code = line.split()
        assert int(m) == len(out)
        out.append((int(o), unpack(code)))
    assert len(out) == 70
    return out


def select(m, o=None, data=None):
    if not 0 <= m <= 69:
        raise ValueError("M must be between 0 and 69")
    if data is None:
        data = records()
    cap, p = data[m]
    if o is None:
        o = cap
    if o < 0 or o > cap or m + o == 0:
        raise ValueError(f"At M={m}, use {int(m == 0)} <= O <= {cap}")
    if o == cap:
        return p
    last = bfs(p)[37]
    remove = sorted(last & old_sites())[o:]
    return p - set(remove)


def main():
    from argparse import ArgumentParser

    parser = ArgumentParser(
        description="Emit an attainable board in the original frame format."
    )
    parser.add_argument("m", type=int, help="number of new sites")
    parser.add_argument("o", type=int, nargs="?", help="old sites (default: maximum)")
    args = parser.parse_args()
    try:
        p = select(args.m, args.o)
    except ValueError as exc:
        parser.error(str(exc))
    m, _, _, old = measure(p)
    assert m == args.m and (args.o is None or len(old) == args.o)
    print(diagram(p), end="")


if __name__ == "__main__":
    main()
