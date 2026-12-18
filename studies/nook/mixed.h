#pragma once
#include "features.h"
#include <fstream>
// The first family combines the dilations of X_j and X_K.
// The second applies a distance-dependent threshold and counts
// only diagonal links which could be needed.
struct Mixed {
  static constexpr int R = 40;
  static constexpr int N = (K + 1) * (K + 1) * (K + 1) * (K + 1);
  S weight[K][K + 1], flex[R], value[2 * N][16 * (K + 2)];
  int gate[R][K + 3], state;
  static int score(int mask, bool extra) {
    int q = -__builtin_popcount(mask) - 4 * (mask == 15);
    for (int r : {3, 5, 10, 12})
      if ((r & mask) == r)
        q += 2;
    if (extra && (mask == 6 || mask == 9))
      q += 4;
    return q;
  }
  void load() {
    ifstream f("mix.txt");
    for (int j = 0; j < K; j++)
      for (int t = 0; t <= K; t++) {
        S &v = weight[j][t];
        f >> v;
        assert(f && v >= 0 && v <= 1000000000);
        if (v)
          cout << "mixed level " << j + 1 << " radius " << t << " weight " << v
               << endl;
      }
    for (S &v : flex) {
      f >> v;
      assert(f && v >= 0 && v <= 1000000000);
    }
    int num = 0;
    f >> num;
    assert(f && num == R);
    for (int j = 0; j < R; j++) {
      int prev = 0;
      for (int t = 0; t < K + 3; t++) {
        int &v = gate[j][t];
        f >> v;
        assert(f && v >= 0 && v <= K);
        if (t <= 1)
          assert(v == 0);
        if (prev > 0)
          assert(v > 0 && abs(v - prev) <= 1);
        prev = v;
      }
      if (flex[j])
        cout << "flexible cut " << j << " weight " << flex[j] << endl;
    }
    for (int a = 0; a < N; a++)
      for (int m = 0; m <= K + 1; m++)
        for (int mask = 1; mask < 16; mask++) {
          int h[4], d[4], q = a;
          for (int i = 0; i < 4; i++) {
            h[i] = q % (K + 1);
            q /= K + 1;
            d[i] = m + 1 - ((mask >> i) & 1);
          }
          S fixed = 0;
          for (int j = 0; j < K; j++)
            for (int t = 0; t <= K; t++) {
              if (!weight[j][t] || m < t)
                continue;
              int b = 0;
              for (int y = 0; y < 4; y++)
                if (d[y] <= t || h[y] >= j + 1)
                  b |= 1 << y;
              fixed += score(b, false) * weight[j][t];
            }
          S total[2] = {fixed, fixed};
          for (int j = 0; j < R; j++)
            if (flex[j]) {
              int b = 0;
              for (int y = 0; y < 4; y++)
                if (h[y] >= gate[j][d[y]])
                  b |= 1 << y;
              for (int c = 0; c < 2; c++)
                total[c] += score(b, c) * flex[j];
            }
          for (int c = 0; c < 2; c++)
            value[a + N * c][16 * m + mask] = total[c];
        }
  }
  void prepare(const Grid &g) {
    int high[4] = {};
    state = 0;
    for (int i = 3; i >= 0; i--) {
      for (int u = dx[i]; u <= dx[i] + 2; u++)
        for (int v = dy[i]; v <= dy[i] + 2; v++)
          high[i] = max(high[i], g.g[u][v]);
      state = (K + 1) * state + high[i];
    }
    for (int i = 0; i < 4; i++) {
      int j = 3 - i;
      int z = g.g[1 + dx[j]][1 + dy[j]], p = g.g[3 * dx[j]][3 * dy[j]];
      if (z > 0 && z == high[i] && p == z + 1 && high[j] == p) {
        state += N;
        break;
      }
    }
  }
  S get(const int *h) const {
    int m = *min_element(h, h + 4), mask = 0;
    for (int i = 0; i < 4; i++)
      if (h[i] == m)
        mask |= 1 << i;
    return value[state][16 * m + mask];
  }
} mixed;
