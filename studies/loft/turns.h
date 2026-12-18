#pragma once
#include "features.h"
#include <fstream>

// Non-negative potential indexed by a site, a level and a direction.
// Directional views are read at the site in the middle of a 3x3 square.
// The mixing function simply ties a few prices. No injectivity required.
struct Compass {
  static constexpr int M = 1 << 20;
  vector<S> prices;
  int tangent[4][2][2];
  U diagonal[4][2];
  void load() {
    ifstream f("bends.txt");
    int m, n;
    f >> m >> n;
    assert(f && m == M + 512 * (K + 1) && 0 <= n && n <= m);
    prices.assign(m, 0);
    int prev = -1;
    for (int j = 0; j < n; j++) {
      int t;
      S v;
      f >> t >> v;
      assert(f && t > prev && t < m && v > 0 && v <= 1000000000);
      prices[t] = v;
      prev = t;
    }
    cout << "turn prices " << n << endl;
  }
  void prepare(const Grid &g) {
    for (int p = 0; p < 4; p++) {
      int cx = 1 + dx[p], cy = 1 + dy[p];
      int u = 1 - 2 * dx[p], v = 1 - 2 * dy[p];
      // orientation 0 points from the central site into the face.
      for (int s = 0; s <= 1; s++) {
        int sign = s == 0 ? 1 : -1;
        U main = 0, swap = 0;
        int a = 0, b = 0, c = 0, d = 0;
        for (int i = -1; i <= 1; i++)
          for (int j = -1; j <= 1; j++) {
            int x = cx + u * sign * i, y = cy + v * sign * j;
            U h = g.g[x][y];
            main |= h << (4 * (4 + i * 3 + j));
            swap |= h << (4 * (4 + i + j * 3));
            if (h) {
              a |= 1 << (4 + i * 3 + j);
              b |= 1 << (4 + i * 3 - j);
              c |= 1 << (4 + j * 3 + i);
              d |= 1 << (4 + j * 3 - i);
            }
          }
        diagonal[p][s] = min(main, swap);
        tangent[p][1][s] = min(a, b);
        tangent[p][0][s] = min(c, d);
      }
    }
  }
  S rate(int p, int reversed, int m) const {
    U a = diagonal[p][reversed];
    U b = (a ^ (a >> 23)) * 0x9e3779b97f4a7c15ULL;
    return prices[((b >> 44) + U(m) * 192713) & (M - 1)];
  }
  S score(const int *h) const {
    S sum = 0;
    for (int p = 0; p < 4; p++) {
      int m = h[p];
      if (1 <= m && m <= K) {
        if (h[p ^ 1] > m && h[p ^ 2] > m)
          sum -= rate(p, 0, m);
        if (h[p ^ 1] == m && h[p ^ 2] == m && h[p ^ 3] < m)
          sum += rate(p, 1, m);
        for (int k = 0; k < 2; k++) {
          int f = h[p ^ (k + 1)];
          int start = M + 512 * m;
          if (f > m)
            sum -= prices[start + tangent[p][k][0]];
          if (f < m)
            sum += prices[start + tangent[p][k][1]];
          if (f == m && h[p ^ (2 - k)] == m && h[p ^ 3] < m)
            sum += 2 * prices[start + tangent[p][k][1]];
        }
      }
    }
    return sum;
  }
} compass;
