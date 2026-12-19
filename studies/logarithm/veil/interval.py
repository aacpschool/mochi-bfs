"""Closed intervals with integer endpoints in units of 10^-26. No binary floats."""

from math import isqrt

U = 10**26


def ceil(a, b):
    return -((-a) // b)


class Box:
    def __init__(self, lo, hi=None):
        self.lo = lo
        self.hi = lo if hi is None else hi
        assert type(self.lo) is int and type(self.hi) is int and self.lo <= self.hi

    def __add__(self, other):
        b = number(other)
        return Box(self.lo + b.lo, self.hi + b.hi)

    __radd__ = __add__

    def __neg__(self):
        return Box(-self.hi, -self.lo)

    def __sub__(self, other):
        return self + -number(other)

    def __rsub__(self, other):
        return number(other) + -self

    def __mul__(self, other):
        b = number(other)
        products = (self.lo * b.lo, self.lo * b.hi, self.hi * b.lo, self.hi * b.hi)
        return Box(min(products) // U, ceil(max(products), U))

    __rmul__ = __mul__

    def __truediv__(self, other):
        b = number(other)
        assert b.lo > 0
        return Box(
            self.lo * U // (b.hi if self.lo >= 0 else b.lo),
            ceil(self.hi * U, b.lo if self.hi >= 0 else b.hi),
        )

    def __rtruediv__(self, other):
        return number(other) / self

    def __pow__(self, k):
        assert type(k) is int and k >= 0
        z = number(1)
        for _ in range(k):
            z = z * self
        return z

    def widen(self, radius):
        d = number(radius).hi
        assert d >= 0
        return Box(self.lo - d, self.hi + d)


def number(v):
    if isinstance(v, Box):
        return v
    if isinstance(v, int):
        return Box(U * v)
    assert isinstance(v, str)
    n, _, tail = v.partition(".")
    assert len(tail) <= 26 and not n.startswith("-")
    return Box(int(n) * U + int(tail.ljust(26, "0")))


def hull(a, b):
    return Box(number(a).lo, number(b).hi)


def root(x):
    b = number(x)
    return Box(isqrt(b.lo * U), isqrt(b.hi * U) + 1)


def exp_point(a):
    # 0 <= a/2^k <= 1. Taylor through degree 31, tail <= 2/32!.
    if a < 0:
        return 1 / exp_point(-a)
    assert a <= 64 * U
    k = max(0, (a // U).bit_length())
    x = Box(a) / (1 << k)
    v = number(1)
    for j in range(31, 0, -1):
        v = 1 + v * x / j
    v = Box(v.lo, v.hi + 1)
    for _ in range(k):
        v = v * v
    return v


def exp(x):
    a = number(x)
    if a.lo == a.hi:
        return exp_point(a.lo)
    return hull(exp_point(a.lo), exp_point(a.hi))


def small_log(a):
    assert U <= a <= 2 * U
    z = (Box(a) - 1) / (Box(a) + 1)
    w = z * z
    v = number(0)
    # 2 atanh z through z^59, remaining terms <= 3*(1/3)^61.
    for j in range(59, 0, -2):
        v = number(2) / j + w * v
    v = z * v
    return Box(v.lo, v.hi + 1)


L = small_log(2 * U)


def log_point(a):
    assert a > 0
    k = a.bit_length() - U.bit_length()
    if k >= 0 and a < (U << k) or k < 0 and (a << -k) < U:
        k -= 1
    if k <= 0:
        return k * L + small_log(a << -k)
    return k * L + hull(small_log(a >> k), small_log(ceil(a, 1 << k)))


def log(x):
    a = number(x)
    if a.lo == a.hi:
        return log_point(a.lo)
    return hull(log_point(a.lo), log_point(a.hi))


def show(x, places=12, *, lower=False):
    b = number(x)
    digits = 10**places
    value = b.lo * digits // U if lower else ceil(b.hi * digits, U)
    assert value >= 0
    return f"{value // digits}.{value % digits:0{places}d}"
