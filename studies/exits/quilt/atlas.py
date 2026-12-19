"""Assemble, measure or identify a board from its independent regions."""

import argparse
import json
from itertools import product
from pathlib import Path

from layers import HERE

# layers adds the sibling study paths before these imports.
# isort: split
from circuit import CounterTable
from grid import decode, frame, ports


def payload():
    return (HERE / "quilt.html").read_text().split("const BOOK=")[1].split(";\n")[0]


def identity(c, settings):
    first, right, moved, *later = settings
    name, d = first.split("/")
    top = name.endswith("T") if c == 30 else later[0] == "1"
    return c, name.removesuffix("T") + right + "T" * top, int(moved), int(d[:2])


class Atlas:
    def __init__(self, data):
        self.table = CounterTable(data["nodes"])
        self.areas = {}
        self.banks = {}
        self.targets = {}
        for c in (30, 32):
            self.areas[c] = []
            self.banks[c] = []
            self.targets[c] = []
            for points, bank in data["frames"][str(c)]:
                area = set(map(decode, points))
                self.areas[c].append(area)
                self.banks[c].append({n: r for n, r, t in bank})
                self.targets[c].append({n: set(map(decode, t)) for n, r, t in bank})
                assert len(bank) == len(self.banks[c][-1])
                assert all(z <= area for z in self.targets[c][-1].values())
            assert set.union(*self.areas[c]) == set(frame(c).cells)
            assert sum(map(len, self.areas[c])) == len(frame(c).cells)

    def options(self, c):
        return product(*self.banks[c])

    def goals(self, c, settings):
        return set().union(
            *(
                targets[key]
                for targets, key in zip(self.targets[c], settings, strict=True)
            )
        )

    def assemble(self, c, choices):
        cells = set()
        for area, bank, (name, h, n) in zip(
            self.areas[c], self.banks[c], choices, strict=True
        ):
            root = bank[name]
            if not 0 <= h <= 4 or not 0 <= n < self.table.exact(root, h):
                raise ValueError(f"invalid height or rank in {name}")
            block = self.table.select(root, h, n)
            assert block <= area
            cells |= block
        labels = [k for k, h, n in choices]
        d = identity(c, labels)[-1]
        dist = frame(c).walk(cells)
        assert {p for p, t in dist.items() if t == d} == self.goals(c, labels)
        assert {p for p, t in dist.items() if t == d - 17} == ports(c)
        assert max(dist.values()) == d + max(h for k, h, n in choices)
        return cells

    def locate(self, c, cells):
        frame(c).walk(cells)
        out = []
        for area, bank in zip(self.areas[c], self.banks[c]):
            answers = []
            for key, r in bank.items():
                ans = self.table.locate(r, cells & area)
                if ans is not None:
                    answers.append((key, *ans))
            if len(answers) != 1:
                raise ValueError("unknown local pattern")
            out.extend(answers)
        assert self.assemble(c, out) == cells
        return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("c", type=int, choices=[30, 32])
    p.add_argument(
        "parts", nargs="*", help="setting[:height[:rank]] for each region"
    )
    p.add_argument("--locate", type=Path)
    args = p.parse_args()
    x = Atlas(json.loads(payload()))
    c = args.c
    g = frame(c)
    try:
        if args.locate:
            codes = x.locate(c, g.parse(args.locate.read_text()))
            print(c, *(f"{name}:{h}:{n}" for name, h, n in codes))
        elif args.parts:
            parts = []
            for s in args.parts:
                name, *nums = s.split(":")
                if len(nums) > 2:
                    raise ValueError(s)
                h, n = (list(map(int, nums)) + [0, 0])[:2]
                parts.append((name, h, n))
            if len(parts) == len(x.banks[c]) - 1:
                parts.append(("base", 0, 0))
            print(g.draw(x.assemble(c, parts)))
        else:
            for i, bank in enumerate(x.banks[c]):
                for name, r in bank.items():
                    print(i, name, *x.table.heights(r))
    except (KeyError, ValueError, AssertionError) as e:
        p.error(f"invalid board or region code {e}")


if __name__ == "__main__":
    main()
