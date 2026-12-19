#pragma once
#include "patchwork.h"
#include "physical.h"
namespace patchwork {
// Windows are given as cyclic tuples. Each child is in the NW orientation.
// Insert a point of that child at its position in a parent of side n.
inline void rotate_back(int n, int k, int &x, int &y) {
  for (int step = 0; step < k; step++) {
    int i = y, j = n - 1 - x;
    x = i;
    y = j;
  }
}
inline int nearest(int x, int y) { return max(abs(x), abs(y)); }
struct Picture {
  int h[36], d[36];
  Picture() {
    fill(h, h + 36, -1);
    fill(d, d + 36, -1);
  }
  static void assign(int &a, int b) {
    assert(a == -1 || a == b);
    a = b;
  }
  void small(int id, const Parts &parts, int outer, int inner) {
    Small s{oriented[id], parts.base[id].dist, 0};
    for (int i = 0; i < 4; i++)
      for (int j = 0; j < 4; j++) {
        int x = i, y = j;
        rotate_back(5, inner, x, y);
        rotate_back(6, outer, x, y);
        assign(h[6 * x + y], s.label(i, j));
        if (0 < i && i < 3 && 0 < j && j < 3)
          assign(d[6 * x + y], s.radius(i, j));
      }
  }
  void build(const Quad &q, int missing, const Parts &parts) {
    for (int i = 0; i < 4; i++) {
      int a = q[i];
      if (a == missing)
        continue;
      const auto &base = parts.base;
      // Unpack the bottom two children. To obtain the upper two,
      // reverse the rows and undo the two resulting transpositions.
      U lower = parts.nodes[edges[a].from],
        upper = parts.nodes[edges[edges[a].rows].from];
      Quad child{base[upper >> 32].mirror, base[uint32_t(upper)].mirror,
                 int(uint32_t(lower)), int(lower >> 32)};
      for (int k = 0; k < 4; k++) {
        assert(base[child[k]].to == base[child[(k + 1) % 4]].from);
        small(child[k], parts, i, k);
      }
    }
  }
  int minimum() const { return min({d[14], d[15], d[20], d[21]}); }
  // A site can witness a minimum only if it violates no visible radius.
  bool witness(int x, int y) const {
    if (0 <= x && x < 6 && 0 <= y && y < 6 && h[6 * x + y] != 10 &&
        h[6 * x + y] != -1)
      return false;
    for (int i = 1; i <= 4; i++)
      for (int j = 1; j <= 4; j++)
        if (nearest(x - i, y - j) < d[6 * i + j])
          return false;
    return true;
  }
  bool consistent() const {
    for (int k = 0; k < 36; k++)
      if (h[k] == 10 && !witness(k / 6, k % 6))
        return false;
    for (int i = 1; i <= 4; i++)
      for (int j = 1; j <= 4; j++) {
        int r = d[6 * i + j];
        if (r < 0 || r == 11)
          continue;
        assert(r <= 10);
        bool found = false;
        for (int k = -r; k <= r; k++)
          if (witness(i + k, j - r) || witness(i + k, j + r) ||
              witness(i - r, j + k) || witness(i + r, j + k)) {
            found = true;
            break;
          }
        if (!found)
          return false;
      }
    return true;
  }
  int reject() const {
    if (!consistent())
      return 1;
    original::Check solver;
    return solver.test(h) ? 2 : 0;
  }
};
} // namespace patchwork
