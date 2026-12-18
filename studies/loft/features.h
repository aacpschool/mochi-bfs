#pragma once
#include "comps.h"
#include "strips.h"
constexpr int stride = 13;
constexpr int features = K * stride;
S weights[features];

// Eight times the average over the two orientations and all closest placements.
int hit(int mask, int a, int b) {
  int count = 0, ways = 0;
  for (int d = 0; d < 2; d++) {
    for (int i = (4 - a) / 2; i <= (5 - a) / 2; i++)
      for (int j = (4 - b) / 2; j <= (5 - b) / 2; j++) {
        int sub = 0;
        for (int u = i; u < i + a; u++)
          for (int v = j; v < j + b; v++)
            sub |= 1 << (4 * u + v);
        count += bool(mask & sub);
        ways++;
      }
    swap(a, b);
  }
  assert(8 % ways == 0);
  return (8 / ways) * count;
}
struct Table {
  S ordinary[65536] = {};
  int r = 0;
  S first = 0, second = 0;
  bool present = false;
} tables[K + 1];
S subtractY = 0;
void init_tables() {
  for (int j = 1; j <= K; j++) {
    auto &t = tables[j];
    S *w = weights + stride * (j - 1);
    for (int k = 0; k < stride; k++)
      if (w[k])
        t.present = true;
    if (!t.present)
      continue;
    int r = t.r = 2 * j + 1;
    subtractY += 4 * w[6] + 4 * w[7] + 20 * w[8];
    t.first = w[9];
    t.second = w[10];
    for (int m = 1; m < 65536; m++) {
      int f[5][5] = {};
      for (int a = 1; a <= 4; a++)
        for (int b = 1; b <= 4; b++)
          f[a][b] = hit(m, a, b);
      int k = 0;
      S &v = t.ordinary[m];
      for (int a = 1; a <= 3; a++)
        for (int b = a; b <= 3; b++) {
          int e = f[a + 1][b] + f[a][b + 1] - f[a][b] - f[a + 1][b + 1];
          int q = hole_value(m, a, b) + hole_value(m, b, a);
          v += w[k++] * (e - (b == 3 ? 0 : q));
          if (b == 3 && a < 3)
            v += w[10 + a] * (e - q);
        }
      int n = __builtin_popcount(m & inside);
      v += w[6] * (4 * r * int(n > 0) - (r - 1) * n);
      v += w[7] * (4 + (r - 3) * (8 - f[3][4]));
      v += w[8] * (6 * (r + 1) * n);
    }
  }
}
int rank_value(const Grid &g, int j, bool restricted) {
  auto legal = [&](int u, int v) {
    int low = K + 1, high = 0;
    for (int a = u; a <= u + 1; a++)
      for (int b = v; b <= v + 1; b++) {
        int x = g.g[a][b];
        if (!x)
          continue;
        low = min(low, x);
        high = max(high, x);
      }
    return high && low >= j && (!restricted || high == low + 1 || low == K);
  };
  int n = 0;
  for (int u = 1; u <= 2; u++)
    for (int v = 1; v <= 2; v++)
      n += g.g[u][v] >= j;
  if (!legal(1, 1))
    return -n;
  int gain = 3 * n - 4;
  for (int d = 0; d < 2; d++) {
    if (g.g[1 + d][1] >= j && g.g[1 + d][2] >= j && legal(2 * d, 1))
      gain -= 2;
    if (g.g[1][1 + d] >= j && g.g[2][1 + d] >= j && legal(1, 2 * d))
      gain -= 2;
  }
  return gain;
}
S charge(const Grid &g, int Y) {
  S v = -subtractY * Y;
  for (int j = 1; j <= K; j++) {
    auto &t = tables[j];
    if (!t.present)
      continue;
    int m = 0, peak = 0;
    for (int i = 0; i < 4; i++)
      for (int k = 0; k < 4; k++) {
        int z = g.g[i][k];
        if (z >= j)
          m |= 1 << (4 * i + k);
        if (i >= 1 && i <= 2 && k >= 1 && k <= 2)
          peak = max(peak, z);
      }
    v += t.ordinary[m];
    if (peak >= min(t.r, K))
      v += 20 * weights[stride * (j - 1) + 8];
    if (t.first)
      v += t.first * rank_value(g, j, false);
    if (t.second)
      v += t.second * rank_value(g, j, true);
  }
  return v;
}
