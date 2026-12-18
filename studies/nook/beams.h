#pragma once
#include "features.h"
#include <fstream>
#include <string>
#include <unordered_map>
// One table represents a directed potential at a pair consisting of
// a 3x3 neighbourhood and the offset of a white face. The value is
// measured in units of 1/128. Unlisted pairs have value zero.
struct Beacon {
  struct Pair {
    int in = 0, out = 0;
  };
  struct Table {
    Pair values[32][32] = {};
    vector<pair<int, int>> offsets;
    Pair get(int i, int j) const {
      assert(-16 <= i && i < 16 && -16 <= j && j < 16);
      return values[i + 16][j + 16];
    }
  };
  int k, b;
  S weight;
  unordered_map<U, Table> stored;
  Table empty;
  void build(istream &f) {
    int n;
    f >> weight >> k >> b >> n;
    assert(f && 0 <= weight && weight <= 1000000000 && k >= 2 && k <= K &&
           b >= 0 && b <= k - 2 && n >= 0 && n <= 100000);
    for (int j = 0; j < n; j++) {
      U code;
      int x, y, in, out;
      f >> code >> x >> y >> in >> out;
      assert(f && code < (U(1) << 36) && in >= 0 && in <= 128 && out >= 0 &&
             out <= 128 && in + out);
      int age = int((code >> 16) & 15);
      assert(age >= 1 && age < k && -age - 1 <= x && x <= age &&
             -age - 1 <= y && y <= age);
      // Coordinates of centres are integers. White faces have coordinates
      // x+1/2, y+1/2.
      for (int trans = 0; trans < 2; trans++)
        for (int a : {1, -1})
          for (int d : {1, -1}) {
            U image = 0;
            for (int r = -1; r <= 1; r++)
              for (int c = -1; c <= 1; c++) {
                int i = a * r, l = d * c;
                if (trans)
                  swap(i, l);
                image |= ((code >> (4 * (3 * r + c + 4))) & 15)
                         << (4 * (3 * i + l + 4));
              }
            int i = a > 0 ? x : -x - 1, l = d > 0 ? y : -y - 1;
            if (trans)
              swap(i, l);
            Table &t = stored[image];
            auto &p = t.values[i + 16][l + 16];
            if (!p.in && !p.out)
              t.offsets.emplace_back(i, l);
            else
              assert(in == p.in && out == p.out);
            p = {in, out};
          }
    }
  }
  const Table *lookup(const Grid &w, int r, int c) const {
    U key = 0;
    for (int i = r + 1; i >= r - 1; i--)
      for (int j = c + 1; j >= c - 1; j--)
        key = 16 * key + w.g[i][j];
    auto p = stored.find(key);
    return p == stored.end() ? &empty : &p->second;
  }
  bool outside(const Grid &w, int x, int y) const {
    for (int i = 0; i < 4; i++)
      for (int j = 0; j < 4; j++) {
        int radius = min(k, w.g[i][j]) - b;
        if (x >= i - radius && x < i + radius && y >= j - radius &&
            y < j + radius)
          return false;
      }
    return true;
  }
  bool supply(const Grid &w, int i, int j, int x, int y) const {
    if (i - 1 <= x && x <= i && j - 1 <= y && y <= j)
      return true;
    if (w.g[i][j] != 1)
      return false;
    for (int t = 0; t < 4; t++)
      if (w.get(x + dx[t], y + dy[t]) > 0)
        return false;
    for (int r = i - 1; r <= i; r++)
      for (int c = j - 1; c <= j; c++) {
        if (abs(r - x) > 1 || abs(c - y) > 1)
          continue;
        if (w.g[r][c] <= 1 && w.g[r + 1][c] <= 1 && w.g[r][c + 1] <= 1 &&
            w.g[r + 1][c + 1] <= 1)
          return true;
      }
    return false;
  }
  bool upward(const Grid &w, int i, int j, int a, int c) const {
    int h = w.g[i][j];
    if (w.g[a][c] != h + 1)
      return false;
    for (int r = max(i, a) - 1; r <= min(i, a); r++)
      for (int s = max(j, c) - 1; s <= min(j, c); s++) {
        bool ok = true;
        for (int t = 0; t < 4; t++) {
          int v = w.g[r + dx[t]][s + dy[t]];
          if (v && v != h && v != h + 1)
            ok = false;
        }
        if (ok)
          return true;
      }
    return false;
  }
  S charge_for(const Grid &w, int Y) const {
    bool side[4] = {};
    int present = 0;
    for (int i = 0; i < 4; i++)
      for (int j = 0; j < 4; j++)
        if (w.g[i][j] >= k) {
          side[0] |= i < 3;
          side[1] |= i > 0;
          side[2] |= j < 3;
          side[3] |= j > 0;
          present = 1;
        }
    int count = 0;
    for (bool h : side)
      if (h)
        count++;
    int amount = 128 * (4 * (present - Y) +
                        2 * (2 * k - 2 * b - 4) * (4 * present - count));
    const Table *tab[2][2] = {};
    for (int i = 1; i <= 2; i++)
      for (int j = 1; j <= 2; j++) {
        int h = w.g[i][j];
        if (h && h < k)
          tab[i - 1][j - 1] = lookup(w, i, j);
      }
    for (int i = 1; i <= 2; i++)
      for (int j = 1; j <= 2; j++) {
        const Table *t = tab[i - 1][j - 1];
        if (!t)
          continue;
        int h = w.g[i][j];
        // The first edge into the network, counted in four windows.
        if (h == 1 || h <= b) {
          int d = h == 1 ? 2 : 1;
          for (int x = i - d; x < i + d; x++)
            for (int y = j - d; y < j + d; y++) {
              int price = t->get(x - i, y - j).in;
              if (price == 128)
                continue;
              if (supply(w, i, j, x, y) && outside(w, x, y))
                amount += 128 - price;
            }
        }
        if (t->offsets.empty())
          continue;
        bool link[2][2] = {};
        if (h < k - 1)
          for (int r = 1; r <= 2; r++)
            for (int c = 1; c <= 2; c++)
              link[r - 1][c - 1] = upward(w, i, j, r, c);
        // Arcs out of unlisted zero-price states cannot have a positive drop.
        for (auto [a, d] : t->offsets) {
          int x = i + a, y = j + d;
          if (!outside(w, x, y))
            continue;
          Pair p = t->get(a, d);
          amount += max(0, p.in - p.out);
          if (h == k - 1)
            amount += p.out;
          if (!p.out || h == k - 1)
            continue;
          for (int r = 1; r <= 2; r++)
            for (int c = 1; c <= 2; c++)
              if (link[r - 1][c - 1]) {
                int next = tab[r - 1][c - 1]->get(x - r, y - c).in;
                amount += (r == i || c == j ? 2 : 4) * max(0, p.out - next);
              }
        }
      }
    return weight * amount;
  }
};
#include "border.h"
struct Extra {
  vector<Border> borders;
  vector<Beacon> tables;
  void load() {
    ifstream f("paths.txt");
    int n;
    f >> n;
    assert(f && 0 <= n && n <= 8);
    tables.resize(n);
    for (auto &t : tables) {
      t.build(f);
      cout << "path " << t.k << " slack " << t.b << " weight " << t.weight
           << " contexts " << t.stored.size() << endl;
    }
    f >> n;
    assert(f && n >= 0 && n <= 8);
    borders.resize(n);
    for (auto &t : borders) {
      t.build(f);
      cout << "exterior " << t.test << " weight " << t.weight << " A "
           << t.A.size() << " B " << t.B.size() << endl;
    }
  }
  S eval(const Grid &w, int Y) const {
    S sum = 0;
    for (auto &t : tables)
      sum += t.charge_for(w, Y);
    for (auto &t : borders)
      sum += t.charge_for(w);
    return (sum + (sum > 0 ? 127 : 0)) / 128;
  }
} extras;
