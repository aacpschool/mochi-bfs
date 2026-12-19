"""Verify both directions at 69 new sites. No external data are needed."""

import json
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory

from examples import ENDS, ROOT, check_examples
from geometry import geometry
from junction import excerpt, verify_split
from search import compute


def table(name, folder=None, focus=False):
    text = (ROOT / name).read_text()
    rows = [tuple(map(int, line.split())) for line in text.splitlines()]
    assert rows == sorted(rows)
    assert len(rows) == len({(m, c, k) for m, c, k, o in rows})
    assert all(m in (32, 33) and 0 <= c <= 3 and k >= 0 and 0 <= o < 256 for m, c, k, o in rows)
    if folder is not None:
        found = excerpt(folder, focus)
        assert rows == found, name
    return rows


def check_tables(orig, focus):
    verify_split(32, orig, focus, ENDS[:3])
    verify_split(33, orig, focus, ENDS[3:])


def main():
    ap = ArgumentParser(description=__doc__)
    options = ap.add_mutually_exclusive_group()
    options.add_argument("--quick", action="store_true", help="use both stored summaries")
    options.add_argument(
        "--focus", action="store_true", help="recompute only the new left search"
    )
    ap.add_argument("--jobs", type=int, default=1, help="concurrent lower panels")
    args = ap.parse_args()
    assert args.jobs > 0
    geometry()
    data = check_examples()
    html = (ROOT / "pier.html").read_text(encoding="utf8")
    assert data == json.loads(
        html.split('<script id="data" type="application/json">')[1].split("</script>")[0]
    )

    with TemporaryDirectory() as name:
        temp = Path(name)
        if not (args.quick or args.focus):
            compute(temp, args.jobs)
            orig = table("edges.txt", temp)
        else:
            print("Using the stored 094 excerpt.")
            orig = table("edges.txt")
        if not args.quick:
            compute(temp, args.jobs, True)
            focus = table("count.txt", temp, True)
        else:
            print("Using the stored left count.")
            focus = table("count.txt")
        check_tables(orig, focus)


if __name__ == "__main__":
    main()
