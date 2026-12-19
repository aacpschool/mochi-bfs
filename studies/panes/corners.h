#pragma once
#include "patchwork.h"
#include <fstream>

// Prices are antisymmetric on strips. Windows are given in their NW views.
// No implicit variable is created at query time.
namespace patchwork {
using Prices = unordered_map<U, int>;
int price(const Prices &costs, const vector<Edge> &layer, int a, int b) {
  U x = along(a, b, layer), y = along(layer[a].rows, layer[b].cols, layer);
  if (x == y)
    return 0;
  auto it = costs.find(min(x, y));
  return it == costs.end() ? 0 : (x < y ? it->second : -it->second);
}
struct Corner {
  const Parts &parts;
  unordered_map<U, int> cache;
  S tried = 0;
  bool initial;
  int bound(int start, int end) {
    auto [it, inserted] = cache.emplace(pairKey(start, end), 0);
    if (!inserted)
      return it->second;
    auto &base = parts.base;
    auto fee = [&](int i, int j) { return price(parts.prices, base, i, j); };

    // Known strips (d,c) and (m(r(b)),m(c(c))) of the missing square.
    U x = parts.nodes.at(start), y = parts.nodes.at(end);
    int d = x >> 32, c = uint32_t(x), b = base[base[y >> 32].mirror].rows;
    assert(c == base[base[uint32_t(y)].mirror].cols);
    // If even one of the three children is a wildcard, use zero.
    if (min({base[b].from, base[c].from, base[d].from}) < 0)
      return 0;
    assert(base[b].to == base[c].from && base[c].to == base[d].from);
    int v = base[b].score + base[c].score + base[d].score - fee(b, c) -
            fee(c, d) - parts.bias;
    // When child a is unlisted its score is <= 0 and both incident fees vanish.
    if (v >= 0)
      return 0;
    int ans = v;
    for (int a = parts.starts[base[d].to]; a != -1; a = parts.links[a]) {
      ++tried;
      if (base[a].to != base[b].from)
        continue;
      int u = v + base[a].score - fee(a, b) - fee(d, a);
      // A positive score for four listed children is never missing.
      if (u <= ans || u > 0)
        continue;
      if (initial) {
        int q[] = {a, b, c, d};
        if (!accepts(q, base) ||
            wide::reject(oriented[a], oriented[b], oriented[c], oriented[d],
                         base[a].dist >> 12))
          continue;
      }
      ans = u;
    }
    return it->second = ans;
  }
};
} // namespace patchwork
