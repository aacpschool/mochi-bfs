"""Certify a Cartesian product of open-cell sets, including all later cells."""

from collections import defaultdict
from itertools import product

from layers import claim

# layers adds the sibling study paths before these imports.
# isort: split
from circuit import Builder, simplify
from grid import encode, frame, ports
from paths import bits, extend, routes
from problem import early
from reduce import clean, prune, rules
from solve import Case
from window import description, patch, restrict

SIZES = {30: [100, 72, 72, 936], 32: [100, 61, 72, 77, 911]}
POINT = (20, 4)


def all_cases():
    # Only the target positions are prescribed. Re-derive all possible times.
    groups = {}
    for (c, word, moved, d), z in sorted(claim().items()):
        assert groups.setdefault((c, word, moved), z) == z
    assert len(groups) == len(set(groups.values())) == 296
    instances = []
    visits = trials = 0
    for (c, word, moved), goals in groups.items():
        g = frame(c)
        for d, masks, work in routes(g, goals):
            trials += 1
            stop = prune(g, masks)
            if not stop:
                continue
            for r, z in ((d, goals), (d - 17, ports(c))):
                assert {p for p, m in zip(g.cells, stop) if m & (1 << r)} == z
                assert all(stop[g.index[p]] == 1 << r for p in z)
            whole = extend(g, goals, d, stop)
            assert clean(g, whole, set(range(len(whole))))
            assert [x & ((1 << (d + 1)) - 1) for x in whole] == stop
            # Among the 19 early conditions, only this one can vary.
            for p in early(c):
                times = [b.bit_length() - 1 for b in bits(whole[g.index[p]])]
                if not all(0 < t < d - 17 for t in times):
                    assert c == 32 and word[2] == "1" and p == POINT
            instances.append(Case(c, word, moved, d, goals, set(), stop, whole))
        visits += work
    assert len(instances) == 416 and {s.key(): s.goals for s in instances} == claim()
    print("routes", visits, trials, len(instances), flush=True)
    return instances


def names(key):
    c, word, moved, d = key
    top = word.endswith("T")
    word = word.removesuffix("T")
    if c == 30:
        return (word[:2] + "T" * top + "/55", word[2:], str(moved), "base")
    return (word[:3] + "/" + str(d), word[3:], str(moved), str(int(top)), "base")


def separate(c, items):
    by = {names(z.key()): z for z in items if z.c == c}
    levels = [sorted(set(col)) for col in zip(*by)]
    assert set(product(*levels)) == set(by)
    ref = min(by)
    descriptions = {u: description(s, True) for u, s in by.items()}
    # Find candidate regions by changing one setting at a time.
    blocks = []
    for i, row in enumerate(levels[:-1]):
        area = set()
        for alt in row:
            other = ref[:i] + (alt,) + ref[i + 1 :]
            area |= patch(descriptions[ref], descriptions[other])
        blocks.append(area)
    g = frame(c)
    blocks.append(set(g.cells) - set.union(*blocks))
    assert list(map(len, blocks)) == SIZES[c]
    assert sum(map(len, blocks)) == len(g.cells)
    if c == 32:
        assert POINT in blocks[0]
    # Now check every combination. No clause can cross a boundary.
    # A complete local specification depends on this setting alone.
    samples = defaultdict(dict)
    for i, area in enumerate(blocks):
        tested = {}
        for key, s in by.items():
            spec = restrict(descriptions[key], area)
            label = key[i]
            assert tested.setdefault(label, spec) == spec
            samples[i].setdefault(label, s)
    return blocks, samples


def local(g, s, area, kind):
    a = {g.index[p] for p in area}
    tests = tuple(row for row in rules(g, s.whole) if row[0][0] in a)
    assert all(v in a for row in tests for v, _ in row)
    m = {i: s.whole[i] if i in a else 1 for i in range(len(s.whole))}
    if kind:
        # E is early. A dash means missing from the opening, possibly reached later.
        early_mask = (1 << (s.d - 17)) - 2
        m[g.index[POINT]] &= early_mask if kind == "E" else ~early_mask
        assert m[g.index[POINT]]
        tests = simplify(m, tests)
        assert tests is not None
    return list(m.values()), tests


def make(items):
    builder = Builder()
    roots = {}
    layouts = {}
    for c in (30, 32):
        g = frame(c)
        regions, examples = separate(c, items)
        layout = []
        for i, area in enumerate(regions):
            bank = []
            for name, s in sorted(examples[i].items()):
                split = i == 0 and c == 32 and name.startswith("001/")
                for kind in ("E", "-") if split else ("",):
                    masks, tests = local(g, s, area, kind)
                    root = builder.compile(g, s.d, masks, tests)
                    k = len(roots)
                    roots[k] = root
                    bank.append([name + kind, k, sorted(map(encode, s.goals & area))])
            layout.append([sorted(map(encode, area)), bank])
        layouts[str(c)] = layout
    nodes, index = builder.pack(roots)
    for layout in layouts.values():
        for _, bank in layout:
            for row in bank:
                row[1] = index[row[1]]
    print("local tables", len(roots), "nodes", len(nodes), flush=True)
    return {"nodes": nodes, "frames": layouts}
