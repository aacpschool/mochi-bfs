#pragma once
#include <algorithm>
#include <cstdint>
// The four input windows are in cyclic order, each in its NW orientation.
// All tests are necessary conditions away from the starting point.
namespace wide {
using Word = uint64_t;
constexpr int top = 10;
struct Square {
  int h[5][5];
  void fill(Word a, Word b, Word c, Word d) {
    for (int i = 0; i < 4; i++)
      for (int j = 0; j < 4; j++)
        h[i][j] = (a >> (4 * (4 * i + j))) & 15;
    for (int j = 0; j < 4; j++) {
      h[j][4] = (b >> (4 * j)) & 15;
      h[4][j] = (d >> (16 * j)) & 15;
    }
    h[4][4] = c & 15;
  }
  // At most one site in each incident face is the specified parent.
  // A different parent in a wholly visible legal face gives an alternative.
  bool other(int r, int c, int x, int y, int k) const {
    for (int a = std::max(0, r - 1); a <= std::min(r, 3); a++)
      for (int b = std::max(0, c - 1); b <= std::min(c, 3); b++) {
        bool ok = true, found = false;
        for (int i = a; i <= a + 1; i++)
          for (int j = b; j <= b + 1; j++) {
            int z = h[i][j];
            if (z != 0 && z != k && z != k - 1)
              ok = false;
            if (z == k && (i != x || j != y))
              found = true;
          }
        if (ok && found)
          return true;
      }
    return false;
  }
  bool goal(int a, int b, int x, int y) const {
    for (int i = a; i <= a + 1; i++)
      for (int j = b; j <= b + 1; j++) {
        if (i < 0 || j < 0 || i > 4 || j > 4)
          continue;
        if (h[i][j] || other(i, j, x, y, 1))
          return false;
      }
    return true;
  }
  bool owns(int x, int y, int k) const {
    for (int a = x - 1; a <= x; a++)
      for (int b = y - 1; b <= y; b++) {
        bool clean = true;
        for (int i = a; i <= a + 1; i++)
          for (int j = b; j <= b + 1; j++)
            if (i != x || j != y) {
              if (h[i][j] && h[i][j] != k - 1)
                clean = false;
            }
        if (!clean)
          continue;
        if (k > 1) {
          for (int i = a; i <= a + 1; i++)
            for (int j = b; j <= b + 1; j++)
              if (h[i][j] == k - 1 && !other(i, j, x, y, k))
                return true;
        } else {
          for (int i = a - 1; i <= a + 1; i++)
            for (int j = b - 1; j <= b + 1; j++)
              if (goal(i, j, x, y))
                return true;
        }
      }
    return false;
  }
  int check(int radius) const {
    // Distance of the central point to a top label within this square.
    int m = 3;
    unsigned high = 0, otherLabel = 0;
    for (int i = 0; i < 5; i++)
      for (int j = 0; j < 5; j++) {
        int z = h[i][j];
        if (z == top) {
          m = std::min(m, std::max(std::abs(i - 2), std::abs(j - 2)));
          high |= 1u << (5 * i + j);
        } else if (z)
          otherLabel |= 1u << (5 * i + j);
      }
    if (m != std::min(3, radius))
      return 1;
    for (int i = 1; i < 4; i++)
      for (int j = 1; j < 4; j++) {
        int k = h[i][j];
        if (k && k < top && !owns(i, j, k))
          return 2;
      }
    // All paths towards the source must leave the visible block.
    unsigned reached = high & 0x1f8c63fu;
    while (reached != high) {
      unsigned old = reached;
      for (int i = 0; i < 4; i++)
        for (int j = 0; j < 4; j++) {
          unsigned face = 99u << (5 * i + j);
          if ((reached & face) && !(otherLabel & face))
            reached |= high & face;
        }
      if (old == reached)
        return 3;
    }
    return 0;
  }
};
inline int reject(Word a, Word b, Word c, Word d, int s) {
  Square g;
  g.fill(a, b, c, d);
  return g.check(s);
}
} // namespace wide
