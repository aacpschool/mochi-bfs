"""Data embedded in willow.html, independent of any server or CDN."""

import json

from pool import HERE, old_sites, pack
from scores import weights
from walk67 import routes


def payload():
    ids = {}
    walks = {}
    for a, b, k, path in routes():
        walks[f"{a}/{b}/{k}"] = [ids.setdefault(pack(p), len(ids)) for p in path]
    boards = list(ids)
    tables = {}
    for (name, b), w in weights().items():
        if name == "int":
            tables[b] = [pack({v for v, t in w.items() if t == s}) for s in [2, -2]]
    counts = {}
    for row in (HERE / "report.txt").read_text().splitlines():
        op, *args = row.split()
        if op == "gap":
            a, b, _d, total = args
            counts[f"{a}/{b}"] = total
        elif op == "edit":
            k, n, _off, _on = args
            counts[f"{a}/{b}/{k}"] = n
    return json.dumps(
        {
            "boards": boards,
            "walks": walks,
            "counts": counts,
            "tables": tables,
            "old": pack(old_sites()),
        },
        separators=(",", ":"),
    )


def verify():
    line = "const data = " + payload() + ";"
    assert (HERE / "willow.html").read_text().splitlines().count(line) == 1


if __name__ == "__main__":
    print(payload())
