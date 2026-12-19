"""Reproduce the finite parts of the proof and compare independent bounds."""

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("Enable assertions")


def run(*args):
    return subprocess.run(
        args, cwd=HERE, check=True, stdout=subprocess.PIPE, text=True
    ).stdout


def main():
    with TemporaryDirectory() as tmp:
        data = []
        for name in ("edge", "corners"):
            exe = Path(tmp) / name
            run(
                *shlex.split(os.getenv("CXX", "c++")),
                "-std=c++17",
                "-pedantic-errors",
                "-O3",
                "-Wall",
                "-Wextra",
                name + ".cpp",
                "-o",
                exe,
            )
            data.append(run(exe))
    rows = data[0].splitlines()
    upper = [list(map(int, z.split())) for z in rows[rows.index("upper") + 1 :]]
    assert len(upper) == 6 and all(len(row) == 6 for row in upper)
    book = json.loads((HERE / "book.json").read_text())
    assert upper == book["table"]
    html = (HERE / "snake.html").read_text()
    start = '<script type="application/json" id="book">'
    assert html.count(start) == 1
    assert json.loads(html.split(start)[1].split("</script>")[0]) == book
    data.append(run(sys.executable, "-B", "paths.py"))
    report = "".join(data)
    assert report == (HERE / "report.txt").read_text()
    print(report, end="")
    print("All 36 upper bounds agree with the construction and the interactive table.")


if __name__ == "__main__":
    main()
