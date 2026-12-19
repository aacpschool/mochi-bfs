"""Rebuild studies 095–097 in a scratch directory, using only Python and g++."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

DATA = Path(__file__).resolve().parents[1] / "studies"
ENTROPY, SECTORS, RIVER = (DATA / name for name in ("entropy", "sectors", "river"))


def compare(generated, original):
    if generated.read_bytes() != original.read_bytes():
        raise ValueError(f"Output differs from {original.relative_to(DATA)}")


def verify(work, examples):
    def python(script):
        subprocess.run([sys.executable, "-B", script], cwd=work, check=True)

    def replay(study, name):
        binary = work / name
        subprocess.run(["g++", "-O3", "-std=c++17", study / (name + ".cpp"),
                        "-o", binary], cwd=work, check=True)
        report = subprocess.check_output([binary], cwd=work)
        print(report.decode(), end="", flush=True)
        if report != (study / "checks.txt").read_bytes():
            raise ValueError(f"Unexpected results from {name}")

    python(ENTROPY / "verify.py")
    python(ENTROPY / "interval.py")
    if not examples:
        python(ENTROPY / "small.py")
        python(ENTROPY / "profile.py")

    python(SECTORS / "routes.py")
    python(SECTORS / "diagram.py")
    compare(work / "routes.svg", SECTORS / "routes.svg")
    for d in range(98, 107, 2):
        board = Path("boards") / f"{d}.txt"
        compare(work / board, SECTORS / board)
    shutil.copyfile(DATA / "crest/library.txt", work / "library.txt")
    if examples:
        shutil.copyfile(RIVER / "results.csv", work / "results.csv")
    else:
        replay(SECTORS, "sectors")
        replay(RIVER, "modules")
        compare(work / "results.csv", RIVER / "results.csv")

    python(RIVER / "build.py")
    for path in ("boards/best.txt", "explore.html"):
        compare(work / path, RIVER / path)
    print("Example checks passed." if examples else "Studies 095–097 reproduced.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--examples", action="store_true",
                        help="use the published CSV and skip C++ and the larger Python checks")
    parser.add_argument("--out", type=Path, help="save the boards in a new directory")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="mochi-") as tmp:
        work = Path(tmp)
        verify(work, args.examples)
        if args.out:
            shutil.copytree(work / "boards", args.out)
