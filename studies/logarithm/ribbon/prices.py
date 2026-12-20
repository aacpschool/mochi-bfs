"""Propose e**theta for the one-parameter upper bound. Rounding is checked separately."""

from math import exp, log, log1p

C = 834000 / 3336011
LO = 18215557 / 89409760
HI = 5880083169 / 25600000000


def proposal(c, r):
    eps = 1 - r / C

    def rising(theta):
        p = 2 / (exp(theta) + 2)
        lam = log1p(2 * exp(-theta))
        threshold = 2 * eps * (lam + p * theta) / (3 * (1 - p) + 4 * p * eps)
        return theta / 2 - lam / 6 >= 1 / c and threshold <= 1 / c

    left, right = log(2), 2 / c + log(2 + c) + 10
    for _ in range(80):
        mid = (left + right) / 2
        if rising(mid):
            right = mid
        else:
            left = mid
    return f"{exp(right):.10f}"


def main():
    points = {i / 10 for i in range(5, 121)} | {
        3.241,
        4.329,
        7.2212,
        7.86,
        8.1776,
        8.9577,
        15,
        20,
        50,
        100,
    }
    for c in sorted(points):
        print(f"{c:g}", proposal(c, LO), proposal(c, HI))


if __name__ == "__main__":
    main()
