"""Independent interval certificate. All bounds are integers scaled by n^2."""
from collections import Counter


def cover(a, b, n, leaves):
    if a > b + 1 or a + b + 2 < n:
        kind = "outside"
    else:
        # M is nondecreasing in each coordinate. Bound L from above, Z from below.
        hi = n*n - 2*(n-a-1)*(n-b-1)
        lo = n*n - 2*(n-a)*(n-b)
        lin = 60*hi - 23*n*n - 27*(a*a + b*b)
        gap = lo - 2*(a+1)**2
        if lin <= 0:
            kind = "linear"
        elif gap >= 0 and 216*gap*gap >= 5*hi*lin:
            kind = "curvature"
        else:
            if n >= 2**20:
                raise ArithmeticError((a, b, n))
            for i in (0, 1):
                for j in (0, 1):
                    cover(2*a+i, 2*b+j, 2*n, leaves)
            return
    leaves[kind, n] += 1


if __name__ == "__main__":
    leaves = Counter()
    cover(0, 0, 1, leaves)
    m = max(n for k, n in leaves)
    if sum((m//n)**2 * count for (k, n), count in leaves.items()) != m*m:
        raise ArithmeticError("incomplete cover")
    print("interval proof: cells", sum(leaves.values()), "finest denominator", m)
