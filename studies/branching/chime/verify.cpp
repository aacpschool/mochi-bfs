// Integer proof. Requires C++17 with assertions, no optimization libraries.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
#ifdef NDEBUG
#error Build with assertions enabled.
#endif
using namespace std;
using I = int64_t;
using Mask = uint32_t;
constexpr I D = 100000000, gain = 97002000;
I pop(Mask x) { return __builtin_popcount(x); }

// Dilation by a 2 by 2 square in a grid of positions, i -> i+1.
Mask grow(Mask a, int i) {
  Mask out = 0;
  for (int y = 0; y < i; y++) {
    out |= (a & ((1u << i) - 1)) << (y * (i + 1));
    a >>= i;
  }
  out |= out << 1;
  return out | out << (i + 1);
}

// Extra vertices needed below a fixed root, including all prescribed sites
// on the last level. The cost of an empty mask is zero.
using Costs = vector<uint8_t>;
Costs nextLevel(const Costs &old, int i) {
  assert(1 <= i && i <= 4 && old.size() == (1u << (i * i)));
  Costs c(1u << ((i + 1) * (i + 1)), 99);
  for (Mask t = 0; t < old.size(); t++) {
    Mask a = grow(t, i);
    c[a] = min(c[a], old[t]);
  }
  for (Mask h = 1; h < c.size(); h *= 2)
    for (Mask j = 0; j < c.size(); j += 2 * h)
      for (Mask k = j; k < j + h; k++)
        c[k] = min(c[k], c[k + h]);
  for (Mask t = 0; t < c.size(); t++) {
    assert(c[t] < 99);
    c[t] += pop(t);
  }
  return c;
}

struct Sheet {
  int n;
  I b;
  vector<I> w;
  I at(int x, int y) const { return w.at(n * y + x); }
};

I read(ifstream &f, I lo, I hi) {
  I v;
  f >> v;
  assert(f && lo <= v && v <= hi);
  return v;
}
void finish(ifstream &f) {
  string t;
  assert(!(f >> t) && f.eof());
}
Sheet table(ifstream &f, int k, I factor) {
  int m = (k + 1) / 2;
  Sheet s{k, 0, {}};
  vector<I> z;
  for (int i = 0; i < m * (m + 1) / 2; i++)
    z.push_back(read(f, 0, factor));
  for (int y = 0; y < k; y++)
    for (int x = 0; x < k; x++) {
      int a = min(x, k - 1 - x), b = min(y, k - 1 - y);
      if (a > b)
        swap(a, b);
      s.w.push_back(z.at(b * (b + 1) / 2 + a));
    }
  return s;
}
Sheet prefix(ifstream &f, int n) {
  read(f, n, n);
  I b = read(f, 0, D);
  Sheet t = table(f, n, D);
  t.b = b;
  return t;
}

// For the rest of the proof retain the data in article 028, starting at
// side 15. Verify every later shift from scratch and round DOWN at 15.
Sheet tail(ifstream &f) {
  constexpr I W = 100000000019;
  read(f, 256, 256);
  Sheet prev{}, base{};
  int shifts = 0, prior = 0;
  for (int stage = 0; stage < 15; stage++)
    for (int k = stage ? 17 : 1; k <= 32; k++) {
      int scale = 1 << stage;
      read(f, scale, scale);
      read(f, k, k);
      Sheet z = table(f, k, W * 100);
      if (k * scale < 15)
        continue;
      if (k * scale == 15) {
        base = z;
        for (I &x : base.w) {
          assert(x <= W / 2);
          x = x * D / W;
        }
      } else {
        int h = scale / prior;
        assert(k * h == prev.n + h);
        for (int a = 0; a <= h; a++)
          for (int b = 0; b <= h; b++) {
            I e = 0;
            for (int y = 0; y < prev.n; y++)
              for (int x = 0; x < prev.n; x++)
                e += max<I>(0,
                            h * prev.at(x, y) - z.at((x + a) / h, (y + b) / h));
            assert(e <= h * W);
            shifts++;
          }
      }
      prev = z;
      prior = scale;
    }
  finish(f);
  I last = 0;
  for (I v : prev.w)
    last += v;
  assert(last <= W);
  cout << "tail shifts " << shifts << " last " << last << "/" << W << "\n";
  return base;
}

// All three-level jumps: use the maximum over the selected positions
// separately for each cell before summing over cells.
void jump(const Sheet &a, const Sheet &b, const Costs &c) {
  assert(a.n + 3 == b.n && c.size() == 65536);
  vector<I> total(c.size());
  array<I, 16> dif{};
  vector<I> best(c.size());
  for (int y = 0; y < b.n; y++)
    for (int x = 0; x < b.n; x++) {
      for (int j = 0; j < 16; j++) {
        int u = x - j % 4, v = y - j / 4;
        dif[j] = (0 <= u && u < a.n && 0 <= v && v < a.n)
                     ? max<I>(0, a.at(u, v) - b.at(x, y))
                     : 0;
      }
      for (Mask i = 1; i < c.size(); i++) {
        best[i] = max(best[i & (i - 1)], dif[__builtin_ctz(i)]);
        total[i] += best[i];
      }
    }
  I margin = INT64_MAX;
  for (Mask i = 1; i < c.size(); i++) {
    I e = D * c[i] + b.b - a.b * pop(i) - total[i];
    if (e < 0)
      cerr << "jump " << a.n << " mask " << i << " error " << e << "\n";
    assert(e >= 0);
    margin = min(margin, e);
  }
  cout << "jump " << a.n << " to " << b.n << " masks " << c.size() - 1
       << " margin " << margin << "\n";
}

// Price charged once per cell across all overlapping side-5 subtrees.
struct Price {
  array<I, 81> pay;
  array<I, 25> profit;
  // Precompute the best local profit for each origin of a 5-square.
  void prepare(const Sheet &a, const Costs &c) {
    static vector<Mask> unionMask;
    if (unionMask.empty())
      for (Mask i = 0; i < 65536; i++)
        unionMask.push_back(grow(i, 4));
    for (int j = 0; j < 25; j++) {
      I weight[25];
      for (int v = 0; v < 25; v++) {
        int x = j % 5 + v % 5, y = j / 5 + v / 5;
        weight[v] = gain - a.at(x, y) - pay[9 * y + x];
        assert(weight[v] >= 0);
      }
      I lo[4096] = {}, hi[8192] = {};
      for (int i = 1; i < 4096; i++)
        lo[i] = lo[i & (i - 1)] + weight[__builtin_ctz(i)];
      for (int i = 1; i < 8192; i++)
        hi[i] = hi[i & (i - 1)] + weight[12 + __builtin_ctz(i)];
      I best = -D;
      for (Mask i = 0; i < c.size(); i++) {
        Mask z = unionMask[i];
        best = max(best, lo[z & 4095] + hi[z >> 12] - D * (1 + c[i]));
      }
      profit[j] = best;
    }
  }
};
struct Lookup {
  // Two table lookups suffice to reflect or rotate a mask of 25 positions.
  Mask sym[8][2][8192] = {};
  array<unsigned, 9> row[2][8192] = {};
  Lookup() {
    for (int half = 0; half < 2; half++)
      for (int i = 1; i < (half ? 8192 : 4096); i++) {
        int j = 12 * half + __builtin_ctz(i), low = i & (i - 1);
        int x = j % 5, y = j / 5;
        row[half][i] = row[half][low];
        for (int v = y; v < y + 5; v++)
          row[half][i][v] |= 31u << x;
        for (int t = 0; t < 8; t++) {
          int u = t & 1 ? 4 - x : x, v = t & 2 ? 4 - y : y;
          if (t & 4)
            swap(u, v);
          sym[t][half][i] = sym[t][half][low] | 1u << (u + 5 * v);
        }
      }
  }
  bool first(Mask i) const {
    for (int t = 1; t < 8; t++)
      if ((sym[t][0][i & 4095] | sym[t][1][i >> 12]) < i)
        return false;
    return true;
  }
};
void check(ifstream &f, const Sheet &a, const Costs &c, const Costs &C) {
  static Lookup lut;
  int n = read(f, 1, 256);
  vector<Price> prices(n);
  for (auto &p : prices) {
    for (I &v : p.pay)
      v = read(f, 0, gain);
    p.prepare(a, c);
  }
  finish(f);
  vector<int> used(n);
  I count = 0, tests = 0, margin = INT64_MAX;
  int cells[81];
  for (Mask i = 1; i < C.size(); i++) {
    if (!lut.first(i))
      continue;
    count++;
    int nc = 0;
    for (int y = 0; y < 9; y++) {
      Mask r = lut.row[0][i & 4095][y] | lut.row[1][i >> 12][y];
      for (; r; r &= r - 1)
        cells[nc++] = 9 * y + __builtin_ctz(r);
    }
    I rhs = a.b + D * (C[i] - pop(i));
    bool ok = false;
    for (int j = 0; j < n; j++) {
      const Price &p = prices[j];
      I lhs = 0;
      for (Mask r = i; r; r &= r - 1)
        lhs += p.profit[__builtin_ctz(r)];
      for (int t = 0; t < nc; t++)
        lhs += p.pay[cells[t]];
      tests++;
      if (lhs <= rhs) {
        used[j]++;
        margin = min(margin, rhs - lhs);
        ok = true;
        break;
      }
    }
    if (!ok)
      cerr << "unproved mask " << i << "\n";
    assert(ok);
  }
  cout << "side 5 local masks " << c.size() << " origins 25 prices " << n
       << "\n";
  cout << "side 9 masks " << C.size() - 1 << " orbits " << count << " tests "
       << tests << " margin " << margin << "\n";
  cout << "first price " << used[0] << " other prices " << count - used[0]
       << "\n";
}

int main(int argc, char **argv) {
  assert(argc == 1 || argc == 3);
  ifstream f(argc == 1 ? "prefix.txt" : argv[1]),
      g(argc == 1 ? "../../nested/scores.txt" : argv[2]);
  assert(f && g);
  auto a = prefix(f, 9), b = prefix(f, 12), t = tail(g);
  Costs c(2, 0);
  for (int k = 1; k <= 3; k++)
    c = nextLevel(c, k);
  jump(a, b, c);
  jump(b, t, c);
  check(f, a, c, nextLevel(c, 4));
  cout << "gamma1 >= " << D + gain << "/" << D << " clock >= " << (D + gain) / 2
       << "/" << D << "\n";
}
