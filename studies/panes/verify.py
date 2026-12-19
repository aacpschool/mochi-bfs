"""One integer upper bound from widths four to seven. No generated sources."""

import lzma
import os
import subprocess
from argparse import ArgumentParser
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import examples
import shells

HERE = Path(__file__).resolve().parent
NOOK = HERE.parent / "nook"
DIGESTS = {
    "strip.bin": "a32ebdd21dca446fa7cf7a32ea3d48da745694597da598b445c7aa54bc7302a2",
    "marks.bin": "9b104e1ed64b2d10d6841bc5eb3cdc07e7e88906518f5384b566cf99278fdf24",
    "strips.txt": "60737db1db4091980e34c195213546031c66c9649a91cfe26fa06ff071598f69",
    "seven.txt": "f035dd6eb5afeb23744cc17d84d609179a87bdb13fb1a7564ec3707848a23611",
}


def run(tmp, name, report):
    exe = tmp / name
    subprocess.run(
        [
            os.environ.get("CXX", "c++"),
            "-O3",
            "-std=c++17",
            "-I",
            NOOK,
            HERE / (name + ".cpp"),
            "-o",
            exe,
        ],
        check=True,
    )
    print("Checking", name, flush=True)
    result = subprocess.check_output([exe], cwd=tmp)
    assert result == (HERE / report).read_bytes(), name
    print(result.decode(), end="", flush=True)


def tables(tmp):
    for name, digest in DIGESTS.items():
        path = NOOK if name.endswith(".bin") else HERE
        raw = lzma.decompress((path / (name + ".xz")).read_bytes())
        assert sha256(raw).hexdigest() == digest
        (tmp / name).write_bytes(raw)
    for name in ("paths.txt", "bends.txt", "mix.txt"):
        (tmp / name).write_bytes((NOOK / name).read_bytes())
    (tmp / "shift.txt").write_bytes((HERE / "shift.txt").read_bytes())


def check_example(code):
    assert len(code) == 49
    html = (HERE / "sieve.html").read_text()
    assert f'const witness="{code}";' in html
    grid = [code[i : i + 7] for i in range(0, 49, 7)]
    assert "\n".join(grid) in (HERE / "README.md").read_text()

    def corners(i, j):
        return {(i + a, j + b) for a in (0, 1) for b in (0, 1)}

    supply = set()
    for i in range(6):
        for j in range(6):
            labels = {grid[a][b] for a, b in corners(i, j)}
            if "1" in labels and labels <= {"0", "1"}:
                supply.update(corners(i, j))
    goals = {(i, j) for i in (1, 2) for j in (2, 3, 4)}
    for i, j in goals:
        assert {grid[a][b] for a, b in corners(i, j)} == {"0"}
        assert supply & corners(i, j)

    def around(i, j):
        return corners(i - 1, j - 1)

    assert grid[4][4] == "2"
    options = {
        (i, j)
        for i, j in around(4, 4)
        if all(grid[a][b] in "012?" for a, b in corners(i, j))
    }
    assert options == {(3, 3)}
    assert all(
        around(i, j) <= goals or (i, j) in corners(3, 3) for i, j in corners(2, 3)
    )


def check_bound(raw):
    report = (HERE / "upper-report.txt").read_text()
    assert "small cap 466855005 reached 466855005" in report
    assert "admissible distances 1847613186" in report
    assert "width 5 bias 195000000 cap 12960000" in report
    lines = report.splitlines()

    def row(prefix):
        [line] = [s for s in lines if s.startswith(prefix)]
        return line.split()

    check_example(row("strongest ")[1])
    cap6, shift = shells.charges(lines)
    assert cap6 == 90376400
    high = 24_348_701
    omitted, skipped, top, count = map(int, row("missing ")[1::2])
    assert 3 * (466855005 - 405000000) <= omitted <= 195000000
    assert skipped <= 195000000 and top == 195000000 + high and count == 2832578
    k5 = 4 * 405_000_000 + 195_000_000
    assert int(row("missing ")[5]) == high + 195_000_000
    assert f"upper {k5 + high}/8000000000" in lines
    ordinary = row("ordinary ")
    p, s = int(ordinary[3]), int(ordinary[-1])
    cut, simple = map(int, row("width 6 ")[3::2])
    assert simple == 3 * high + shift <= cut
    assert high + 2 * s + shift <= cut
    assert int(row("two adjacent ")[-1]) <= cut
    assert 4 * high + 4 * max(p, s) + shift <= 400_000_000
    for size in range(2, 5):
        assert int(row(f"six children {size} ")[-1]) <= cap6
    n, cap7, simple7 = map(int, row("width 7 ")[3::2])
    assert n == raw.count(b"\n") == 820239 and cap7 == 3_700_000
    high7 = cap6 - cut
    assert 4 * (high7 + cap7) <= 100_000_000
    limit = 34_415_845
    assert simple7 == 3 * high7 + 2 * cap7 <= limit
    _, above, conflicts, impossible, lost, before, peak = map(
        int, row("seven tested ")[2::2]
    )
    assert above == conflicts + impossible + lost and peak <= limit < before
    assert 4 * 25 * 400_000_000 + 36 * 100_000_000 <= 64 * 10**9
    num = 4 * (4 * k5 + cut) + limit
    den = 128 * 10**9
    assert lines[-1] == f"upper {num}/{den}"
    value = Fraction(num, den)
    assert (HERE / "exact-report.txt").read_text() == f"upper {value}\n"
    assert value < Fraction(18375941, 80000000)
    return value


def main():
    if not __debug__:
        raise SystemExit("Enable assertions for this verifier.")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    opts = parser.parse_args()
    examples.main()
    shells.examples()
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        tables(tmp)
        value = check_bound((tmp / "seven.txt").read_bytes())
        run(tmp, "symmetry", "symmetry-report.txt")
        run(tmp, "sample", "geometry-report.txt")
        if opts.quick:
            print("Large enumeration skipped. Report arithmetic and real boards only.")
        else:
            run(tmp, "verify", "upper-report.txt")
            print("Verified upper bound")
    print(value, "=", str(100 * Decimal(value.numerator) / value.denominator) + "%")


if __name__ == "__main__":
    main()
