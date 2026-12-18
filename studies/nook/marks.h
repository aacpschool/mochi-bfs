#pragma once
#include "features.h"
#include "mixed.h"
#include "patchwork.h"
#include "turns.h"
#include <fstream>
// Optional fees attached to the distances at the two middle sites of
// the middle row of a 3 by 4 strip. All unlisted fees equal the base.
struct Distances {
  static constexpr int length = 3 * (K - 1);
  struct PairRow {
    S cost[length + 1] = {};
  };
  vector<PairRow> price;
  vector<int> slot;
  S multiplier[length];
  S count = 0;
  S by_mask[K + 2][16] = {};
  static S number(istream &input) {
    S z = 0;
    for (int b = 0; b < 4; b++) {
      int u = input.get();
      assert(0 <= u && u <= 255);
      z += S(u) << (8 * b);
    }
    return z;
  }
  void load(const vector<S> &regular) {
    ifstream f("marks.bin", ios::binary);
    for (S &v : multiplier) {
      f >> v;
      assert(f && 0 <= v && v <= 1000000000);
    }
    assert(f.get() == ' ' && f.get() == '\n');
    slot.resize(regular.size());
    price.emplace_back();
    while (true) {
      S id = number(f);
      if (!id)
        break;
      int code = f.get();
      assert(id > 0 && id < S(regular.size()) && 1 <= code && code <= length);
      S v = number(f);
      if (v >= (S(1) << 31))
        v -= S(1) << 32;
      if (!slot[id]) {
        slot[id] = int(price.size());
        price.emplace_back();
        for (S &x : price.back().cost)
          x = regular[id];
      }
      price[slot[id]].cost[code] = v;
    }
    assert(f.get() == EOF);
    for (int i = 0; i < length; i++)
      if (multiplier[i])
        cout << "distance term " << i << " weight " << multiplier[i] << endl;
    cout << "marked prices " << price.size() - 1 << endl;
    // Four times the mean increments of the areas f(2m), f(2m+1),
    // [F(2m+1,2m+2)+F(2m+2,2m+1)]/2 and f(2m+2).
    for (int m = 2; m <= K; m++)
      for (int low = 1; low < 16; low++) {
        int u = 0, b = 0;
        for (int j = 0; j < 4; j++) {
          u += (low >> j) & 1;
          if ((low & (1 << j)) ||
              (low & (1 << (j ^ (j == 0 || j == 3 ? 1 : 2)))))
            b++;
        }
        int v[] = {u, 2 * (b - u), 2 * (4 - b)};
        if (low == 6 || low == 9)
          by_mask[m][low] -= 8 * multiplier[3 * (m - 2) + 2];
        for (int t = 0; t < 3; t++) {
          int d = 3 * (m - 2) + t;
          by_mask[m][low] -= multiplier[d] * v[t];
          if (d + 1 < length)
            by_mask[m][low] += multiplier[d + 1] * v[t];
        }
      }
  }
  // Orient the two sites consistently with the complete key. Reading
  // the record vertically in reverse flips the sign of a fee.
  const PairRow *tab[4];
  int reflect[4];
  S single[4];
  int sign[4];
  void prepare(const Grid &g, int d, int id, const vector<U> &keys,
               const vector<S> &fees) {
    int j = abs(id);
    tab[d] = nullptr;
    sign[d] = (id < 0 ? -1 : 1);
    single[d] = sign[d] * fees[j];
    if (!slot[j])
      return;
    tab[d] = &price[slot[j]];
    U direct = 0, mirror = 0;
    bool reverse = (id < 0) != (d % 2 == 1);
    for (int x = 0; x < 3; x++)
      for (int y = 0; y < 4; y++) {
        int a = (d % 2) + (reverse ? 2 - x : x);
        U h = (d < 2 ? g.g[a][y] : g.g[y][a]);
        direct |= h << (4 * (x * 4 + y));
        mirror |= h << (4 * (x * 4 + 3 - y));
      }
    assert(min(direct, mirror) == keys[j]);
    reflect[d] = (direct < mirror ? 1 : direct > mirror ? -1 : 0);
  }
  S fee(int side, int a, int b) const {
    if (!tab[side])
      return single[side];
    if (reflect[side] < 0 || (reflect[side] == 0 && a > b))
      swap(a, b);
    int j = (min(a, b) - 2) * 3 + (a == b ? 0 : a < b ? 1 : 2);
    assert(0 <= j && j <= length);
    return sign[side] * tab[side]->cost[j];
  }
  S peak(S base, const Grid &g, const int *id, const vector<U> &keys,
         const vector<S> &fees) {
    compass.prepare(g);
    mixed.prepare(g);
    int high[4] = {K + 1, K + 1, K + 1, K + 1};
    bool hit[4] = {};
    bool seen = false;
    for (int x = 0; x < 4; x++)
      for (int y = 0; y < 4; y++) {
        int h = g.g[x][y];
        if (!h)
          continue;
        if (h == K) {
          seen = true;
          hit[0] |= x != 3;
          hit[1] |= x != 0;
          hit[2] |= y != 3;
          hit[3] |= y != 0;
        }
        for (int j = 0; j < 4; j++)
          high[j] =
              min(high[j], K - h + max(abs(1 + dx[j] - x), abs(1 + dy[j] - y)));
      }
    if (seen) {
      // All four marked distances are <=2. Each unmarked strip with
      // no point of X_K has both distances exactly 2.
      S v = 0;
      for (int j = 0; j < 4; j++) {
        if (!hit[j])
          v += 2 * multiplier[0];
        v -= id[j] < 0 ? -fees[-id[j]] : fees[id[j]];
      }
      count++;
      v += compass.score(high) + mixed.get(high);
      patchwork::record(g, high, v + base);
      return v;
    }
    for (int d = 0; d < 4; d++)
      prepare(g, d, id[d], keys, fees);
    S ans = -(S(1) << 61);
    for (int m = 2; m <= K + 1; m++) {
      int required = 0;
      bool bad = false;
      for (int j = 0; j < 4; j++) {
        if (high[j] < m)
          bad = true;
        if (high[j] == m)
          required |= 1 << j;
      }
      if (bad)
        break;
      // low indicates which sites attain the minimum.
      for (int low = 1; low < 16; low++)
        if ((low & required) == required) {
          int h[4];
          for (int j = 0; j < 4; j++)
            h[j] = m + 1 - ((low >> j) & 1);
          S v = by_mask[m][low] - fee(0, h[0], h[1]) - fee(1, h[2], h[3]) -
                fee(2, h[0], h[2]) - fee(3, h[1], h[3]);
          v += compass.score(h) + mixed.get(h);
          patchwork::record(g, h, v + base);
          ans = max(ans, v);
          count++;
        }
    }
    assert(ans > -(S(1) << 60));
    return ans;
  }
} distances;
