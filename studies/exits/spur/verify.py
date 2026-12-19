"""Replay the 19-step problems and test the monitored second layer."""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import fence
import switches
from prefix import HERE, domains, instances, problem
from problem import early
from run import build, scan
from small_boards import cases

if not __debug__:
    raise RuntimeError("Do not use -O")


def originals(data):
    sys.path.insert(0, str(HERE.parent.parent / "assembly/acorn"))
    from tree import Pack

    sys.path.insert(0, str(HERE.parent.parent / "assembly/twenty"))
    import patch

    pack = Pack()
    for name, (c, d, earlier) in data.items():
        v = pack.nodes[name]
        assert (v.w, v.b, v.c, v.d, v.z) == (42, 30, c, d, 0)
        assert {q: r for q, r in v.dist.items() if r <= d - 19} == earlier
    (w, b, c, d), old, new = patch.boards()
    assert (w, b, c, d) == (42, 30, 32, 53)
    for p in (old, new):
        assert {q: r for q, r in patch.bfs(w, b, c, p).items() if r <= 34} == data[3][2]
    print("originals", len(data), 2)


def prepare(data, cross=False):
    out = {}
    for k, (c, d, P) in data.items():
        out[k] = domains(c, d, P)
        print("prefix", k, len(P), *map(len, out[k]))
    for k, (c, d, P) in data.items():
        assert all(P[q] < d - 17 for q in early(c))
        assert switches.geometry(c)[1].isdisjoint(P)
    switches.graph()
    edges = fence.check(data, out)
    if cross:
        fence.compare_ash(edges)
    # Every solution for node 7 embeds in the relaxation for node 3
    # with the same labels. Additional faces can only increase the score.
    a, b, late = out[3]
    x, y, second = out[7]
    assert all(not (m & ~a.get(q, 1)) for q, m in x.items())
    assert y <= b and second <= late
    return [(30, *out[1]), (32, *out[3])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--quick", action="store_true")
    group.add_argument(
        "--layers", action="store_true", help="only the two 19-step upper bounds"
    )
    group.add_argument(
        "--switches",
        action="store_true",
        help="only the two 17-step tests for free switching",
    )
    parser.add_argument(
        "--cross",
        action="store_true",
        help="check the reference prefixes against shift, twenty, ash and acorn",
    )
    parser.add_argument("--frame", choices=[30, 32], type=int)
    args = parser.parse_args()
    data = instances()
    if args.cross:
        originals(data)
    cases19 = prepare(data, args.cross)
    with TemporaryDirectory() as folder:
        exe = build(Path(folder))
        total = 0
        for i, (raw, order, opt, n) in enumerate(cases(), 1):
            total += n
            for seq in (order, order[::-1]):
                for plain in (False, True):
                    assert scan(exe, raw, seq, plain=plain)[0] == opt
        print("tiny", i, total, flush=True)
        if args.quick:
            return
        if args.switches:
            switches.verify(exe, args.frame)
            return
        expected = [
            tuple(map(int, x.split()))
            for x in (HERE / "counts.txt").read_text().splitlines()
        ]
        assert [q[0] for q in expected] == [30, 32]
        for t, want in zip(cases19, expected):
            c = t[0]
            if args.frame and c != args.frame:
                continue
            raw, order, groups = problem(*t)
            result, stats, _ = scan(exe, raw, order, groups, 26)
            row = c, *result, *stats
            assert row == want, (row, want)
            print("verified", *row, flush=True)
        if not args.layers:
            switches.verify(exe, args.frame)


if __name__ == "__main__":
    main()
