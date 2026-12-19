"""Rational certificate for the two-square entropy inequality. Python 3.9+."""
from math import comb
from collections import Counter

# Integer coefficient arrays for bivariate polynomials. Keys are (x power, y power).
def plus(*polys):
    out = Counter()
    for p in polys:
        out.update(p)
    return {k: v for k,v in out.items() if v}

def prod(p,q):
    out = Counter()
    for (i,j),a in p.items():
        for (k,l),b in q.items():
            out[i+k,j+l] += a*b
    return dict(out)

def times(k,p):
    return {ij:k*v for ij,v in p.items()}

def sq(p):
    return prod(p,p)

one = {(0,0):1}
u = {(1,0):1}
v = {(0,1):1}
M = plus(times(-1,one),times(2,u),times(2,v),times(-2,prod(u,v)))
Z = plus(M,times(-2,sq(u)))
# L = 60 (M + 9/20 (1-u^2-v^2) - 5/6).
L = plus(times(60,M),times(-23,one),times(-27,sq(u)),times(-27,sq(v)))
# R = 300 [18/25 * Z^2 - M * L / 60].
R = plus(times(216,sq(Z)),times(-5,prod(M,L)))

def nonnegative(p,a,b,n):
    """Bernstein certificate on [(a,b),(a+1,b+1)] / n.
    Return True only if all coefficients in the nonnegative basis are >=0.
    """
    # Substitute u=(a+(a+1)X)/(n(1+X)), v=(b+(b+1)Y)/(n(1+Y)).
    # Clear denominators n^(r+s) (1+X)^r (1+Y)^s.
    r = max(i for i,j in p)
    s = max(j for i,j in p)
    def basis(d,c):
        return [[n**(d-i)*sum(comb(i,l)*c**(i-l)*(c+1)**l*comb(d-i,z-l)
                               for l in range(max(0,z-(d-i)),min(z,i)+1))
                 for z in range(d+1)] for i in range(d+1)]
    X,Y = basis(r,a),basis(s,b)
    return all(sum(t*X[i][z]*Y[j][w] for (i,j),t in p.items()) >= 0
               for z in range(r+1) for w in range(s+1))

def proof(a,b,n,stats):
    if a > b+1 or a+b+2 < n:
        tag = 'outside'
    elif nonnegative(times(-1,L),a,b,n):
        tag = 'plain'
    elif nonnegative(Z,a,b,n) and nonnegative(R,a,b,n):
        tag = 'entropy'
    else:
        if n >= 2**15:
            raise ArithmeticError((a,b,n))
        for i in range(2):
            for j in range(2):
                proof(2*a+i,2*b+j,2*n,stats)
        return
    stats[tag,n] += 1

if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    from fractions import Fraction
    # ln 2 = 2 sum_{j>=0} 3^(-2j-1)/(2j+1) < 25/36.
    log_bound = 2*(Fraction(1,3)+Fraction(1,81)+Fraction(1,5*3**5)*Fraction(9,8))
    assert log_bound < Fraction(25,36)
    stats = Counter()
    proof(0,0,1,stats)
    assert sum(Fraction(count,n*n) for (_,n),count in stats.items()) == 1
    for tag in ('plain','entropy','outside'):
        print(tag,sum(t for (k,n),t in stats.items() if k==tag))
    print('cells',sum(stats.values()), 'max denominator',max(n for k,n in stats))
    print('Two-square lemma verified with integer arithmetic.')
