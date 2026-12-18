"""Rebuild all three integer reports. No cached windows or prices are read."""
from fractions import Fraction
from hashlib import sha256
import lzma
from pathlib import Path
import subprocess
import tempfile

SRC = Path(__file__).resolve().parent
DIGESTS = {
    "strip.bin": "a32ebdd21dca446fa7cf7a32ea3d48da745694597da598b445c7aa54bc7302a2",
    "marks.bin": "9b104e1ed64b2d10d6841bc5eb3cdc07e7e88906518f5384b566cf99278fdf24",
}


def rebuild(tmp, program, report):
    print("Running", program, flush=True)
    exe = tmp / program
    subprocess.run(["g++", "-std=c++17", "-O3", str(SRC / (program + ".cpp")),
                    "-o", str(exe)], cwd=tmp, check=True)
    got = subprocess.check_output([str(exe)], cwd=tmp)
    print(got.decode(), end="", flush=True)
    assert got == (SRC / report).read_bytes(), report
    return got.decode().splitlines()


def ratio(lines):
    # Recheck the normalization and every transfer of the excess to the next level.
    offset, denom = 405000000, 2_000_000_000
    high = 466855005 - offset
    assert "small cap 466855005 reached 466855005" in lines
    assert "admissible distances 1847613186" in lines
    steps = iter(line.split() for line in lines
                 if line.startswith(("width ", "missing ", "upper ")))
    for n in (5, 6, 7):
        _, width, _, bias, _, cap = next(steps)
        assert int(width) == n and int(cap) > 0
        bias = int(bias)
        _, missing, _, excluded, _, listed, _, positive = next(steps)
        assert 3 * high <= int(missing) <= bias and int(excluded) <= bias
        high = max(0, int(listed) - bias)
        assert (high > 0) == (int(positive) > 0)
        offset, denom = 4 * offset + bias, 4 * denom
        assert next(steps) == ["upper", f"{offset + high}/{denom}"]
    assert next(steps, None) is None
    value = Fraction(offset + high, denom)
    assert value == Fraction(588413, 2560000) < Fraction(919958153, 4000000000)
    assert 100 * value == Fraction("22.9848828125")
    assert (SRC / "exact-report.txt").read_text() == f"upper {value}\n"
    return value


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        for name, digest in DIGESTS.items():
            data = lzma.decompress((SRC / (name + ".xz")).read_bytes())
            assert sha256(data).hexdigest() == digest, name
            (tmp / name).write_bytes(data)
        for name in ("paths.txt", "bends.txt", "mix.txt"):
            (tmp / name).write_bytes((SRC / name).read_bytes())
        rebuild(tmp, "sample", "geometry-report.txt")
        rebuild(tmp, "symmetry", "symmetry-report.txt")
        value = ratio(rebuild(tmp, "verify", "upper-report.txt"))
        print("Verified upper bound", value, "= 22.9848828125%")


if __name__ == "__main__":
    main()
