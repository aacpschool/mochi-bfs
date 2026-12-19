// Two-colour transfer, based on hem/bounds.cpp. C++17.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <numeric>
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
  int i, j, code;
};
struct Graph {
  int s;
  int parity;
  vector<Column> columns;
  vector<Edge> arcs;
  vector<int> east;
  unordered_map<U, int> ids;

  Graph(int h, int ordinaryParity) : s(h), parity(1 - ordinaryParity) {}
  void generate(int m, int y, int l, int r, int t) {
    if (square(l) || square(r))
      return;
    if (y == s) {
      if (!(pop(t & l) % 2))
        return;
      if (pop(l) % 2 != parity)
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
    for (int c = 0; c <= 1; c++) {
      int color = t | (c ? (2 * b - a) : 0);
      if (y == z) {
        generate(m, z + 1, l | a, r | a, color);

      } else {
        for (bool west : {false, true}) {
          int x = l | (west ? a : 0), u = r | (west ? 0 : a);
          generate(m, z + 1, x | b, u, color);
          generate(m, z + 1, x, u | b, color);
        }
      }
    }
  }
  U key(int m, int r, int t) const {
    return m | (U(r) << s) | (U(r & t) << (2 * s));
  }
  // High nibble = ordinary cells. Low nibble = red cells.
  int counts(Column c) const { return 16 * (pop(c.m) - pop(c.t)) + pop(c.t); }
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
          arcs.push_back({it->second, j, counts(c)});
        if (!u)
          break;
      }
    }
  }
  // Each new run joins its two horizontal ends. The nibble
  // for row y stores its earlier partner + 1, or zero if none.
  long long splice(U p, int l, int m, int r) const {
    array<int, 30> f;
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
    array<int, 30> first{};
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
        arcs.push_back({i, it->second, e.code});
      }
    }
    return states.size();
  }

  void verify(int cases) {
    basic();
    int n = matchings();
    cout << s << " " << 1 - parity << " " << n << " " << arcs.size();
    for (int caseId = 0; caseId < cases; caseId++) {
      int scale, rate, budget;
      cin >> scale >> rate >> budget;
      assert(cin && scale > 0 && budget > 0);
      int fee[256];
      for (int k = 0; k < 256; k++)
        fee[k] = scale * (k >> 4) + rate * (k & 15) - budget;
      vector<long long> pi(n);
      for (int pass = 0; pass < n; pass++) {
        bool changed = false;
        for (auto e : arcs)
          if (pi[e.j] < pi[e.i] + fee[e.code]) {
            pi[e.j] = pi[e.i] + fee[e.code];
            changed = true;
          }
        if (!changed)
          break;
      }
      for (auto e : arcs)
        assert(pi[e.j] - pi[e.i] >= fee[e.code]);
      cout << " " << *max_element(pi.begin(), pi.end());
    }
    cout << endl;
  }
};
int main() {
  int m;
  cin >> m;
  assert(cin && m > 0);
  long long checked = 0;
  for (int i = 0; i < m; i++) {
    int h, p, cases;
    cin >> h >> p >> cases;
    assert(cin && 5 <= h && h <= 13 && 0 <= p && p <= 1 && cases >= 1);
    Graph graph(h, p);
    graph.verify(cases);
    checked += graph.arcs.size() * cases;
  }
  cout << "Checked " << checked << " integer inequalities." << endl;
}
