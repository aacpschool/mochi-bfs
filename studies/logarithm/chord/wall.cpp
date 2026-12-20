/*
 * Check a wall at the center of a 5x5 patch. A marked through vertex
 * must be the only point of its path on this column inside the patch.
 * A global crossing witness chosen away from the strip's ends has this
 * property even when its path is cropped to the patch.
 */
#include <cassert>
#include <cstdint>
#include <iostream>
using Mask = std::uint32_t;
constexpr int wall = 12;
constexpr Mask bit(int x) { return Mask(1) << x; }
constexpr Mask col = bit(2) | bit(7) | bit(12) | bit(17) | bit(22);
constexpr Mask last = col << 2;
constexpr Mask first = col >> 2;
constexpr Mask all = bit(25) - 1;
Mask near(Mask m) {
  return (((m & ~last) << 1) | ((m & ~first) >> 1) | (m << 5) | (m >> 5)) & all;
}
int count(Mask m) { return __builtin_popcount(m); }
int main() {
  std::uint64_t paths = 0, tests[3][5] = {};
  for (Mask m = 0; m <= all; ++m) {
    if (m & bit(wall))
      continue;
    Mask components = m, candidates = 0, charged = 0;
    bool good = true;
    while (components && good) {
      Mask pending = components & -components, seen = pending;
      int edges = 0;
      while (pending) {
        Mask p = pending & -pending;
        pending ^= p;
        Mask n = m & near(p);
        int deg = count(n);
        if (deg > 2) {
          good = false;
          break;
        }
        if (deg == 2)
          charged |= p;
        edges += deg;
        pending |= n & ~seen;
        seen |= n;
      }
      if (!good || edges != 2 * (count(seen) - 1)) {
        good = false;
        break;
      }
      for (int v : {wall - 5, wall + 5}) {
        if ((seen & col) == bit(v) && (seen & bit(v - 1)) &&
            (seen & bit(v + 1)))
          candidates |= bit(v);
      }
      components ^= seen;
    }
    if (!good)
      continue;
    ++paths;
    int paid = count(charged & near(bit(wall)));
    for (Mask s = candidates;; s = (s - 1) & candidates) {
      int k = count(s);
      assert(paid + k <= 4);
      ++tests[k][paid];
      if (!s)
        break;
    }
  }
  std::cout << "center empty, disjoint induced paths " << paths << "\n";
  std::cout << "marks / degree-2 neighbors 0 1 2 3 4\n";
  for (int i = 0; i <= 2; i++) {
    std::cout << i;
    for (auto n : tests[i])
      std::cout << " " << n;
    std::cout << "\n";
  }
}
