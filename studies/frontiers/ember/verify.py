"""Rebuild all counts, the independent window and the browser's entire index."""

import argparse
import json

from decode import PREFIX, Book, encode, unpack
from family import Builder, prune
from model import CELLS, HERE, bfs, domains, frame, last_layers, rules
from window import MASK, parts, swapped, verify_windows


def summarize(p):
    lo, hi = min(p), max(p)
    peak = max(p, key=p.get)
    assert len(p) == hi - lo + 1
    assert sum(t == p[peak] for t in p.values()) == 1
    for v in range(lo + 1, hi):
        assert p[v] ** 2 > p[v - 1] * p[v + 1]
    return " ".join(map(str, (sum(p.values()), lo, p[lo], peak, p[peak], hi, p[hi])))


def roundtrip(book, targets, packed, all_sizes):
    for m, seq in targets.items():
        for k, last in enumerate(seq, 1):
            f = book.sizes(m, k)
            peak = max(f, key=f.get)
            for v in sorted(f) if all_sizes else sorted({min(f), peak, max(f)}):
                numbers = {1}
                if v in (min(f), peak, max(f)):
                    numbers.update({f[v], 1 + f[v] // 2})
                for rank in sorted(numbers):
                    i, board = book.select(m, k, v, rank)
                    assert i == k and bfs(board)[37] == last
                    overall, sub = book.locate(board, m, k)
                    assert sub == rank and book.select(m, 0, v, overall) == (k, board)
                    if m >= 68 and rank == 1 and v == peak:
                        mask = swapped(board, m, packed)
                        other = unpack(mask)
                        assert (mask ^ encode(board)) & ~MASK == 0
                        assert bfs(other)[37] == targets[137 - m][k - 1]
                        _, x = book.locate(other, 137 - m, k)
                        assert book.select(137 - m, k, len(other) + 1, x) == (k, other)


def generate(all_sizes):
    builder = Builder()
    targets = last_layers()
    roots = {}
    cases = {68: [], 69: []}
    for m, seq in sorted(targets.items()):
        roots[m] = []
        for last in seq:
            d = domains(last)
            c = rules(d)
            roots[m].append(builder.build(d, c))
            if m in cases:
                cases[m].append(parts(d, c))
    nodes, roots = prune(builder.nodes, roots)
    book = Book(nodes, roots)
    packed, window = verify_windows(cases, book)
    ranges = ["M layer total min count mode count max count"]
    report = [ranges[0]]
    sizes = ["M V count"]
    for m, seq in sorted(roots.items()):
        p = book.sizes(m)
        report.append(f"{m} all {summarize(p)}")
        for n, x in p.items():
            sizes.append(f"{m} {n} {x}")
        for k in range(1, len(seq) + 1):
            ranges.append(f"{m} {k} {summarize(book.sizes(m, k))}")
    report.append(f"{len(CELLS)} cells plus origin, {len(nodes)} operations")
    report.append("440 gapless, strictly log-concave distributions with unique modes")
    report.append("32 equal exterior systems, 1728 and 3072 interior patterns")
    roundtrip(book, targets, packed, all_sizes)
    data = {
        "nodes": nodes,
        "roots": roots,
        "old": hex(encode(frame.old_sites())),
        "window": packed,
        "mask": hex(MASK),
    }
    line = PREFIX + json.dumps(data, separators=(",", ":")) + ";"
    return {
        "report.txt": "\n".join(report) + "\n",
        "layers.txt": "\n".join(ranges) + "\n",
        "sizes.txt": "\n".join(sizes) + "\n",
        "window.txt": window,
    }, line


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write", action="store_true", help="refresh tables and the HTML data line"
    )
    parser.add_argument(
        "--all-sizes",
        action="store_true",
        help="add a BFS and rank round trip at every layer and size",
    )
    args = parser.parse_args()
    files, line = generate(args.all_sizes)
    page = HERE / "ember.html"
    html = page.read_text()
    (old,) = [s for s in html.splitlines() if s.startswith(PREFIX)]
    if args.write:
        page.write_text(html.replace(old, line))
    else:
        assert old == line
    for name, content in files.items():
        path = HERE / name
        if args.write:
            path.write_text(content)
        else:
            assert path.read_text() == content, name
    print(files["report.txt"], end="")


if __name__ == "__main__":
    main()
