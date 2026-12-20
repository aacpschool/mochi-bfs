"""Check every displayed crossing. --full rebuilds the four classes and six cuts."""

import argparse
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from reservoir import DIST, HERE, header, layers, shortlist

# isort: split
from moves import check


def replay():
    with TemporaryDirectory() as tmp:
        exe = Path(tmp) / "scan"
        subprocess.run(
            [
                os.environ.get("CXX", "c++"),
                "-std=c++17",
                "-O3",
                HERE / "scan.cpp",
                "-o",
                exe,
            ],
            check=True,
        )
        path = Path(tmp) / "layers"
        with path.open("w") as f:
            header(f)
            print(len(layers()), file=f)
            for z, t in layers():
                print(t, f"{z:0137x}", file=f)
            for tag, k in DIST.items():
                print(*tag, k, file=f)
        with path.open() as f:
            lines = subprocess.check_output([exe], stdin=f, text=True).splitlines()
        assert sorted(lines) == (HERE / "pairs.txt").read_text().splitlines()
        print("shortlist", len(shortlist()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    check()
    if args.full:
        replay()
