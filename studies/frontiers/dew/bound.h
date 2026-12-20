#pragma once
#include "front.h"
#include <vector>

namespace dew {
// The reverse pass works at cap 2. Its corner alphabet is empty / one / high.
// At a one, any flag absent in the reverse half is required in the forward
// half. The stored upper bound is 1 + max suffix score, with 0 for impossible.
struct Bound {
  using Bytes = std::vector<unsigned char>;
  int w, h;
  std::vector<Bytes> columns;
  std::vector<std::array<Bytes, 2>> inside;
  explicit Bound(Frame f) : w(f.w), h(f.h), columns(h), inside(h * w) {}

  // Whole columns keep both flags, six symbols in all.
  template <bool reverse> int column(Small k) const {
    int code = 0;
    for (int x = 1; x < w; x++) {
      int t = Short::get(k, reverse ? w - x : x);
      code = 6 * code + (t < 4    ? 0
                         : t >= 8 ? 5
                                  : 1 + ((t & 3) ^ (reverse ? 3 : 0)));
    }
    return code;
  }
  // At an interior split after x=j, the two corners in column-slot j
  // exchange roles with the extra slot when we rotate the board by 180 degrees.
  // One table per flag suffices for an upper bound and costs 2 * 4^w bytes.
  template <bool reverse> int part(Small k, int j, int bit) const {
    int code = 0;
    for (int x = 0; x < w; x++) {
      int slot = reverse ? (x == 0 ? w - j : x == j ? 0 : w - x) : x;
      int t = Short::get(k, slot);
      code = 4 * code + (t < 4    ? 0
                         : t >= 8 ? 3
                                  : 1 + (((t >> bit) & 1) ^ int(reverse)));
    }
    return code;
  }
  template <class Rows> void save(int i, int j, const Rows &rows) {
    if (i == h)
      return;
    if (j == w) {
      int n = 1;
      for (int x = 1; x < w; x++)
        n *= 6;
      auto &v = columns[h - i];
      v.assign(n, 0);
      for (const auto &a : rows) {
        auto &p = v[column<true>(a.key)];
        p = std::max<int>(p, a.score + 1);
      }
      for (int m = 1; m < n; m *= 6)
        for (int z = 0; z < n; z += 6 * m)
          for (int d = z + m; d < z + 2 * m; d++) {
            v[d + m] = std::max(v[d + m], v[d]);
            v[d + 2 * m] = std::max(v[d + 2 * m], v[d]);
            v[d + 3 * m] = std::max({v[d + 3 * m], v[d + 2 * m], v[d + m]});
          }
    } else if (i > 1) {
      for (int bit = 0; bit < 2; bit++) {
        auto &v = inside[(h + 1 - i) * w + w - j][bit];
        int n = 1 << (2 * w);
        v.assign(n, 0);
        for (const auto &a : rows) {
          auto &p = v[part<true>(a.key, w - j, bit)];
          p = std::max<int>(p, a.score + 1);
        }
        for (int m = 1; m < n; m *= 4)
          for (int z = 0; z < n; z += 4 * m)
            for (int d = z + m; d < z + 2 * m; d++)
              v[d + m] = std::max(v[d + m], v[d]);
      }
    }
  }
  bool keep(Small k, int i, int j, int need) const {
    if (i == h)
      return true;
    if (j == w)
      return columns[i][column<false>(k)] > need;
    if (i == 1)
      return true;
    const auto &v = inside[i * w + j];
    return v[0][part<false>(k, j, 0)] > need &&
           v[1][part<false>(k, j, 1)] > need;
  }
};
} // namespace dew
