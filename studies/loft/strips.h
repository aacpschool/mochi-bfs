#pragma once
#include "local.h"
#include <cstdio>
#include <iostream>
#include <vector>
constexpr int W = 4096; // three bits per symbol, four symbols per row
constexpr int M = W * W;
constexpr int inside = 0x660;
int rev[W];
struct Strip {
  // The low twelve bits are the outer row, the high twelve are nearest
  // the opposite edge. The reflected strip is always given the same value.
  static U code(int a, int b, int c) { return (U(c) * W + b) * W + a; }
  static U orient(int a, int b, int c) {
    return min(code(a, b, c), code(rev[a], rev[b], rev[c]));
  }
  static U key(int a, int b, int c) {
    return min(orient(a, b, c), orient(c, b, a));
  }
};
struct Grid : Block {
  int row[4], col[4];
  int occupied, high;
  void load(int a, int b, int c, int d) {
    row[0] = a;
    row[1] = b;
    row[2] = c;
    row[3] = d;
    for (int j = 0; j < 4; j++) {
      col[j] = 0;
      for (int i = 0; i < 4; i++) {
        g[i][j] = (row[i] >> (3 * j)) & 7;
        col[j] |= g[i][j] << (3 * i);
      }
    }
  }
  static U pack(const int *s, bool back, bool mirror) {
    U z = 0;
    for (int i = 0; i < 4; i++) {
      int a = s[back ? 3 - i : i];
      z = z * W + (mirror ? rev[a] : a);
    }
    return z;
  }
  bool least() const {
    U a = pack(row, false, false);
    for (int i = 0; i < 2; i++)
      for (int j = 0; j < 2; j++)
        if (a > pack(row, i, j) || a > pack(col, i, j))
          return false;
    return true;
  }
  void classify(int K = 7) {
    occupied = high = 0;
    for (int i = 0; i < 4; i++)
      for (int j = 0; j < 4; j++) {
        int b = 1 << (4 * i + j);
        int k = g[i][j];
        if (k)
          occupied |= b;
        if (k == K)
          high |= b;
      }
  }
  U full() const {
    U z = 0;
    for (int i = 0; i < 4; i++)
      for (int j = 0; j < 4; j++)
        z |= U(g[i][j]) << (4 * (4 * i + j));
    return z | (U(target()) << 63);
  }
};
// Sorted by the first two rows. No hash table determines the certificate index.
struct Catalogue {
  struct Last {
    uint16_t row;
  };
  vector<int> start;
  vector<Last> last;
  vector<int> shifts;
  vector<U> keys{0};
  void build() {
    for (int a = 0; a < W; a++)
      for (int j = 0; j < 4; j++)
        rev[a] |= ((a >> (3 * j)) & 7) << (3 * (3 - j));
    vector<vector<uint16_t>> next(1 << 18);
    int total = 0;
    Block b;
    for (int a = 0; a < 512; a++)
      for (int d = 0; d < 512; d++) {
        for (int j = 0; j < 3; j++) {
          b.g[0][j] = (a >> (3 * j)) & 7;
          b.g[1][j] = (d >> (3 * j)) & 7;
        }
        for (int t = 0; t < 512; t++) {
          for (int j = 0; j < 3; j++)
            b.g[2][j] = (t >> (3 * j)) & 7;
          if (b.admissible()) {
            next[a * 512 + d].push_back(t);
            total++;
          }
        }
      }
    cout << "3x3 " << total << endl;
    start.resize(M + 1);
    last.reserve(12000000);
    for (int a = 0; a < W; a++)
      for (int d = 0; d < W; d++) {
        start[a * W + d] = last.size();
        auto &left = next[(a % 512) * 512 + d % 512];
        auto &right = next[(a / 8) * 512 + d / 8];
        if (left.empty() || right.empty())
          continue;
        for (int p : right)
          for (int q : left)
            if ((q >> 3) == (p & 63)) {
              uint16_t t = 8 * p + q % 8;
              last.push_back({t});
              U key = Strip::key(a, d, t);
              if (key == Strip::code(a, d, t) && key != Strip::orient(t, d, a))
                keys.push_back(key);
            }
      }
    start[M] = last.size();
    sort(keys.begin(), keys.end());
    assert(adjacent_find(keys.begin(), keys.end()) == keys.end());
    cout << "3x4 " << last.size() << " prices " << keys.size() - 1 << endl;
    shifts.resize(last.size());
    for (int a = 0; a < W; a++)
      for (int d = 0; d < W; d++) {
        for (int u = start[a * W + d]; u < start[a * W + d + 1]; u++) {
          int t = last[u].row;
          if (u > start[a * W + d])
            assert(last[u - 1].row < t);
          U p = Strip::orient(a, d, t), q = Strip::orient(t, d, a);
          if (p == q)
            continue;
          U k = min(p, q);
          auto pos = lower_bound(keys.begin(), keys.end(), k);
          assert(pos != keys.end() && *pos == k);
          int id = pos - keys.begin();
          shifts[u] = p < q ? id : -id;
        }
      }
  }
  int lookup(int a, int b, int c) const {
    int l = start[a * W + b], r = start[a * W + b + 1];
    int e = r;
    while (l < r) {
      int m = (l + r) / 2;
      if (last[m].row < c)
        l = m + 1;
      else
        r = m;
    }
    assert(l < e && last[l].row == c);
    return shifts[l];
  }
  template <class Process> void enumerate(Process apply) const {
    Grid g;
    U total = 0, orbits = 0, admitted = 0;
    for (int a = 0; a < W; a++)
      for (int b = 0; b < W; b++) {
        if (a > rev[a])
          continue;
        for (int i = start[a * W + b]; i < start[a * W + b + 1]; i++) {
          int c = last[i].row;
          for (int j = start[b * W + c]; j < start[b * W + c + 1]; j++) {
            int d = last[j].row;
            if (a > d || a > rev[d])
              continue;
            total++;
            g.load(a, b, c, d);
            if (!g.least())
              continue;
            orbits++;
            g.classify();
            if (!g.escapes(g.high, g.occupied) || !g.possible())
              continue;
            auto *s = g.col;
            int id[4] = {shifts[i], -shifts[j], lookup(s[0], s[1], s[2]),
                         -lookup(s[1], s[2], s[3])};
            admitted++;
            apply(g, id);
          }
        }
      }
    cout << "4x4 after first comparisons " << total << " orbits " << orbits
         << " admitted " << admitted << endl;
  }
};
