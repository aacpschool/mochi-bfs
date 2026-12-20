"""Exhaustive integer verification, with no optimizer or other studies required."""

import lzma
import os
import subprocess
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from extend import prove

HERE = Path(__file__).resolve().parent
BANDS = "73f4b8ab3743480f5d8640a2c2abff5eb0bebedeac25c042dee6da0b281c3dc1"


def percentage(q, places=8):
    scale = 10**places
    a = -(-100 * scale * q.numerator // q.denominator)
    return f"{a // scale}.{a % scale:0{places}d}%"


def main():
    if not __debug__:
        raise SystemExit("Please enable assertions")
    data = (HERE / "bands.txt.xz").read_bytes()
    assert sha256(data).hexdigest() == BANDS
    with TemporaryDirectory() as tmp:
        exe = Path(tmp) / "verify"
        high = Path(tmp) / "high"
        compiler = os.environ.get("CXX", "c++")
        subprocess.run(
            [compiler, "-std=c++17", "-O3", HERE / "verify.cpp", "-o", exe], check=True
        )
        subprocess.run([exe, high], input=lzma.decompress(data), check=True)
        cover = prove(high)

    c = 1 / (4 * (1 + Fraction(22000, 16_000_000 * cover)))
    assert c == Fraction(834000, 3336011) < Fraction(1, 4)
    old = Fraction(163299142742, 653427113213)
    b = Fraction(80215354091, 54279252040) + 1 / (2 * old)
    lower = Fraction(18215557, 89409760)
    upper = Fraction(5880083169, 25600000000)
    print("C", c, percentage(c))
    print("beta  lower(031)  upper(033,102)  upper(114,102)")
    for beta in [
        Fraction(0),
        Fraction(1, 20),
        Fraction(1, 10),
        Fraction(1, 4),
        Fraction(1, 3),
        Fraction(1, 2),
        Fraction(3, 5),
        Fraction(2, 3),
    ]:
        t = 1 - 3 * beta / 2
        bot = lower * t
        old_bound = min(upper, old * (1 - beta), t / b)
        new_bound = min(old_bound, c * t)
        bot_truncated = int(10**10 * bot)
        print(
            beta,
            f"{bot_truncated // 10**8}.{bot_truncated % 10**8:08d}%",
            percentage(old_bound),
            percentage(new_bound),
        )


if __name__ == "__main__":
    main()
