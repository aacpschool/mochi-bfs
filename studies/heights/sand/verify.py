"""Rebuild the integer certificates and check the constructions."""

import math
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import frontier
import paths
import thin


def potentials():
    cases = []
    for h in range(5, 14):
        prices = frontier.tariffs(h)
        if not prices:
            continue
        for parity in range(2):
            data = [f"{h} {parity} {len(prices)}"]
            for d, p, q in prices:
                c = p if parity else q
                scale = math.lcm(c.denominator, d.denominator)
                data.append(f"{scale} {scale * c} {scale * d}")
            cases.append("\n".join(data))
    spec = str(len(cases)) + "\n" + "\n".join(cases) + "\n"
    print("height parity vertices edges max_potentials", flush=True)
    with TemporaryDirectory() as folder:
        exe = Path(folder) / "bounds"
        src = Path(__file__).with_name("bounds.cpp")
        subprocess.run(
            ["c++", "-O3", "-std=c++17", "-Wall", "-Wextra", src, "-o", exe], check=True
        )
        subprocess.run([exe], text=True, input=spec, check=True)


def main():
    frontier.verify()
    thin.check()
    paths.check()
    potentials()


if __name__ == "__main__":
    main()
