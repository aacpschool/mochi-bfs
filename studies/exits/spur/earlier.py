"""Move the four checkpoints two steps back without fixing an opening."""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from prefix import HERE, domains, prepare_scan, roots
from problem import early, near, ports
from run import build, scan

sys.path.insert(0, str(HERE.parent / "dial"))
from history import Book

# Each triple gives a range of the scan and the number of persistent angles used to
# partition it. The solver checks that all rows of each range are included.
PARTITIONS = {
    30: [
        (66, 103, 3), (158, 189, 3), (226, 235, 1), (238, 244, 3),
        (288, 295, 3), (296, 313, 1), (314, 323, 3), (351, 392, 3),
        (455, 486, 3), (528, 533, 3),
    ],
    32: [
        (66, 103, 3), (158, 189, 3), (226, 235, 1), (238, 244, 3),
        (278, 286, 3), (287, 345, 1), (353, 408, 3), (409, 426, 1),
        (463, 505, 3), (521, 565, 1),
    ],
}
EXPECTED = {
    30: ((272, 235, 0), (561, 15, 12_029_142_130, 730_334_550)),
    32: ((281, 242, 0), (583, 16, 37_084_490_330, 1_783_637_809)),
}


def prepare(c):
    E, R, P = early(c), roots(c), ports(c, 15)
    assert R <= E and len(E) == 19
    contacts = {e for e in E - R if any(near(e) & near(r) for r in R)}
    assert contacts == {(22, -14), (22, -12), (18, c - 16)}
    assert all(sum(bool(near(p) & near(r)) for r in R) == 1 for p in P)
    assert all(any(near(p) & near(r) for p in P) for r in R)

    # Only the distinction between at the cut and before it matters here.
    # Forbid contact with E - R on the first step. From the third step on
    # even a face next to a checkpoint would be reached too early.
    dom, faces, second = domains(c, 21, {q: 2 if q in R else 0 for q in E})
    blocked = {(24, -14), (24, 14)}
    for q in blocked:
        assert q in second and all(near(f) & E for f in near(q))
        # There can be no next face on a scored path through this angle.
        del dom[q]
    watch = second - blocked
    assert len(watch) == 24 and P <= watch
    assert len(dom) == (533 if c == 30 else 556)
    data, order = prepare_scan(c, dom, faces, watch, HERE / f"early{c}.txt")
    args = [x for triple in PARTITIONS[c] for x in triple]
    return data, order, args


def converse(c):
    # Every optimal four-port opening with all early corners present has
    # this same layer two steps before the ports. See the schedule proof.
    plans = Book(c).plans
    complete = [p for p in plans if not p.missing]
    assert (len(plans), len(complete)) == ((1, 1) if c == 30 else (39, 31))
    for p in complete:
        s = p.d - 19
        assert {q for q, r in p.times.items() if r == s} == roots(c)
        assert all(p.times[q] <= s for q in early(c))
        assert {q for q, r in p.times.items() if r == s + 2} == ports(c, 15)
    return len(complete)


def main():
    if not __debug__:
        raise SystemExit("Enable assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scan", action="store_true", help="recompute the two upper bounds")
    parser.add_argument("--frame", type=int, choices=(30, 32))
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        exe = build(Path(folder)) if args.scan else None
        for c in [args.frame] if args.frame else (30, 32):
            test = prepare(c)
            print("frame", c, "schedules", converse(c), "faces", len(test[1]), flush=True)
            if exe:
                score, stats, _ = scan(exe, *test, bits=26)
                assert (score, stats) == EXPECTED[c]
                print("score, free angles, deviation", score, "scan", stats)
        if not exe:
            print("Geometry and converse only. Add --scan for the upper bounds.")


if __name__ == "__main__":
    main()
