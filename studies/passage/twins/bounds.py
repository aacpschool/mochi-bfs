"""Evaluate the hybrid lower bound with rational arithmetic and outward rounding."""

from fractions import Fraction as F
from math import factorial

UNIT = 10**24
SQUARE = F(18215557, 89409760)


def down(x):
    return F(x * UNIT // 1, UNIT)


def log_unit(x):
    assert 1 <= x <= 2
    z = (x - 1) / (x + 1)
    p = z * z
    total = F()
    for i in range(26, -1, -1):
        total = total * p + F(2, 2 * i + 1)
    lo = down(z * total)
    return lo, lo + F(2, UNIT)


LN2 = log_unit(F(2))


def log_low(x):
    assert x >= 1
    k = x.numerator.bit_length() - x.denominator.bit_length()
    if x < (1 << k):
        k -= 1
    return k * LN2[0] + log_unit(x / (1 << k))[0]


def exponential(x):
    """Return a lower bound on exp(-x), x>=0."""
    assert 0 <= x <= 32
    y = down(x / 64) + F(1, UNIT)
    total = F(1)
    for k in range(25, 0, -1):
        total = 1 - total * y / k
    assert total > 0
    for _ in range(6):
        total = down(total * total)
    return total


# Q(t) * (exp(t)-1) >= t.
Q = {
    0: F(1),
    1: F(-1, 2),
    2: F(1, 12),
    4: F(-1, 720),
    6: F(1, 30240),
    8: F(-1, 1209600),
    10: F(1, 47900160),
}


def check_polynomial():
    for n in range(1, 15):
        v = sum(c / factorial(n - k) for k, c in Q.items() if k < n)
        assert v >= int(n == 1)
    # At n>=15 each of the positive coefficients at 2,6,10 dominates the previous negative one.
    for k, j in ((2, 1), (6, 4), (10, 8)):
        assert Q[k] / factorial(15 - k) >= -Q[j] / factorial(15 - j)


def integral_upper(a, b):
    assert 0 < a < b
    value = 1 / a - 1 / b - log_low(b / a) / 2
    for k, c in Q.items():
        if k >= 2:
            value += c * (b ** (k - 1) - a ** (k - 1)) / (k - 1)
    return value


def bound(c):
    # t = exp(gamma/3), use a slightly smaller value to have extra entropy.
    lower, upper = 10**19, 126 * 10**17
    while lower + 1 < upper:
        mid = (lower + upper) // 2
        t = F(mid, 10**19)
        if log_low(2 / t / (t**3 - 1)) > 2 / c:
            lower = mid
        else:
            upper = mid
    t = F(lower, 10**19)
    assert 1 < t and t**3 < 2 and log_low(2 / t / (t**3 - 1)) > 2 / c
    a, b = 3 * log_low(t), LN2[1]
    value = integral_upper(a, b)
    retained = down(2 * a / (3 * b) * exponential(3 * value / 4))
    assert 0 < retained < 1
    return t, retained


def percent(x):
    v = x * 10**14 // 1
    return f"{v // 10**12}.{v % 10**12:012d}"


def main():
    if not __debug__:
        raise SystemExit("Enable assertions.")
    check_polynomial()
    print("c t retention% density%")
    for i in list(range(5, 31)) + [32, 35, 38, 40, 42, 43]:
        c = F(i, 10)
        t, v = bound(c)
        print(
            f"{i // 10}.{i % 10}",
            f"1.{(t - 1) * 10**19 // 1:019d}",
            percent(v),
            percent(v * SQUARE),
        )
        if i == 30:
            assert v > F("0.52640474")


if __name__ == "__main__":
    main()
