#pragma once

#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>

#ifdef NDEBUG
#error The exhaustive check needs assertions enabled.
#endif

namespace shade {
using namespace std;
using Word = uint64_t;
using Int = int64_t;
constexpr int cap = 5;

struct Grid {
  int v[4][4]{};

  int at(int y, int x, int n) const {
    return (y < 0 || x < 0 || y >= n || x >= n) ? -1 : v[y][x];
  }

  // From a 3x3 square test each visible corner. Missing cells are
  // unconstrained.
  bool incident(int y, int x) const {
    int u = v[y][x];
    if (!u)
      return true;
    unsigned up = 0, down = 0;
    for (int d = 0; d < 4; ++d) {
      int lo = cap + 1, hi = 0;
      bool missing = false;
      for (int j = 0; j < 4; ++j) {
        if (j == d)
          continue;
        int a = at(y - d / 2 + j / 2, x - d % 2 + j % 2, 3);
        if (a < 0)
          missing = true;
        if (a > 0) {
          lo = min(lo, a);
          hi = max(hi, a);
        }
      }
      int h = min(u + 1, cap);
      if (lo >= u && hi <= h && (missing || hi == h))
        up |= 1u << d;
      if (hi == 0 ? (missing || u == 1)
                  : (lo == hi && (hi == u - 1 || (u == cap && hi == cap))))
        down |= 1u << d;
    }
    for (int a = 0; a < 4; ++a)
      if (up >> a & 1)
        for (int b = 0; b < 4; ++b)
          if (down >> b & 1) {
            if (a == b)
              continue;
            if (a / 2 == b / 2 && at(y + 1 - 2 * (a / 2), x, 3) > 0)
              continue;
            if (a % 2 == b % 2 && at(y, x + 1 - 2 * (a % 2), 3) > 0)
              continue;
            return true;
          }
    return false;
  }

  bool small() const {
    if (!incident(1, 1))
      return false;
    for (int i = 0; i < 3; ++i)
      for (int j = 0; j < 3; ++j)
        if ((i != 1 || j != 1) && !incident(i, j))
          return false;
    return true;
  }

  // Can this lower corner use another parent on a fully visible face?
  bool other(int i, int j, int y, int x, int u) const {
    for (int a = max(0, i - 1); a <= min(2, i); ++a)
      for (int b = max(0, j - 1); b <= min(2, j); ++b) {
        bool yes = false, legal = true;
        for (int t = 0; t < 4; ++t) {
          int p = a + t / 2, q = b + t % 2, k = v[p][q];
          if (k && k != u - 1 && k != u)
            legal = false;
          if (k == u && (p != y || q != x))
            yes = true;
        }
        if (legal && yes)
          return true;
      }
    return false;
  }

  bool private_child(int y, int x, int u) const {
    for (int a = y - 1; a <= y; ++a)
      for (int b = x - 1; b <= x; ++b) {
        bool possible = false, legal = true;
        for (int t = 0; t < 4; ++t) {
          int i = a + t / 2, j = b + t % 2;
          if (i == y && j == x)
            continue;
          int k = at(i, j, 4);
          if (k > 0 && k != u - 1)
            legal = false;
          if (k < 0 || (k == u - 1 && !other(i, j, y, x, u)))
            possible = true;
        }
        if (legal && possible)
          return true;
      }
    return false;
  }

  bool valid() const {
    int high = 0, low = 0;
    for (int i = 0; i < 4; ++i)
      for (int j = 0; j < 4; ++j) {
        int k = v[i][j];
        if (!k)
          continue;
        if (k == cap)
          high |= 1 << (4 * i + j);
        else {
          low |= 1 << (4 * i + j);
          if (k >= 2 && !private_child(i, j, k))
            return false;
        }
      }
    int seen = high & 0xf99f;
    while (seen != high) {
      int prev = seen;
      for (int i = 0; i < 3; ++i)
        for (int j = 0; j < 3; ++j) {
          int f = 0x33 << (4 * i + j);
          if ((seen & f) && !(low & f))
            seen |= high & f;
        }
      if (seen == prev)
        return false;
    }
    return true;
  }

  Word pack() const {
    Word w = 0;
    for (auto &row : v)
      for (int x : row)
        w = w * 8 + x;
    return w;
  }
  void unpack(Word w) {
    for (int i = 15; i >= 0; --i) {
      v[i / 4][i % 4] = w % 8;
      w /= 8;
    }
  }
  int peak(int y, int x) const {
    return max({v[y][x], v[y + 1][x], v[y][x + 1], v[y + 1][x + 1]});
  }

  // Local values multiplied by 16. Summed over all translations, each
  // corner appears in the central 2x2 square four times.
  array<int, 2> counts() const {
    int h = peak(1, 1), discount = 0, eligible = 0, clear = 0;
    for (int i = 0; i < 2; ++i)
      for (int j = 0; j < 2; ++j) {
        if (v[i + 1][j + 1])
          continue;
        int count = 0;
        bool touches = false;
        for (int a = i; a <= i + 1; ++a)
          for (int b = j; b <= j + 1; ++b) {
            int t = peak(a, b);
            count += t != 0;
            touches |= t == 1;
          }
        if (count <= 2) {
          ++eligible;
          if (!touches) {
            ++clear;
            discount += count;
          }
        }
      }
    int cost = h ? 16 : (eligible < 2 ? 12 : clear < 2 ? 4 : 0);
    return {16 * (h == 1), cost - discount};
  }
};

constexpr Int unit = 1000000;
constexpr Int gap = 22000;
constexpr Int weights[4][6] = {{105101, 1021141, 169368, 0, 499998, 500002},
                               {0, 295538, 783782, 0, 126074, 0},
                               {139883, 64020, 28840, 0, 0, 0},
                               {254499, 5867, 255885, 0, 0, 250002}};
inline Int euler[4][65536]{};

inline int rect(int mask, int a, int b) {
  // Eight times the average over both orientations and central placements.
  int hits = 0, ways = 0;
  for (int d = 0; d < 2; ++d) {
    for (int y = (4 - a) / 2; y <= (5 - a) / 2; ++y)
      for (int x = (4 - b) / 2; x <= (5 - b) / 2; ++x) {
        int m = 0;
        for (int i = 0; i < a; ++i)
          m |= ((1 << b) - 1) << (4 * (y + i) + x);
        hits += bool(m & mask);
        ++ways;
      }
    swap(a, b);
  }
  assert(8 % ways == 0);
  return hits * (8 / ways);
}

inline void initialize() {
  for (int m = 0; m <= 65535; ++m) {
    int f[5][5]{};
    for (int a = 1; a <= 4; ++a)
      for (int b = 1; b <= 4; ++b)
        f[a][b] = rect(m, a, b);
    int inside = 0;
    for (int i = 0; i < 2; ++i)
      for (int j = 0; j < 2; ++j)
        if (m & (0x777 << (4 * i + j)))
          inside |= 1 << (2 * i + j);
    int ix = 0;
    for (int a = 1; a <= 3; ++a)
      for (int b = a; b <= 3; ++b) {
        int term = f[a + 1][b] + f[a][b + 1] - f[a][b] - f[a + 1][b + 1];
        if (a == 3 && (inside == 6 || inside == 9))
          term -= 8;
        for (int k = 0; k < 4; ++k)
          euler[k][m] += 2 * term * weights[k][ix];
        ++ix;
      }
  }
}

inline Int score(const Grid &g) {
  auto [t, r] = g.counts();
  Int s = unit * t - (unit / 2) * r;
  int at[6]{};
  for (int i = 0; i < 4; ++i)
    for (int j = 0; j < 4; ++j)
      at[g.v[i][j]] |= 1 << (4 * i + j);
  int m = 0;
  for (int h = cap; h >= 2; --h) {
    m |= at[h];
    s += euler[h - 2][m];
  }
  return s;
}
} // namespace shade
