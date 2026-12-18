#pragma once
#include "features.h"
#include <fstream>
#include <map>
#include <unordered_map>
// Prices for the four sites in the row one step beyond each edge.
// Read an arbitrary horizontal price B. Combine a row with its reflection.
struct Border {
  using Row = array<int, 4>;
  unordered_map<U, Row> A, B;
  int test;
  S weight;
  U mirror(U key, int h) const {
    U val = 0;
    for (int i = 0; i < h; i++)
      for (int j = 0; j < 12 / h; j++) {
        val = (val << 4) | ((key >> (4 * ((h - 1 - i) * (12 / h) + j))) & 15);
      }
    return val;
  }
  void build(istream &f) {
    int n;
    f >> weight >> test >> n;
    assert(f && weight >= 0 && weight <= 1000000000 && test >= -K &&
           test <= K && n >= 0 && n <= 50000);
    for (int i = 0; i < n; i++) {
      U z;
      int t, j, v;
      f >> t >> z >> j >> v;
      assert(f && z < (U(1) << 48) && -128 <= v && v <= 128 && v && j >= 0);
      if (t == 1) {
        assert(j < 4);
        A[z][j] = v;
        A[mirror(z, 3)][3 - j] = v;
      } else {
        assert(t == 2 && j < 3);
        B[z][j] += v;
        B[mirror(z, 4)][2 - j] -= v;
      }
    }
    for (auto &[u, row] : A)
      for (int j = 0; j < 4; j++)
        assert(A.count(mirror(u, 3)) && A.at(mirror(u, 3))[3 - j] == row[j]);
    for (auto &[u, row] : B)
      for (int j = 0; j < 3; j++)
        assert(B.count(mirror(u, 4)) && B.at(mirror(u, 4))[2 - j] == -row[j] &&
               abs(row[j]) <= 256);
  }
  Row get(const unordered_map<U, Row> &m, U key) const {
    auto it = m.find(key);
    if (it == m.end())
      return {};
    return it->second;
  }
  S charge_for(const Grid &w) const {
    S cost = 0;
    for (int side = 0; side < 4; side++) {
      auto at = [&](int r, int c) {
        if (side & 1)
          r = 3 - r;
        if (side & 2)
          swap(r, c);
        return w.g[r][c];
      };
      U top = 0, bottom = 0, left = 0, right = 0;
      for (int t = 11; t >= 0; t--) {
        top = 16 * top + at(t / 4, t % 4);
        bottom = 16 * bottom + at(1 + t / 4, t % 4);
        left = 16 * left + at(t / 3, t % 3);
        right = 16 * right + at(t / 3, 1 + t % 3);
      }
      auto a = get(A, top), d = get(A, bottom), l = get(B, left),
           r = get(B, right);
      for (int i = 0; i < 4; i++) {
        int v = 2 * a[i] + (i ? r[i - 1] : 0) - (i < 3 ? l[i] : 0);
        int h = at(0, i);
        cost += max(v, 0) - 2 * d[i] * (test >= 0 ? h == test : h >= -test);
      }
    }
    return weight * cost;
  }
};
