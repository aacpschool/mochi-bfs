// Each box is a closed interval product for (u,v,t,e), in units of 1/D.
// All estimators round away from the conclusion. No floating point is used.
#ifdef NDEBUG
#error This proof requires assertions
#endif
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>

using namespace std;
using I = int64_t;
constexpr I D = 1 << 24, gap = D / 256;
using P = array<I, 4>;

I up(I x, I y = D) {
  assert(x >= 0 && y > 0);
  return (x + y - 1) / y;
}
I sq(I x) { return x * x; }
I pos(I x) { return max<I>(0, x); }
// Integer square root in the given direction.
I root(I x, bool higher = false) {
  assert(0 <= x && x <= D * D);
  I z = 0;
  for (I b = D; b; b >>= 1)
    if (sq(z + b) <= x)
      z += b;
  assert(sq(z) <= x && sq(z + 1) > x);
  return z + (higher && sq(z) < x);
}
// 100 D G_{t/D}((s/D)^2), rounded in the requested direction.
I G(I t, I s, bool higher) {
  if (s * 200 <= 258 * t)
    return 310 * s + 3 * t;
  if (s * 200 >= 305 * t)
    return 310 * s;
  I top = 3 * sq(305 * t - 200 * s), base = 47 * 47 * t;
  return 310 * s + (higher ? up(top, base) : top / base);
}
struct Node {
  P low, high;
  I splitE = 0;
  bool easy = true;
  // Upper bound on the sum of the two potentials minus their union and
  // the overlap cost. Test each case for the shorter side of B.
  bool bound(I Z, bool shortB) {
    I u = low[0], v = low[1], t = low[2], e = low[3];
    I U = high[0], H = high[2], E = high[3];
    if (Z < e || Z * D < sq(t))
      return true;
    // Two extreme leaves of B cover at least A*(w+w2-A) inside
    // the square of A. The second width uses the short side of B.
    I A = pos(U + t - D);
    I w = max(A, min(U + v - D, t - up(D - U, 2)));
    I w2 = shortB ? A : max(A, w - gap);
    I full = up(sq(U)), cap = up(sq(U) - A * (w + w2 - A));
    // Keep half units for the two areas whose sum is Z+f.
    auto twice = [&](I f) { return min({2 * full, 2 * (cap + f), Z + f}); };
    // If both areas stay above (31H/34)^2, moving f down to e
    // cannot decrease the expression, including the overlap penalty.
    I f = e;
    if (34 * 34 * twice(e) * D < 2 * 31 * 31 * sq(H)) {
      easy = false;
      f = min(E, Z);
    }
    I p = twice(f), q = 2 * (Z + f) - p;
    assert(2 * f <= p && p <= q && q <= 2 * Z);
    I gp = G(H, root(p * (D / 2), true), true);
    I gq = G(H, root(q * (D / 2), true), true);
    I gz = G(t, root(Z * D), false);
    return gp + gq - gz <= 100 * D + 43 * (u + v - D) + (170 * e * D) / H;
  }
  int check() {
    I &u = low[0], &v = low[1], &t = low[2], &e = low[3];
    I &U = high[0], &V = high[1], &H = high[2], &E = high[3];
    u = max(u, t);
    v = max(v, u);
    U = min(U, V);
    E = min(E, up(sq(U)));
    H = min({H, U, up(D + root(E * D, true), 2)});
    e = max(e, sq(pos(2 * t - D)) / D);
    if (t > H || !H || u > U || v > V || e > E)
      return 0;
    // Bound the union from the spans, using the overlap forced by
    // two suitably chosen leaves to account for any span deficit.
    I M = up(sq(U) + sq(V) - sq(pos(U + V - D)));
    I cross = 2 * t - up(U + V, 2);
    I i = pos(min(t + u - D, cross)), j = pos(min(t + v - D, cross));
    I Z = M;
    if (i * j > E * D) {
      Z = min(Z, M - (D - U) * (j - up(E * D, i)) / D);
      Z = min(Z, M - (D - V) * (i - up(E * D, j)) / D);
    }
    I small = M - min(v, D - U) * gap / D;
    bool a = bound(Z, false), b = bound(min(Z, small), true);
    if (a && b)
      return 1;
    // This is only a choice of where to split. Both children are
    // always checked, including the whole upper tail up to E.
    splitE = E;
    if (easy) {
      cross = 2 * H - (u + v) / 2;
      i = pos(min(H + U - D, cross));
      j = pos(min(H + V - D, cross));
      splitE = clamp(up(i * j), e, E);
    }
    return 2;
  }
};
I counts[3] = {}, depthmax = 0;
void prove(Node n, I depth) {
  assert(depth < 128);
  depthmax = max(depthmax, depth);
  int result = n.check();
  ++counts[result];
  if (result < 2)
    return;
  I upper = 0, len = -1;
  size_t dim = 4;
  for (size_t k = 0; k < 4; k++) {
    I end = k == 3 ? n.splitE : n.high[k];
    I diff = (end - n.low[k]) * (k == 3 && !n.easy ? 2 : 1);
    if (end > n.low[k] + 1 && diff > len) {
      len = diff;
      dim = k;
      upper = end;
    }
  }
  if (dim == 4) {
    for (auto x : n.low)
      cerr << x << " ";
    for (auto x : n.high)
      cerr << x << " ";
    cerr << endl;
    assert(false && "unresolved box");
  }
  I mid = (upper + n.low[dim]) / 2;
  Node x{n.low, n.high}, y = x;
  x.high[dim] = mid;
  y.low[dim] = mid;
  prove(x, depth + 1);
  prove(y, depth + 1);
}
int main() {
  // The range 7/8 <= t <= 1 is handled algebraically in the proof.
  prove({{0, 0, 0, 0}, {D, D, 7 * D / 8, D}}, 0);
  assert(counts[0] + counts[1] == counts[2] + 1);
  cout << "scale " << D << " empty " << counts[0] << " proved " << counts[1]
       << " split " << counts[2] << " depth " << depthmax << endl;
}
