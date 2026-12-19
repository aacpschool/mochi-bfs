"""Verify the width-20 extension and every prefix record of the enlarged family."""

import sys
from argparse import ArgumentParser
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
import json
import lzma
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

sys.path.append(str(Path(__file__).resolve().parents[1] / "braid"))
from bounds import table
from family import T, sparse, staircase
from incumbent import OLD, check, decode, library, combine, cart

ROOT = Path(__file__).resolve().parent
DIGEST = "c2ce7ac90af7f7932dce8329234798263e42bc1311d084d6c341fe9b914ba8fe"


def cases():
    data = lzma.decompress((ROOT / "prices.txt.xz").read_bytes())
    assert sha256(data).hexdigest() == DIGEST
    src = iter(data.splitlines(keepends=True))
    logs = (ROOT / "runs.txt").read_bytes().splitlines(keepends=True)
    assert len(logs) == 143
    seen = set()
    for line in logs:
        header = next(src)
        w, b, c, d, h, goal, bits = map(int, header.split())
        assert (
            w == 20
            and min(b, c) >= 8
            and not (b % 2 or c % 2)
            and b + c in (28, 30, 32)
        )
        assert d in range(19, 28, 2) and 0 <= h < 32 and 11 <= bits <= 27
        key = (w, b, c, d, h)
        assert key not in seen
        seen.add(key)
        chunks = [header]
        for _ in range(2 * (b + c)):
            s = next(src)
            assert len(s.split()) == 236
            chunks.append(s)
        prefix = b" ".join(header.split()[:6]) + b" empty "
        assert line.startswith(prefix) and line.endswith(
            b" upper " + str(goal - 1).encode() + b"\n"
        )
        yield key, goal, b"".join(chunks), line
    assert next(src, None) is None


def frontiers(rows, mode):
    if mode == "quick":
        print("Using stored probe results. No frontier searches.")
        return
    with TemporaryDirectory() as folder:
        binary = Path(folder) / "prove"
        subprocess.run(
            ["c++", "-std=c++17", "-O3", ROOT / "prove.cpp", "-o", binary], check=True
        )
        for i, (_, _, data, line) in enumerate(rows):
            if mode == "sample" and i not in (0, 1, 2):
                continue
            output = subprocess.check_output([binary], input=data)
            assert output == line, (i, output, line)
            print(i + 1, output.decode().strip(), flush=True)


def leaves(rows):
    # The highest still possible score for each of the 32 flag masks.
    bounds = defaultdict(list)
    for (w, b, c, d, h), f, *_ in rows:
        bounds[b, c, d].append((h, f - 1))
    domain = {
        (b, s - b, d)
        for s in (28, 30, 32)
        for b in range(8, s - 7, 2)
        for d in range(19, 28, 2)
    }
    assert bounds.keys() == domain and len(domain) == 120
    caps = {}
    forms = []
    for b, c, d in sorted(domain):
        r = bounds[b, c, d]
        assert any(h == 0 for h, v in r)
        score = [min(v for h, v in r if h & mask == h) for mask in range(32)]
        caps[b, c, d] = max(score)
        for h, f in enumerate(score):
            if not any(k != h and (h & k) == h and g >= f for k, g in enumerate(score)):
                forms.append((20, b, c, d, f, h))
    expected = {}
    for s, best in [(28, 64), (30, 68), (32, 72)]:
        z = sorted(
            (b, c, d) for (b, c, d), f in caps.items() if b + c == s and f == best
        )
        assert max(f for (b, c, d), f in caps.items() if b + c == s) == best
        print("sum", s, "maximum", best, "possible", z)
        expected.update({k: best for k in z})
    actual = {}
    pictures = []
    for line in (ROOT / "winners.txt").read_text().splitlines():
        (w, b, c, d, f, h), pts = decode(line)
        box = [
            cart(i, j) for i in range(1, w) for j in range(1 - b, c) if (i + j) % 2 == 0
        ] + [(0, 0)]
        occupied = {cart(i, j) for i, j in pts}
        x, y = zip(*box)
        board = [
            "".join(
                "S" if (i, j) == (0, 0) else "#" if (i, j) in occupied else "."
                for j in range(min(y), max(y) + 1)
            )
            for i in range(min(x), max(x) + 1)
        ]
        pictures.append([b, c, d, f, board])
        assert w == 20 and (b, c, d) not in actual
        actual[b, c, d] = f
    assert len(actual) == 8 and actual == expected
    html = (ROOT / "ridge.html").read_text(encoding="utf-8")
    raw = html.split('<script type="application/json" id="data">')[1].split(
        "</script>"
    )[0]
    assert pictures == json.loads(raw)
    assert [tuple(x[:3]) for x in pictures] == sorted(
        expected, key=lambda k: (sum(k[:2]), k)
    )
    print("Dominating leaf descriptions", len(forms))
    return forms


def attain_root(seeds):
    nodes = []
    for line in (ROOT.parent / "braid/leaf38.txt").read_text().splitlines():
        if line.endswith(" +"):
            a, b, l, r = map(int, line.split()[:-1])
            assert 0 <= a < len(nodes) and 0 <= b < len(nodes)
            A, L = nodes[a]
            B, R = nodes[b]
            nodes.append(combine(A, B, l, r, (L, R), reverse=True))
        else:
            sig, P = decode(line)
            w, b, c, d, _, _ = sig
            assert line in seeds or (
                w == 20 and b + c in (28, 30, 32) and 19 <= d <= 27
            )
            nodes.append((sig, P))
    assert nodes[-1][0][:5] == (166, 116, 122, 255, 4063)
    print("BFS confirms 4063 at distance 255.")


def records_for_all_shapes(forms):
    original = library()
    attain_root(original)
    records, r = check(original)
    leaves0 = [
        (w, b, c, d, f, sum(int(x) << i for i, x in enumerate(h)))
        for (w, b, c, d, f, h), _ in original.values()
    ]
    best, _, _ = table(leaves0 + forms, 8500, True, 8 * T, 20040)
    assert best[167, 120] == 4063
    band = {k: f for k, f in best.items() if k[0] * k[1] >= T}
    assert len(band) == 14623
    rho = r + Fraction(1, 10**108)
    _, w, b, _ = records[-1]
    result = sparse(band, w, b, rho)
    staircase(records, OLD, rho, *result)
    print(
        "Verified every prefix through record",
        len(records),
        "and the upper bound for all heights.",
    )


def main():
    parser = ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--quick", action="store_true")
    group.add_argument("--sample", action="store_true")
    opts = parser.parse_args()
    rows = list(cases())
    frontiers(rows, "quick" if opts.quick else "sample" if opts.sample else "full")
    records_for_all_shapes(leaves(rows))
    if opts.quick or opts.sample:
        print("Conditional on the stored upper bounds for the skipped searches.")


if __name__ == "__main__":
    main()
