#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <utility>
#include <vector>
using namespace std;
using U = uint64_t;
// A center is incident to four corners. A label k can use the center
// to reach k+1 if up==k. A unique k has its private successor if down==k.
struct Face {
  int up = 0, down = 0, score = 0;
  int flags(int x) const {
    if (!x)
      return 3;
    return (x == up) + 2 * (x == down);
  }
};
inline Face match(int a, int b, int c, int d) {
  int h = max(max(a, b), max(c, d));
  if (!h)
    return {};
  int count = (a == h) + (b == h) + (c == h) + (d == h);
  if (h == 1)
    return {0, count == 1, 1};
  int lo = min(min(a ? a : 100000, b ? b : 100000),
               min(c ? c : 100000, d ? d : 100000));
  if (lo + 1 != h)
    return {};
  return {lo, count == 1 ? h : 0, 0};
}
#ifdef NDEBUG
#error use asserts
#endif

#ifdef __BMI2__
U packbits(U x, U bits) { return __builtin_ia32_pext_di(x, bits); }
#else
U packbits(U x, U bits) {
  U y = 0;
  int w = 0;
  while (bits) {
    int b = __builtin_ctzll(bits);
    U a = bits >> b;
    int n = (~a) ? __builtin_ctzll(~a) : 64;
    U mask = n == 64 ? ~0ULL : (1ULL << n) - 1;
    y |= ((x >> b) & mask) << w;
    bits &= ~(mask << b);
    w += n;
  }
  return y;
}
#endif

#include <fstream>
#include <string>

// Four separate scores in low-to-high bytes. See scan.cpp for the classes.
// Zero means impossible. Otherwise store score+1. All scores fit in 7 bits.
using Pack = uint32_t;
constexpr Pack hi = 0x80808080u;
Pack maximum(Pack a, Pack b) {
  Pack v = ((a | hi) - b) & hi, mask = v - (v >> 7);
  return (a & mask) | (b & ~mask);
}
Pack increment(Pack a) {
  Pack v = ((a | hi) - 0x01010101u) & hi;
  return a + (v >> 7);
}
int lane(Pack a, int i) { return (a >> (8 * i)) & 255; }
int best(Pack a) {
  return max({lane(a, 0), lane(a, 1), lane(a, 2), lane(a, 3)});
}

void dump(ofstream &f, U k, Pack v) {
  f.write((char *)&k, 8);
  f.write((char *)&v, 4);
}
bool readRow(ifstream &f, U &k, Pack &v) {
  if (!f.read((char *)&k, 8)) {
    assert(f.eof() && !f.gcount());
    return false;
  }
  f.read((char *)&v, 4);
  assert(f && v && !(v & hi));
  return true;
}
#include "profiles.h"
// Only identical keys are combined. Return status 2 requests a finer
// partition and never produces an accepted partial result.
struct Table {
  int n;
  vector<U> keys, bits;
  vector<Pack> values;
  int count = 0;
  explicit Table(int n) : n(n), keys(n), bits(n / 64), values(n) {}
  void add(U k, Pack value, bool profile = false) {
    assert(k != ~U(0) && value && (profile || !(value & hi)));
    U v = (k ^ (k >> 30)) * 0xbf58476d1ce4e5b9ULL;
    v = (v ^ (v >> 27)) * 0x94d049bb133111ebULL;
    v ^= v >> 31;
    int h = ((v >> 32) * n) >> 32;
    int first = h;
    while (keys[h] && keys[h] != k + 1) {
      if (++h == n)
        h = 0;
      assert(h != first);
    }
    if (!keys[h]) {
      if (++count > n * 3 / 4) {
        cerr << "overflow\n";
        exit(2);
      }
      bits[h / 64] |= U(1) << (h % 64);
      keys[h] = k + 1;
      values[h] = value;
    } else
      values[h] = profile ? unite(values[h], value) : maximum(values[h], value);
  }
  template <class F> void each(F fun) {
    for (int i = 0; i < n / 64; i++)
      if (bits[i]) {
        for (U u = bits[i]; u; u &= u - 1) {
          int h = 64 * i + __builtin_ctzll(u);
          fun(keys[h] - 1, values[h]);
          keys[h] = 0;
        }
        bits[i] = 0;
      }
    count = 0;
  }
};
struct Corner {
  int mask = 1, shift = -1, bits = 0, lim = 0;
  int fixed = 0;
  bool seen = false, keep = false;
  vector<int> todo;
};
using Corners = array<Corner *, 4>;
struct Board {
  Corner site[16][11];
  vector<Corner *> start, finish;
  vector<Corners> centers;
  vector<pair<int, int>> coord;
  int r, part;
  Corners face(int x, int y) {
    return {&site[x - 1][y - 1], &site[x - 1][y], &site[x][y - 1], &site[x][y]};
  }
  void read() {
    int n;
    cin >> r >> part >> n;
    assert(cin && (r == 7 || r == 8) && (part == 0 || part == 1) && n > 0);
    for (int i = 1; i <= 14; i++)
      for (int j = 1; j <= 9; j++) {
        auto &t = site[i][j];
        cin >> t.mask;
        assert(t.mask > 0 && t.mask < 1024);
        if (!(t.mask & (t.mask - 1)))
          t.fixed = __builtin_ctz(t.mask);
        else {
          // Two low bits hold the roles already witnessed.
          int highest = 31 - __builtin_clz(t.mask);
          t.bits = 2 + 32 - __builtin_clz(highest);
          t.lim = (1 << t.bits) - 1;
        }
      }
    for (int k = 4; k <= 9; k++)
      if (site[r][k].bits)
        (part ? start : finish).push_back(&site[r][k]);
    if (part)
      for (int x = r + 1; x <= 14; x++)
        finish.push_back(&site[x][1]);
    for (auto t : finish) {
      assert(t->bits);
      t->keep = true;
    }
    for (int j = 0; j < n; j++) {
      int x, y;
      cin >> x >> y;
      assert(cin && 1 <= x && x <= 15 && 2 <= y && y <= 10);
      coord.emplace_back(x, y);
      auto f = face(x, y);
      centers.push_back(f);
      for (auto t : f)
        if (t->bits)
          t->todo.push_back(j);
    }
  }
};
// A necessary test for a single future face to supply a missing role.
struct Promise {
  int known = 0, any = 0, n = 0, s[3], m[3];
  void insert(Corner *t) {
    // Deferred R or C. Its value is stored outside the ordinary frontier.
    if (!t->mask)
      any |= 1023;
    else if (!t->bits)
      known |= 1 << t->fixed;
    else if (!t->seen)
      any |= t->mask;
    else {
      s[n] = t->shift;
      m[n++] = t->lim;
    }
  }
  inline int possible(int k, U key) const {
    int used = known;
    for (int a = 0; a < n; a++)
      used |= 1 << ((key >> s[a] & m[a]) >> 2);
    int p = 1 << k;
    bool above = !(used & ~(1 | p | (p << 1))) && ((used | any) & (p << 1));
    bool below =
        !(used & ~(1 | (p >> 1))) && (k == 1 || ((used | any) & (p >> 1)));
    return above + 2 * below;
  }
};
struct Check {
  int n = 0;
  Promise options[4];
  int s, m;
  void add(Corners g, Corner *v) {
    assert(n < 4);
    for (auto t : g)
      if (t != v)
        options[n].insert(t);
    n++;
  }
  bool ok(int k, int done, U key) const {
    if (!n || (!done && n == 1))
      return false;
    int opt = done, cnt = 0;
    for (int j = 0; j < n; j++) {
      int f = options[j].possible(k, key);
      opt |= f;
      cnt += f != 0;
    }
    return opt == 3 && (done || cnt > 1);
  }
};
