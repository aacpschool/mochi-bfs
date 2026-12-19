"""The optional-source scan from ports with a marker at every decided face."""

import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from layers import HERE, bounds

# layers adds the sibling study paths before these imports.
# isort: split
from problem import domains, encode, problem
from run import scan

EXPECTED = {
    30: ((272, 235, 0), (549, 14, 1683990430, 67640295)),
    32: ((281, 242, 0), (571, 15, 3546708712, 197594441)),
}


def build(folder):
    src = (HERE.parent / "ports" / "scan.cpp").read_text()
    for old, new in [
        ("PREC = 32 * UNIT", "PREC = 1024 * UNIT"),
        ("q.type == 3 && hi < 2", "q.type == 3 && hi == 1"),
    ]:
        assert src.count(old) == 1
        src = src.replace(old, new)
    path = folder / "outside.cpp"
    path.write_text(src)
    exe = folder / "outside"
    subprocess.run(
        [os.environ.get("CXX", "c++"), "-std=c++17", "-O3", str(path), "-o", str(exe)],
        check=True,
    )
    return exe


def data(c):
    required, possible = bounds(c)
    _, seq, args = problem(c, 15)
    values, faces = domains(c, 15)
    assert required <= possible <= {(2 * x - 1, 2 * y - 31) for x, y in faces}
    h = (30 + c) // 2 - 1
    w = 20
    raw = list(map(int, encode(w, h, 9, values, faces).split()))
    # The last (w+1)*(h+1) entries describe the faces, in row order.
    for x, y in faces:
        p = (2 * x - 1, 2 * y - 31)
        i = -(w + 1) * (h + 2 - y) + x - 1
        assert raw[i] == 1
        raw[i] = 2 if p in required else 1 if p in possible else 3
    assert len(faces) < 1024
    return " ".join(map(str, raw)) + "\n", seq, args


def verify():
    with TemporaryDirectory() as folder:
        exe = build(Path(folder))
        for c, expected in EXPECTED.items():
            print("checking", c, flush=True)
            status = scan(exe, *data(c), 26)[:2]
            print("scan", c, *status, flush=True)
            assert expected == status


if __name__ == "__main__":
    verify()
