// Shared column enumeration for the perimeter and corner computations.
#pragma once
#include <algorithm>
#include <array>
#include <cassert>
#include <iostream>
#include <iterator>
#include <map>
#include <numeric>
#include <set>
#include <utility>
#include <vector>
#ifdef NDEBUG
#error Leave the integer checks enabled.
#endif

namespace strip {
using namespace std;
constexpr int INF = 1 << 20;
inline int pc(int m) { return __builtin_popcount(m); }
inline bool square(int m) { return m & (m >> 1); }

struct Column {
  int m, l, r;
  int south; // edge to the unprocessed interior at the last row
  int ends;  // number of vertices of degree one
};

struct Arc {
  int i, j, k;
  int empty; // edges with both ends blank across this cut
};

struct Graph {
  int h, mask;
  vector<Column> cols;
  vector<pair<int, int>> states;
  vector<int> id;
  vector<Arc> edges;
  vector<vector<int>> from;
  vector<int> starts;
  int lookup(int m, int r) const { return id[m | (r << h)]; }

  void fillColumn(int m, int y, int l, int r, int ends) {
    if (ends > 2 || square(l) || square(r))
      return;
    if (y == h) {
      cols.push_back({m, l, r, 0, ends});
      return;
    }
    int cell = 1 << y;
    if (!(m & cell)) {
      fillColumn(m, y + 1, l, r, ends);
      return;
    }
    int vertical = pc(m & ((cell >> 1) | (cell << 1)));
    for (int a : {0, 1})
      for (int b : {0, 1}) {
        int left = l | (a << y), right = r | (b << y);
        if (square(left) || square(right))
          continue;
        int deg = vertical + a + b;
        if (deg == 1 || deg == 2)
          fillColumn(m, y + 1, left, right, ends + 2 - deg);
        if (y == h - 1 && deg <= 1 && ends + 1 - deg <= 2)
          cols.push_back({m, left, right, 1, ends + 1 - deg});
      }
  }

  explicit Graph(int rows) : h(rows), mask((1 << h) - 1), id(1 << (2 * h), -1) {
    for (int m = 0; m <= mask; m++)
      fillColumn(m, 0, 0, 0, 0);
    for (auto c : cols) {
      int &i = id[c.m | (c.r << h)];
      if (i < 0) {
        i = states.size();
        states.emplace_back(c.m, c.r);
      }
    }
    from.resize(states.size());
    for (int k = 0; k < int(cols.size()); k++) {
      auto c = cols[k];
      int j = lookup(c.m, c.r);
      int blank = mask ^ c.m;
      if (!c.l)
        starts.push_back(k);
      for (int u = blank;; u = (u - 1) & blank) {
        int i = lookup(u | c.l, c.l);
        if (i >= 0) {
          from[i].push_back(edges.size());
          edges.push_back({i, j, k, pc(blank ^ u)});
        }
        if (!u)
          break;
      }
    }
  }
  int n() const { return states.size(); }
  int price(int k) const {
    int z = mask ^ cols[k].m;
    return 4 * (pc(z & (z >> 1)) + (z & 1)) - 6 + 14 * cols[k].ends;
  }
  int cost(Arc a) const { return price(a.k) + 4 * a.empty; }
};
} // namespace strip
