#pragma once
#include "picture.h"
#include "corners.h"

#include "shells.h"

namespace patchwork {
struct Charge {
  Prices values;
  int wild, full = 0, tip = 0;
  vector<int> gain;
  int fee(int a, int b) const { return price(values, edges, a, b); }
  void read() {
    wild = edges.size();
    edges.push_back({-1, -1, wild, wild, wild, 0, 0});
    gain.assign(wild, 0);
    ifstream f("strips.txt");
    int i, j, t;
    int partial = 0;
    while (f >> i) {
      f >> j >> t;
      assert(f && 0 <= i && i < wild && 0 <= j && j <= wild);
      assert(-60000000 <= t && t <= 60000000 && t != 0);
      if (j == wild) {
        tip = max(tip, abs(t));
        partial++;
      } else {
        full = max(full, abs(t));
        assert(edges[i].to == edges[j].from);
      }
      U k = pairKey(i, j);
      int a = edges[i].rows, b = edges[j].cols;
      assert(k == along(i, j, edges) && k < along(a, b, edges));
      bool fresh = values.emplace(k, t).second;
      assert(fresh);
      auto check = [&](int x, int y, int v) {
        assert(fee(x, y) == v);
        if (x != wild && y != wild)
          gain[x] = max(gain[x], -v);
      };
      check(i, j, t);
      check(edges[j].mirror, edges[i].mirror, t);
      check(a, b, -t);
      check(edges[b].mirror, edges[a].mirror, -t);
    }
    assert(f.eof() && full > 0 && tip > 0);
    cout << "ordinary " << values.size() - partial << " cap " << full
         << " touching missing " << partial << " cap " << tip << endl;
    // sweep iterates exactly the real edges.
    edges.pop_back();
  }
};
} // namespace patchwork
