"""Propose rational prices for verify.py. Numerical optimization is optional."""

from math import exp, log, log1p

U = 163299142742 / 653427113213
B = 80215354091 / 54279252040 + 1 / (2 * U)
LO = 18215557 / 89409760
HI = 5880083169 / 25600000000


def trial(c, r, theta):
    lam = log1p(2 * exp(-theta))

    def score(w):
        p = w + (lam - w) * 2 / 3
        q = w / U + (lam - w) * 2 * B / 3
        excess = max(0.0, (theta - w) / 2 - 1 / c)
        return (p + excess) / (1 / c + excess + r * q), w / lam

    return min(score(w) for w in (0.0, lam, max(0.0, min(lam, theta - 2 / c))))


def proposal(c, r):
    a = max(log(2), 2 / c)
    b = a + 15
    for _ in range(105):
        u, v = (2 * a + b) / 3, (a + 2 * b) / 3
        if trial(c, r, u)[0] < trial(c, r, v)[0]:
            b = v
        else:
            a = u
    parts = trial(c, r, a)[1]
    return f"{exp(a):.7f} {parts:.7f}"


if __name__ == "__main__":
    values = {i / 10 for i in range(5, 121)} | {3.241, 7.2212, 7.86, 15, 20, 50, 100}
    for c in sorted(values):
        print(f"{c:g}", proposal(c, LO), proposal(c, HI))
