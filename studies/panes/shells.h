#pragma once
#include "picture.h"
#include <fstream>

namespace patchwork {
// The squared neighbourhood grows in two half steps. At the first
// radius that touches a given face, retain the pattern of its nearest
// corners up to rotations and reflections.
struct Scale {
  int shift[56] = {}, peak = 0;
  static int kind(int a, int b, int c, int d) {
    int t = min({a, b, c, d});
    assert(0 <= t && t <= 11);
    if (t == 11)
      return 55;
    int k = (a == t) + (b == t) + (c == t) + (d == t);
    if (k == 2)
      k = ((a == t && d == t) || (b == t && c == t)) ? 2 : 1;
    else if (k == 1)
      k = 0;
    return 5 * t + k;
  }
  void read() {
    ifstream f("shift.txt");
    int bound;
    f >> bound;
    assert(f);
    S weights[32];
    for (int j = 0; j < 32; j++) {
      int i;
      f >> i >> weights[j];
      assert(f && i == j && 0 <= weights[j] && weights[j] <= 50000000);
    }
    f >> ws;
    assert(f.eof());
    for (int i = 0; i <= 10; i++) {
      // One, two adjacent, two opposite, three, or all four.
      cout << "radius " << i << " charges";
      const int corners[] = {1, 2, 2, 3, 4};
      const int edges[] = {2, 3, 4, 4, 4};
      for (int k = 0; k < 5; k++) {
        int n = corners[k], l = edges[k], v[33] = {};
        // Four times each of A_i, B_i, C_i.
        v[3 * i] = i == 0 ? 2 * n : n;
        v[3 * i + 1] = 2 * (l - n);
        v[3 * i + 2] = 2 * (4 - l);
        S score = 0;
        for (int j = 0; j < 32; j++)
          score += weights[j] * (v[j] - v[j + 1]);
        assert(-50000000 <= score && score <= 15000000);
        shift[5 * i + k] = int(score);
        peak = max(peak, int(score));
        cout << " " << score;
      }
      cout << endl;
    }
    assert(shift[55] == 0);
  }
  int amount(const Parts &parts, int a) const {
    // The inward 4x4 grandchild sees the same central face in
    // each retained 5x5 window, possibly in a different orientation.
    int x = parts.base[uint32_t(parts.nodes[edges[a].from])].dist;
    return shift[kind(x & 15, (x >> 4) & 15, (x >> 8) & 15, x >> 12)];
  }
  int amount(const Picture &p) const {
    return shift[kind(p.d[14], p.d[15], p.d[20], p.d[21])];
  }
};
} // namespace patchwork
