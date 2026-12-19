"""Store routes as edits. The viewer replays a four-neighbour BFS at every step."""

import json
from itertools import pairwise, product

from distance import HERE, decode
from marks import CHOICES, pack, weights
from steps import connect


def data(atlas, table, mandatory):
    i, j = (atlas.lookup[67, k, "*"] for k in (13, 49))
    _, _, src, dst = atlas.pair(i, j, True)
    variable = decode.encode(p for pair in CHOICES for p in pair)
    selected = (src ^ dst) & variable
    bridges = []
    for triple in product(*CHOICES):
        mask = decode.encode(triple)
        ((w, x, y),) = [v for (a, b), v in table.items() if b & variable == mask]
        if mask == selected:
            x, y = src, dst
            default = len(bridges)
        u, v = [atlas.vertices[atlas.identify(p)] for p in (x, y)]
        assert u.turn == 31 and v.turn == 35
        bridges.append([str(w), u.k, v.k, pack(x), pack(y)])
    paths = []
    for via in [(), (64,), (69,), (64, 69)]:
        seq, ids, cost = connect(atlas, src, dst, via)
        labels = [list(atlas.vertices[i].key()[:2]) for i in ids]
        steps = [sorted(decode.unpack(a ^ b)) for a, b in pairwise(seq)]
        paths.append([cost, labels, steps])
    assert [cost for cost, _, _ in paths] == [67, 51, 64, 44]
    w = weights()
    return {
        "bridges": bridges,
        "paths": paths,
        "choices": CHOICES,
        "selected": default,
        "plus": pack(w["plus"]),
        "minus": pack(w["minus"]),
        "visible": pack(w["visible"]),
        "mandatory": pack(mandatory),
    }


def viewer(atlas, table, mandatory, write):
    html = HERE / "leap.html"
    old = html.read_text()
    prefix = "const book = "
    (line,) = [s for s in old.splitlines() if s.startswith(prefix)]
    expected = data(atlas, table, mandatory)
    if write:
        html.write_text(
            old.replace(
                line, prefix + json.dumps(expected, separators=(",", ":")) + ";"
            )
        )
    else:
        assert json.loads(line[len(prefix) : -1]) == json.loads(json.dumps(expected))
