"""Embed the exact score bounds and the four-board certificates in the viewer."""

import json

from scale import BRANCH, FIXED, FLEX, OTHER, ROOT, SIDES, SIX, TABLES, D, test


def viewer(data, anchors, write):
    source = ROOT / "stem.html"
    old = source.read_text()
    bank = []
    for row, (i, limits, _, ordinary) in zip(
        (ROOT / "scores.txt").read_text().splitlines(), data, strict=True
    ):
        _, code, a, b = row.split()
        bank.append(
            [
                code,
                a,
                b,
                [limits[k] for k in SIDES],
                [ordinary[k] for k in SIDES] if ordinary else None,
            ]
        )
    cases = {}
    for name in ["opposite", "free"]:
        table = {}
        for line in (ROOT / (name + ".txt")).read_text().splitlines():
            i, s, j, *raw = line.split()
            table.setdefault(i + s + j, []).append(raw)
        cases[name] = table
    payload = {
        "sides": SIDES,
        "dist": [[D[i, j] for j in SIDES] for i in SIDES],
        "fixed": TABLES,
        "flex": FLEX,
        "six": SIX,
        "special": [FIXED, BRANCH, OTHER],
        "anchors": [[SIDES.index(x), fee, SIDES.index(y)] for x, fee, y in anchors],
        "tables": bank,
        "tests": [[SIDES.index(x) for x in test(i)] for i in TABLES],
        **cases,
    }
    (line,) = [s for s in old.splitlines() if s.startswith("const bank = ")]
    expected = "const bank = " + json.dumps(payload, separators=(",", ":")) + ";"
    if write:
        source.write_text(old.replace(line, expected))
    else:
        assert line == expected
