"""Regenerate the small data block of the offline dial."""

import json

from history import Book, selected
from ring import HERE


def cell(p):
    x, y = p
    return x * 64 + y + 30


def data(b):
    def coords(q):
        return sorted(map(cell, q))

    common = set(b.common)
    records = []
    for v in b.plans:
        start = b.code(v.times)
        blocks = []
        for keys, masks in v.blocks:
            if (keys, masks) in common:
                continue
            choices = [b.code(selected(keys, m)) for m in masks]
            if len(choices) == 1:
                start |= choices[0]
            else:
                blocks.append(choices)
        records.append([v.d, start, blocks])
    return {
        "total": str(b.size),
        "unit": str(b.unit),
        "keys": list(map(cell, b.keys)),
        "fixed": coords(b.fixed),
        "groups": [coords(slot) for slot, _ in b.common],
        "late": coords(b.tail),
        "marks": coords(b.ring.T),
        "edge": coords(b.ring.N),
        "ports": coords(b.ring.P),
        "plans": records,
    }


def payload():
    return json.dumps({c: data(Book(c)) for c in (30, 32)}, separators=(",", ":"))


def check(books):
    page = (HERE / "dial.html").read_text()
    x = page.split("const SOURCE=")[1].split(";\n")[0]
    assert x == payload()
    for c, b in books.items():
        raw = json.loads(x)[str(c)]
        a = []
        for d, k, parts in raw["plans"]:
            keys = [k]
            for part in parts:
                keys = [v | m for v in keys for m in part]
            a.extend((d, k) for k in keys)
        assert sorted(a) == [(b.plans[b.which[k]].d, k) for k in b.order]


if __name__ == "__main__":
    print(payload())
