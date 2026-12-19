"""Certified large-height constants. All bounds computed with integers."""

from fractions import Fraction as F

SCALE = 10**40
TABLE = [None] * 3 + [
    (1, 1),
    (3, 2),
    (4, 3),
    (25, 14),
    (5, 2),
    (37, 12),
    (69, 19),
    (21, 5),
    (321, 67),
    (313, 58),
]


def interval(num, den):
    """Enclose SCALE * log(1+den/num) using twice the atanh series."""
    a = den
    b = 2 * num + den
    assert 0 < 3 * a <= b
    low = 0
    j = 1
    u, v = 2 * SCALE * a, b
    while term := u // (v * j):
        low += term
        j += 2
        u *= a * a
        v *= b * b
    # Less than one per included term and <9/8 for the entire tail.
    return low, low + j // 2 + 2


def normalized(n, i):
    # Return SCALE * (3/8)^n C_(2n+i), rounded both ways.
    low = high = i * SCALE
    for k in range(1, n + 1):
        h = 2 * k + i
        p, q = TABLE[h] if h < len(TABLE) else (2 * (h - 4), 3)
        u, v = interval(p, q)
        top = (3 if k == 1 else 6) * SCALE
        low = low * top // (8 * k * v)
        high = -((-high * top) // (8 * k * u))
    return low, high


def exp_bound(t, side):
    assert abs(t) < F(1, 10)
    return 1 + t + t * t / 2 + t**3 / 6 + side * t**4


def integer_root(x):
    n = x.numerator // x.denominator
    a, b = 0, n + 1
    while b - a > 1:
        c = (a + b) // 2
        if c**8 <= n:
            a = c
        else:
            b = c
    return a


def constant(i, n=65536, digits=12):
    assert i in [1, 2] and n >= 7
    a = F(9 if i == 1 else 5, 8)
    q = (a - a * a) / 2 - F(3, 64)
    t = (a - a**3) / 3 - 3 * a / 32
    r = (t - q) / 2
    assert abs(q) < F(1, 8) and abs(r) < F(1, 8)
    tail = q / n + r / n**2
    err = F(10, 3 * n**3)
    low, high = normalized(n, i)
    bounds = []
    for side, b in [(-1, low), (1, high)]:
        x = (
            F(b * 10**digits, SCALE) ** 8
            * n ** int(8 * a)
            * exp_bound(8 * (tail + side * err), side)
        )
        bounds.append(integer_root(x))
    u, v = bounds

    def show(j):
        return f"{j // 10**digits}.{j % 10**digits:0{digits}d}"

    print(f"H=2k+{i}   a={a}   q={q}   r={r}   {show(u)} <= A <= {show(v + 1)}")


if __name__ == "__main__":
    for i in [1, 2]:
        constant(i)
