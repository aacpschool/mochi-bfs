"""Draw the two extreme cases from actual BFS parents. Run via tools/verify_routes.py."""
from pathlib import Path

from routes import bfs, goals, ij, near, xy


def panel(distance, cx):
    header, *rows = Path(f"boards/{distance}.txt").read_text().splitlines()
    assert header == "169 169" and rows[84][84] == "S"
    sites = {(x-84, y-84) for y, row in enumerate(rows)
             for x, ch in enumerate(row) if ch != "."}
    d = bfs(sites)
    assert {v for v in sites if d[v] == distance} == goals
    parent = {}
    for v in sites - {(0, 0)}:
        parent[v], = [w for w in near(*v) if d.get(w) == d[v]-1]

    def trace(ends):
        nodes = set()
        for v in ends:
            while v in parent and v not in nodes:
                nodes.add(v)
                v = parent[v]
        return nodes

    def pos(v):
        i, j = ij(*v)
        return f"{cx+3*i},{306-3*j}"

    def lines(nodes, color, width):
        path = "".join(f"M{pos(v)}L{pos(parent[v])}" for v in sorted(nodes))
        return f'<path stroke="{color}" stroke-width="{width}" d="{path}"/>'

    def dot(v, r, color):
        x, y = pos(v).split(",")
        return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="#fff" stroke-width="1.5"/>'

    corners = {xy(i, j) for i in (-98, 98) for j in (-70, 70)}
    moved = {xy(i, j) for i in (-42, 42) for j in (-10, 10)}
    trunk = trace(corners)
    branches = trace(moved) - trunk
    out = [f'<text x="{cx}" y="53" font-size="32">D = {distance}   ·   {len(d):,} 格</text>',
           lines(set(parent) - trunk - branches, "#90aaa8", 2.6),
           lines(trunk, "#104e50", 4.6), lines(branches, "#c25412", 4.6)]
    for v in sorted(goals):
        out.append(dot(v, 9 if v in moved else 6, "#c25412" if v in moved else "#104e50"))
    out.append(dot((0, 0), 10, "#282832"))
    return out


if __name__ == "__main__":
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1360 560" width="1360" height="560"',
           ' fill="#103d40" font-family="sans-serif" font-weight="bold" text-anchor="middle" stroke-linecap="round">',
           '<title>98 步和 106 步的最省格路網，橘色為四個換區目標及其支線</title>',
           '<rect width="1360" height="560" fill="#faf9f4"/>',
           '<path d="M680,36V528" stroke="#c8d4d2" stroke-width="2"/>',
           *panel(98, 340), *panel(106, 1020), '</svg>']
    Path("routes.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")
