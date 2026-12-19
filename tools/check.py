"""Offline smoke tests for the public research snapshot. Standard library only."""
from collections import deque
from decimal import Decimal, localcontext
from fractions import Fraction
import csv
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

if __package__:
    from . import catalog, frame
else:
    import catalog
    import frame

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "studies"


def require(ok, desc):
    if not ok:
        raise ValueError(desc)


def simulate(rows):
    """Return the first peak round and its size. Empty cells count toward area."""
    width = len(rows[0])
    stride = width + 2
    border = b"." * stride
    board = bytearray(border)
    for row in rows:
        require(len(row) == width and not row.strip(b".#S"), "invalid row")
        board.extend(b"." + row + b".")
    board.extend(border)
    require(board.count(b"S") == 1, "expected exactly one start")
    queue = deque([board.index(b"S")])
    best = first = step = 0
    while queue:
        step += 1
        size = len(queue)
        if size > best:
            first, best = step, size
        for _ in range(size):
            v = queue.popleft()
            for u in (v - 1, v + 1, v - stride, v + stride):
                if board[u] == 35:
                    board[u] = 46
                    queue.append(u)
    return first, best


def boards():
    example = [b"#..", b"##.", b"S##", b"##.", b"#.."]
    require(simulate(example) == (3, 5), "sample")
    data = (DATA / "density/board.txt").read_bytes().splitlines()
    h, w = map(int, data[0].split())
    require(h == len(data) - 1 and w == len(data[1]) and h*w == 1030145, "size")
    n, t = simulate(data[1:])
    require((n, t) == (1467, 167557), "density board")
    print(f"BFS verified  5/15 and {t}/{h*w} at round {n}")


def synchronized_routes():
    """Read the saved boards without the constructors or their coordinate helpers."""
    for d in range(98, 107, 2):
        header, *rows = (DATA / f"sectors/boards/{d}.txt").read_bytes().splitlines()
        require(header == b"169 169" and len(rows) == len(rows[0]) == 169, "route size")
        require(simulate(rows) == (d - 8, 64), f"first peak at distance {d}")
        sites = {(x - 84, y - 84) for y, row in enumerate(rows)
                 for x, cell in enumerate(row) if cell != ord(".")}
        require(rows[84][84] == ord("S") and len(sites) == (1305 if d == 106 else 1251 + d),
                f"route size or start at distance {d}")
        layer = {(0, 0)}
        for _ in range(d):
            sites -= layer
            layer = {(x + dx, y + dy) for x, y in layer
                     for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))} & sites
        targets = {(i, j) for i in range(-98, 99, 28) for j in range(-70, 71, 20)}
        require(layer == sites and {(x + y, x - y) for x, y in layer} == targets,
                f"exact target layer at distance {d}")

    header, *rows = (DATA / "river/boards/best.txt").read_bytes().splitlines()
    require(header == b"357 357" and len(rows) == len(rows[0]) == 357
            and simulate(rows) == (212, 2112), "best module assembly")
    with (DATA / "river/results.csv").open(newline="") as f:
        results = list(csv.DictReader(f))
    require(len(results) == 4371, "module count")
    winners = []
    for i, row in enumerate(results, 1):
        h, w = int(row["height"]), int(row["width"])
        u = int(row["u"])
        require(int(row["line"]) == i and h == w and 2 <= int(row["h"]) < int(row["old_h"])
                and u in (44, 46) and int(row["relaxed_mask"]) & (1 << ((u - 32) // 2)),
                f"module row {i}")
        ratio = Fraction(64 * int(row["F"]), h * w)
        require(ratio <= Fraction(2112, 127449), f"module density {i}")
        if ratio == Fraction(2112, 127449):
            winners.append(i)
    require(winners == [2614, 2630, 2828], "best module rows")
    require([int(results[i]["relaxed_mask"]) for i in (0, 721)] == [128, 64],
            "incompatible optimal forks")
    print("Routes verified  5 target layers, 4371 module records, peak 2112/127449")


def frames():
    cases = [
        ("plume", "base", (131, 131, 0, 0)),
        ("plume", "six0", (126, 120, 6, 3)),
        ("plume", "six1", (126, 120, 6, 3)),
        ("sprout", "six", (128, 122, 6, 3)),
        ("sprout", "seven", (128, 121, 7, 4)),
        ("sprout", "eight", (127, 119, 8, 4)),
        ("harbor", "nine", (127, 118, 9, 5)),
        ("wharf", "last", (125, 90, 35, 31)),
        ("wharf", "forty", (124, 84, 40, 37)),
        ("ford", "first", (123, 82, 41, 39)),
        ("ford", "high", (94, 25, 69, 101)),
        ("ford", "back", (92, 23, 69, 103)),
        ("ford", "pure", (69, 0, 69, 127)),
        ("ford", "last", (65, 0, 65, 131)),
        ("frontiers/dusk", "old", (98, 30, 68, 94)),
        ("frontiers/dusk", "best", (99, 31, 68, 95)),
    ]
    for slug, name, expected in cases:
        rows = (DATA / slug / (name + ".txt")).read_text().splitlines()
        scores = frame.score(rows)
        require(tuple(scores[k] for k in ("F", "old", "M", "e")) == expected, name)
    print("Fixed-frame examples verified ", ", ".join(name for _, name, _ in cases))
    relaxed = (DATA / "lantern/both.txt").read_text().splitlines()
    result = frame.score(relaxed, free_l20=True)
    require(result == {"F": 129, "L20": [(12, 4), (12, 6), (14, -6), (14, -4)],
                       "missing": [(14, 6), (16, -6)]}, "free L20")
    try:
        frame.score(relaxed)
    except ValueError as error:
        require("distance 20" in str(error), "fixed L20 diagnostic")
    else:
        raise AssertionError("A fixed-L20 board must retain both roots")
    early = (DATA / "lantern/early.txt").read_text().splitlines()
    require(frame.score(early, free_l18=True) == {
        "F": 130, "L18": [(12, 4), (14, 4), (16, -4)], "L20": [(12, 6), (16, -6)]
    }, "free L18")
    try:
        frame.score(early, free_l20=True)
    except ValueError as error:
        require("distance 18" in str(error), "fixed L18 diagnostic")
    else:
        raise AssertionError("Free L20 must keep the L18 check")
    print("Relaxed frame examples verified  129 with both roots absent, 130 after adding an L18 cell")


def overlap(slug, expected):
    report = (DATA / f"{slug}/upper-report.txt").read_text()
    widths = re.findall(r"^width (\d+) bias (\d+) cap (\d+)$", report, re.M)
    limits = re.findall(r"^missing (\d+) excluded (\d+) listed (\d+) high (\d+)$", report, re.M)
    bounds = re.findall(r"^upper (\d+)/(\d+)$", report, re.M)
    require(len(widths) == len(limits) == len(bounds) == 3, "three overlaps")
    offset, denominator = 405000000, 2 * 10**9
    excess = int(re.search(r"small cap \d+ reached (\d+)", report)[1]) - offset
    for n, (step, scores, result) in enumerate(zip(widths, limits, bounds), 5):
        width, bias, cap = map(int, step)
        missing, excluded, listed, positive = map(int, scores)
        require(width == n and cap > 0 and 3 * excess <= missing <= bias, "missing corner")
        require(excluded <= bias and (positive > 0) == (listed > bias), "overlap threshold")
        if slug == "nook" and n >= 6:
            require(missing == max(3 * excess, 2 * excess + cap), "two or three windows")
            require(n != 7 or positive == 0, "no positive windows at width seven")
        offset, denominator = 4 * offset + bias, 4 * denominator
        excess = max(0, listed - bias)
        require(tuple(map(int, result)) == (offset + excess, denominator), "overlap bound")
    hi = Fraction(offset + excess, denominator)
    record = (DATA / f"{slug}/exact-report.txt").read_text().strip()
    require(record == f"upper {hi}" and hi == expected, f"{slug} report")
    return hi


def seven_windows(slug):
    folder = DATA / slug
    report = (folder / "upper-report.txt").read_text()
    k5 = 4 * 405000000 + 195000000
    cut, cap6 = 81500000, 90376400
    require(f"width 6 cut {cut} simple 80434331\n" in report, f"{slug} width six cut")
    peaks = re.findall(r"^six children ([234]) candidates .* peak (\d+)$", report, re.M)
    require([n for n, _ in peaks] == ["2", "3", "4"] and
            all(int(v) <= cap6 for _, v in peaks), f"{slug} width six cases")
    easy = 3 * (cap6 - cut) + 2 * 3700000
    limit = 34415845
    require(f"width 7 prices 820239 cap 3700000 simple {easy}\n" in report and easy <= limit,
            f"{slug} incomplete cases")
    [counts] = re.findall(r"^seven tested \d+ over (\d+) disagree (\d+) inconsistent (\d+) "
                          r"lose (\d+) before \d+ peak (\d+)$", report, re.M)
    total, conflict, impossible, lost, peak = map(int, counts)
    require(total == conflict + impossible + lost and peak <= limit, f"{slug} exclusions")
    require(4 * 25 * 400000000 + 36 * 100000000 <= 64 * 10**9, "two deductions")
    num, den = 4 * (4 * k5 + cut) + limit, 128 * 10**9
    hi = Fraction(num, den)
    require(report.endswith(f"upper {num}/{den}\n") and hi == Fraction(5880083169, 25600000000)
            and (folder / "exact-report.txt").read_text() == f"upper {hi}\n", f"{slug} report")
    return hi


def assembly(lo):
    folder = DATA / "assembly"
    shift = (folder / "shift/checks.txt").read_text()
    twenty = (folder / "twenty/checks.txt").read_text()
    maple = (folder / "maple/checks.txt").read_text()
    acorn = (folder / "acorn" / "checks.txt").read_text()
    require("height 36 tiles 32 copies 549755813888\n" in acorn and
            "joins 1061 largest tail 14\n" in acorn, "acorn assembly")
    cases = acorn.split("conditional C D W B time fixed slots need area numerator surplus\n")[1]
    seen = set()
    for row in cases.splitlines():
        c, d, w, b, t, base, slots, f, area, n, extra = map(int, row.split())
        require(area == 8*w*b and slots > 0 and n == base+slots*f and
                250*n-51*area == extra > 0 and 250*(n-slots) < 51*area and t > d,
                "acorn conditional arithmetic")
        seen.add((c, d, f))
    require(seen == {(c, c+e, f) for c, f in [(30, 273), (32, 282)] for e in (21, 23, 25)},
            "acorn slots")
    for line in ("masks 281 [(53, 64), (55, 22)]", "masks 272 [(55, 9)]",
                 "from 94 cost 6 best 749 998 1466", "leaves 21 copies 524288 selected 134471 143712 103685"):
        require(line + "\n" in maple, "maple gates and copies")
    for k, answer in [(7, "280 kept 280 edits 0 ways 1"), (8, "281 kept 275 edits 20 ways 2"),
                      (9, "281 kept 275 edits 20 ways 2")]:
        require(f"last {k} best {answer}\n" in twenty, f"node 25 last {k} steps")
    for path, report, marker, expected in [
        ("shift/small", shift, "small height ", Fraction(37563, 185152)),
        ("shift/large", shift, "large height ", Fraction(5997961, 29501440)),
        ("shift/large", twenty, "replace copies 42848\n", Fraction(18015307, 88504320)),
        ("twenty/pack", twenty, "repack copies 44774\n", Fraction(18215557, 89409760)),
        ("maple/pack", maple, "maple replay\n", Fraction(10433367, 51199072)),
        ("acorn/pack", acorn, "acorn replay\n", Fraction(152101483873019, 746282024851584)),
    ]:
        part = report.split(marker)[1].split("lower ")[0]
        header = (folder / (path + ".txt")).read_text().splitlines()[0]
        w, b, count = map(int, header.split())
        scores = re.findall(r"^([0-7]) w (\d+) b (\d+) c (\d+) cells \d+ D (\d+) F (\d+)$", part, re.M)
        require(len(scores) == 8 and len({s[4] for s in scores}) == 1, f"{path} common depth")
        for i, row in enumerate(scores):
            require(tuple(map(int, row[:4])) == (i, w-2*(i & 1), b-(i & 2), b-2*(i >> 2)),
                    f"{path} root sizes")
        total = sum(int(s[5]) for s in scores)
        require(f"W {w} B {b} nodes {count}\n" in part and
                part.endswith(f"total {total} area {8*w*b}\n") and
                Fraction(total, 8*w*b) == expected and f"lower {expected}\n" in report,
                f"{path} lower certificate")
        goal = Fraction(507, 2500) if report == shift else Fraction(407, 2000)
        require(expected > lo and expected > goal, f"{path} improves lower bound")
        lo = expected
    return lo


def interval():
    log = (DATA / "summit/checks.txt").read_text()
    lo = Fraction(1875540489953098994293643422263, 9248718647319666452716314411088)
    require(log.count("ratio " + str(lo) + " percent") == 2, "two lower certificates")
    crest = (DATA / "crest/checks.txt").read_text()
    packs = re.findall(r"^record (\d+) height (\d+) W (\d+) B (\d+) D \d+\ntotal (\d+)$", crest, re.M)
    require(len(packs) == 2, "first and last records")
    first, height, w, b, n = map(int, packs[0])
    require((first, height) == (1, 97) and n - 8*w*b*lo == 4, "first gain")
    last, height, w, b, n = map(int, packs[1])
    require((last, height) == (557, 352) and "candidate packs 21303 records 557" in crest,
            "arbitrary tree enumeration")
    lo = Fraction(n, 8*w*b)
    cap = lo + Fraction(1, 10**108)
    require(f"lower {lo}\n" in crest and f"family upper {cap}\n" in crest
            and int(lo * 10**107) == int(cap * 10**107) and cap < Fraction(507, 2500),
            "restricted family interval")
    lo = assembly(lo)
    report = (DATA / "stone/upper-report.txt").read_text()
    vals = [int(re.search(word + r" bound (\d+)", report)[1])
            for word in ("missing", "skipped", "listed")]
    hi = Fraction(max(vals), 8 * 10**9)
    record = (DATA / "stone/exact-report.txt").read_text().strip()
    require(record == f"upper {hi}" and hi == Fraction(919958153, 4000000000), "upper report")
    stone = hi
    previous = overlap("loft", Fraction(588413, 2560000))
    nook = overlap("nook", Fraction(58827, 256000))
    hi = seven_windows("panes")
    require(Fraction(1, 5) < lo < hi < nook < previous < stone < Fraction(23, 100), "interval")
    with localcontext() as ctx:
        ctx.prec = 36
        for k, x in [("lower", lo), ("upper", hi)]:
            print(k, 100 * Decimal(x.numerator) / x.denominator, "%")
    print("Report arithmetic only. See REPRODUCE.md for full verification.")


def check_percent_escapes(path, text):
    """GitHub drops the backslash in a bare $...$ or $$...$$ percentage."""
    unprotected = re.sub(r"(?ms)^```.*?^```|\$`[^`\n]+`\$", "", text)
    require(r"\%" not in unprotected,
            f"{path}: protect TeX percentages with a math fence or $`...`$")


def links():
    studies = catalog.check()
    docs = list(ROOT.glob("*.md")) + list(DATA.rglob("*.md")) + list((ROOT / ".github").rglob("*.md"))
    index = (ROOT / "INDEX.md").read_text()
    gallery = (ROOT / "index.html").read_text()
    pages = {f"studies/{slug}/README.md" for slug in studies}
    html = {p.relative_to(ROOT).as_posix() for p in DATA.rglob("*.html")}
    require(all("]("+p+")" in index for p in pages), "study index")
    require(set(re.findall(r'href="([^"]+)"', gallery)) == html, "gallery")
    for path in html:
        page = ROOT / path
        for url in re.findall(r'href="([^"]+)"', page.read_text()):
            parts = urlsplit(url)
            if parts.scheme or not parts.path:
                continue
            target = (page.parent / unquote(parts.path)).resolve()
            require(target.is_relative_to(ROOT) and target.is_file(), f"{path} {url}")
            if parts.fragment and target.suffix == ".md":
                require(f'id="{parts.fragment}"' in target.read_text(), f"{path} {url}")
    count = 0
    for path in docs:
        text = path.read_text()
        check_percent_escapes(path, text)
        for url in re.findall(r"\]\(([^)\n]+)\)", text):
            parts = urlsplit(url)
            if parts.scheme == "https":
                continue
            target = (path.parent / unquote(parts.path)).resolve() if parts.path else path
            require(target.is_relative_to(ROOT) and target.exists(), f"{path.name} {url}")
            if parts.fragment:
                require(f'id="{parts.fragment}"' in target.read_text(), f"anchor {url}")
            count += 1
    with (DATA / "overnight/bounds.csv").open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            require(row["url"] == "../" + row["id"] + "/README.md", row["url"])
            require((DATA / "overnight" / row["url"]).is_file(), row["url"])
    print(f"Index verified  {count} local links, {len(pages)} directories, {len(html)} demos")


def digests():
    lines = (ROOT / "SHA256SUMS").read_text().splitlines()
    names = set()
    for line in lines:
        digest, name = line.split("  ", 1)
        require(name not in names, f"duplicate checksum for {name}")
        names.add(name)
        path = (ROOT / name).resolve()
        require(path.is_relative_to(ROOT), name)
        require(catalog.digest(path) == digest, name)
    for pattern in ("**/*.md", "00-timeline/catalog.tsv", "**/*.html", "*/*.pdf"):
        for path in DATA.glob(pattern):
            require(path.relative_to(ROOT).as_posix() in names, f"missing checksum for {path}")
    print(f"SHA-256 verified  {len(lines)} files")


if __name__ == "__main__":
    boards()
    synchronized_routes()
    frames()
    interval()
    links()
    digests()
