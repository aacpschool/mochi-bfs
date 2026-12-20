#include <algorithm>
#include <array>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <string>
#ifdef NDEBUG
#error Compile without NDEBUG to run all checks.
#endif
#include <cassert>
#include <cstdint>
using namespace std;
using I = int64_t;
using Big = __int128;
// Edge ratios, prices and function values have different denominators.
// The 17 rows and 15 columns are constants, independent of any board.
constexpr int R = 16, K = 2 * R, P = 16, Q = 30;
constexpr I D = K * (1 << 19), H = 100000000;
I t[R + 1][Q + 1];
I sq(I x) { return x * x; }
I up(I n, I d) {
  assert(n >= 0 && d > 0);
  return (n + d - 1) / d;
}
struct Pt {
  I x, y;
};
I distance2(Pt a, Pt b) { return sq(a.x - b.x) + sq(a.y - b.y); }
// Round the price down before calling this function. f is decreasing.
// In the second interval the numerator of the last term is nonpositive,
// so integer division towards zero is also rounding upwards.
I fv(int i, I q) {
  assert(q >= 0 && q <= Q * D);
  if (q < P * D)
    return t[i][P] + I(((Big(P * D - q) * 7 * (K * K - 2 * i * i) * H +
                         64 * D * K * K - 1) /
                        (64 * D * K * K)));
  int a = int(min(I(Q - 1), q / D));
  return t[i][a] + (t[i][a + 1] - t[i][a]) * (q - a * D) / D;
}
// A triangle is assigned one parent row v and two child rows i,j.
// M[0] and M[1] are the two area bounds, rounded upwards at the vertices.
struct Eval {
  int v, i, j;
  I M[2][3], w, zcap, lx, ux, ly, uy;
  array<Pt, 3> tr;
  void init(array<Pt, 3> points) {
    tr = points;
    lx = ly = D;
    ux = uy = 0;
    for (int k = 0; k < 3; k++) {
      auto [a, b] = tr[k];
      assert(0 <= b && b <= a && a <= D);
      lx = min(a, lx);
      ux = max(a, ux);
      ly = min(b, ly);
      uy = max(b, uy);
      I d = max<I>(0, a + b - D), m1 = i * a / K, m2 = j * b / K;
      I x = min(m1, a - d), y = min(m2, b - d), q = min(m1, a - b);
      M[0][k] = up(a * a + b * b - 2 * m1 * m1 - 2 * m2 * m2, D);
      M[1][k] =
          up(a * a + b * b -
                 min({d * d + x * x + y * y, b * d + x * q, b * b + q * q}),
             D);
    }
    w = sq(ux - lx) + sq(uy - ly);
    // If z>p, this z is sufficient for z<=16s throughout the triangle.
    // For z=p we rely on the complementary direct estimate for p>16s.
    zcap = min(Q * D * D / ux,
               P * K * D * D / max<I>(1, min((K - i) * ux, (K - j) * uy)));
    zcap = min(zcap, 2 * Q * D);
  }
  // Upper bound in units of 1/H. The two maxima are taken separately.
  I value(int p, I z) {
    assert(p * D <= z && (z == p * D || z <= zcap));
    I a0 = 0, b0 = 0;
    for (int k = 0; k < 3; k++) {
      auto [a, b] = tr[k];
      I base = a * fv(i, a * z / D) + b * fv(j, b * z / D);
      I t0 = up(base, D);
      auto total = [&](int u) {
        return t0 + I((Big(z - p * D) * 7 * M[u][k] * H + 64 * D * D - 1) /
                      (64 * D * D));
      };
      a0 = max(a0, total(0));
      b0 = max(b0, total(1));
    }
    // Use the two coefficients of the squared-norm correction,
    // times a variance at most w/(4 D^2).
    I err1 = (Big(7) * w * z * H + 256 * Big(D) * D * D - 1) /
             (256 * Big(D) * D * D);
    I err2 =
        (Big(7) * w * (z + 3 * (z - p * D)) * H + 256 * Big(D) * D * D - 1) /
        (256 * Big(D) * D * D);
    return min(a0 + err1, b0 + err2) - H - t[v][p];
  }
  bool pass(int p) {
    // Analytic corner near a=b=1. All other returns of true require
    // an explicit witness z, checked on the entire triangle.
    if (i == 0 && j == 0 && v == 0 && p == P && 8 * ly >= 7 * D)
      return true;
    I l = p * D, r = zcap;
    if (value(p, l) <= 0)
      return true;
    if (r <= l)
      return false;
    if (value(p, r) <= 0)
      return true;
    if (P * D * D / ux > l && P * D * D / ux < r &&
        value(p, P * D * D / ux) <= 0)
      return true;
    if (uy > 0 && P * D * D / uy > l && P * D * D / uy < r &&
        value(p, P * D * D / uy) <= 0)
      return true;
    if (min(ux - lx, uy - ly) > D / 8)
      return false;
    // The search for a witness need not find a minimum.
    for (int k = 0; k < 15; k++) {
      I m = (l * 2 + r) / 3, n = (l + r * 2) / 3;
      I a = value(p, m), b = value(p, n);
      if (a <= 0 || b <= 0)
        return true;
      if (a < b)
        r = n;
      else
        l = m;
    }
    return false;
  }
};
I visited = 0, queries = 0, leaves = 0;
int maxdepth = 0;
void verify(int v, int i, int j, Pt a, Pt b, Pt c,
            int mask = (1 << (Q + 1 - P)) - 1, int depth = 0) {
  Eval r;
  r.v = v;
  r.i = i;
  r.j = j;
  r.init({a, b, c});
  visited++;
  maxdepth = max(depth, maxdepth);
  int fail = 0;
  for (int k = mask; k; k &= k - 1) {
    int p = __builtin_ctz(k) + P;
    queries++;
    if (!r.pass(p))
      fail |= 1 << (p - P);
  }
  if (!fail) {
    leaves++;
    return;
  }
  // Bisect a longest edge, retaining all unproved prices in both halves.
  if (distance2(a, c) > distance2(a, b))
    swap(b, c);
  if (distance2(b, c) > distance2(a, b))
    swap(a, c);
  assert((a.x + b.x) % 2 == 0 && (a.y + b.y) % 2 == 0 && depth < 35);
  Pt m{(a.x + b.x) / 2, (a.y + b.y) / 2};
  verify(v, i, j, a, m, c, fail, depth + 1);
  verify(v, i, j, b, m, c, fail, depth + 1);
}
int main(int argc, char **argv) {
  assert(argc == 1 || argc == 2);
  ifstream f(argc == 1 ? "table.txt" : argv[1]);
  assert(f);
  // Monotonicity, convexity and the direct bound when p > 16s.
  for (int i = 0; i <= R; i++)
    for (int p = P; p <= Q; p++) {
      f >> t[i][p];
      assert(f);
      I a = t[i][p];
      assert(a >= 0 && a <= 2 * H);
      if (p > P)
        assert(a <= t[i][p - 1]);
      if (p == P + 1)
        assert((t[i][P] - a) * 64 * K * K <= 7 * H * (K * K - 2 * i * i));
      if (p >= P + 2)
        assert(a + t[i][p - 2] >= 2 * t[i][p - 1]);
      I n = K - i;
      if (15 * 8 * K >= 7 * p * n)
        assert((a + H) * 64 * K * K >= H * (15 * 16 * n * K - 7 * p * n * n));
      else
        assert((a + H) * 7 * p >= 225 * H);
    }
  string extra;
  assert(!(f >> extra) && f.eof());
  // Interpolate between 16 and 17 for the final bound at the root.
  assert(t[0][P] == H);
  for (int i = 0; i <= R; i++) {
    I x = max<I>(0, t[i][P] - H), y = t[i][P] - t[i][P + 1];
    assert(x <= y && y > 0);
    assert(Big(P * y + x) * (P * y + x) * (K * K - 2 * i * i) <=
           Big(P * y) * (P * y) * K * K);
  }
  for (int p = P; p <= P + 3; p++)
    assert(t[0][p] * 16 <= H * (2 * P - p));
  cout << "types " << R + 1 << " prices " << Q - P + 1 << " entries "
       << (R + 1) * (Q - P + 1) << endl;
  // Slice by a, then split at a+b=1 so that d is affine.
  for (int v = 0; v <= R; v++) {
    I A = D - v * (D / K), a = v == R ? 0 : A - D / K;
    for (int i = 0; i <= R; i++)
      for (int j = 0; j <= R; j++) {
        if (v == R)
          verify(v, i, j, {0, 0}, {A, 0}, {A, A});
        else {
          verify(v, i, j, {a, 0}, {A, 0}, {a, D - a});
          if (A < D)
            verify(v, i, j, {A, 0}, {a, D - a}, {A, D - A});
          verify(v, i, j, {a, D - a}, {A, D - A}, {A, A});
          if (a > D / 2)
            verify(v, i, j, {a, D - a}, {a, a}, {A, A});
        }
      }
  }
  cout << "triangles " << visited << " leaves " << leaves << " prices tested "
       << queries << " depth " << maxdepth << endl;
  cout << "length 7/4 coverage 8/7" << endl;
}
