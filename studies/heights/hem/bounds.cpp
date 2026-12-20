// Integer potential certificates for the four cases in the text. C++17.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <unordered_map>
#include <utility>
#include <vector>
using namespace std;
#ifdef NDEBUG
#error Please keep the checks enabled.
#endif

using U = uint64_t;
int pop(int m) { return __builtin_popcount(m); }
bool square(int m) { return (m & (m >> 1)) != 0; }
struct Column {
  int m, l, r, t;
}; // occupied, west, east, distinguished cells
struct Edge {
  int i, j, gain;
};
struct Graph {
  int s;
  bool half, paint, pairs;
  int parity;
  vector<Column> columns;
  vector<Edge> arcs;
  vector<int> east;
  unordered_map<U, int> ids;

  Graph(int s, bool half = false, bool paint = false, int parity = -1)
      : s(s), half(half), paint(paint), pairs(paint && s == 10),
        parity(parity) {}
  // The final occupied run in a half strip is allowed one edge going south.
  void generate(int m, int y, int l, int r, int t) {
    if (square(l) || square(r))
      return;
    if (y == s) {
      if (paint && !(pop(t & l) % 2))
        return;
      if (parity >= 0 && pop(l) % 2 != parity)
        return;
      columns.push_back({m, l, r, t});
      return;
    }
    if (!((m >> y) & 1)) {
      generate(m, y + 1, l, r, t);
      return;
    }
    int z = y;
    while (z + 1 < s && ((m >> (z + 1)) & 1))
      z++;
    int a = 1 << y, b = 1 << z;
    for (int c = 0; c <= int(paint); c++) {
      int color = t | (c ? (2 * b - a) : 0);
      if (y == z) {
        generate(m, z + 1, l | a, r | a, color);
        if (half && z == s - 1) {
          generate(m, z + 1, l | a, r, color);
          generate(m, z + 1, l, r | a, color);
        }
      } else {
        for (bool west : {false, true}) {
          int x = l | (west ? a : 0), u = r | (west ? 0 : a);
          generate(m, z + 1, x | b, u, color);
          generate(m, z + 1, x, u | b, color);
          if (half && z == s - 1)
            generate(m, z + 1, x, u, color);
        }
      }
    }
  }
  U key(int m, int r, int t) const {
    return m | (U(r) << s) | (U(r & t) << (2 * s));
  }
  // Return the excess over the proposed allowance, scaled to integers.
  int gain(Column c, int prev) const {
    if (half) {
      int empty = ((1 << s) - 1) ^ c.m;
      int charge = (empty & 1) + pop(empty & (empty >> 1)) + pop(empty & ~prev);
      return 3 - 2 * charge;
    }
    if (!paint)
      return 3 * pop(c.m) - (2 * s - 2);
    if (s == 10)
      return 58 * pop(c.m) - (parity ? 30 : 28) * pop(c.t) - 313;
    return 6 * pop(c.m) - 3 * pop(c.t) - 4 * (s - 2);
  }
  void basic() {
    int all = (1 << s) - 1;
    for (int m = 0; m <= all; m++)
      generate(m, 0, 0, 0, 0);
    for (auto c : columns) {
      if (ids.emplace(key(c.m, c.r, c.t), east.size()).second)
        east.push_back(c.r);
    }
    for (auto c : columns) {
      int j = ids.at(key(c.m, c.r, c.t));
      int blanks = all ^ c.m;
      for (int u = blanks;; u = (u - 1) & blanks) {
        int prev = c.l | u;
        auto it = ids.find(key(prev, c.l, c.t));
        if (it != ids.end())
          arcs.push_back({it->second, j, gain(c, prev)});
        if (!u)
          break;
      }
    }
  }
  // Only s=10. Each new run joins its two horizontal ends. The nibble
  // for row y stores its earlier partner + 1, or zero if none.
  long long splice(U p, int l, int m, int r) const {
    array<int, 20> f;
    for (int k = 0; k < 2 * s; k++)
      f[k] = k;
    auto root = [&](int x) {
      while (f[x] != x)
        x = f[x];
      return x;
    };
    for (int y = 0; y < s; y++) {
      int v = (p >> (4 * y)) & 15;
      if (v) {
        assert((l >> y) & 1);
        f[y] = v - 1;
      }
    }
    for (int y = 0; y < s; y++)
      if ((m >> y) & 1) {
        int z = y;
        while ((m >> (z + 1)) & 1)
          z++;
        int a = root((l >> y) & 1 ? y : y + s);
        int b = root(y != z && ((l >> z) & 1) ? z : z + s);
        if (a == b)
          return -1;
        f[a] = b;
        y = z;
      }
    array<int, 20> first{};
    U q = 0;
    for (int y = 0; y < s; y++)
      if ((r >> y) & 1) {
        int &v = first[root(y + s)];
        if (v)
          q |= U(v) << (4 * y);
        else
          v = y + 1;
      }
    return q;
  }
  int matchings() {
    int n = east.size();
    vector<vector<Edge>> from(n);
    for (auto e : arcs)
      from[e.i].push_back(e);
    arcs.clear();
    vector<int> occupied(n);
    for (auto [k, i] : ids)
      occupied[i] = int(k & ((1 << s) - 1));
    vector<unordered_map<U, int>> seen(n);
    vector<pair<int, U>> states;
    for (int i = 0; i < n; i++) {
      seen[i][0] = i;
      states.emplace_back(i, 0);
    }
    for (int i = 0; i < int(states.size()); i++) {
      auto [v, p] = states[i];
      for (auto e : from[v]) {
        int w = e.j;
        auto q = splice(p, east[v], occupied[w], east[w]);
        if (q < 0)
          continue;
        auto [it, added] = seen[w].emplace(q, states.size());
        if (added)
          states.emplace_back(w, q);
        arcs.push_back({i, it->second, e.gain});
      }
    }
    return states.size();
  }
  long long verify() {
    basic();
    int n = pairs ? matchings() : int(east.size());
    vector<long long> pi(n);
    for (int round = 0; round < n; round++) {
      bool changed = false;
      for (auto e : arcs) {
        if (pi[e.j] < pi[e.i] + e.gain) {
          pi[e.j] = pi[e.i] + e.gain;
          changed = true;
        }
      }
      if (!changed)
        break;
    }
    for (auto e : arcs)
      assert(pi[e.j] - pi[e.i] >= e.gain);
    cout << (half    ? "edge"
             : paint ? "fork"
                     : "path")
         << " " << s << " " << parity << " " << n << " " << arcs.size() << " "
         << *max_element(pi.begin(), pi.end()) << endl;
    return arcs.size();
  }
};

int main() {
  cout << "case rows parity vertices inequalities max_pi" << endl;
  long long n = Graph(8, true).verify();
  for (int s = 12; s <= 15; s++)
    n += Graph(s).verify();
  for (int p : {0, 1})
    n += Graph(10, false, true, p).verify();
  for (int s = 11; s <= 13; s++)
    n += Graph(s, false, true).verify();
  cout << "Verified " << n << " integer inequalities." << endl;
}
