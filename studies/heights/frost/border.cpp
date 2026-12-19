// Perimeter certificate for any number of paths and three-way junctions.
// Based on snake. Count all odd-degree vertices, with no cap per column.
#include <algorithm>
#include <array>
#include <cassert>
#include <iostream>
#include <iterator>
#include <map>
#include <numeric>
#include <set>
#include <utility>
#include <vector>
#ifdef NDEBUG
#error Leave the integer checks enabled.
#endif

namespace {
using namespace std;
constexpr int INF = 1 << 20;
inline int pc(int m) { return __builtin_popcount(m); }
inline bool square(int m) { return m & (m >> 1); }

struct Column {
  int m, l, r;
  int south; // edge to the unprocessed interior at the last row
  int odd;   // vertices of degree one or three
};

struct Arc {
  int i, j, k;
  int empty; // edges with both endpoints blank across this cut
};

struct Graph {
  int h, mask;
  vector<Column> cols;
  vector<pair<int, int>> states;
  vector<int> id;
  vector<Arc> edges;
  vector<vector<int>> from;
  vector<int> starts;
  int lookup(int m, int r) const { return id[m | (r << h)]; }

  void fillColumn(int m, int y, int l, int r, int odd) {
    if (square(l) || square(r))
      return;
    if (y == h) {
      cols.push_back({m, l, r, 0, odd});
      return;
    }
    int cell = 1 << y;
    if (!(m & cell)) {
      fillColumn(m, y + 1, l, r, odd);
      return;
    }
    int vertical = pc(m & ((cell >> 1) | (cell << 1)));
    for (int a : {0, 1})
      for (int b : {0, 1}) {
        int left = l | (a << y), right = r | (b << y);
        if (square(left) || square(right))
          continue;
        int deg = vertical + a + b;
        if (1 <= deg && deg <= 3)
          fillColumn(m, y + 1, left, right, odd + (deg & 1));
        if (y == h - 1 && deg <= 2)
          cols.push_back({m, left, right, 1, odd + ((deg + 1) & 1)});
      }
  }

  explicit Graph(int rows) : h(rows), mask((1 << h) - 1), id(1 << (2 * h), -1) {
    for (int m = 0; m <= mask; m++)
      fillColumn(m, 0, 0, 0, 0);
    for (auto c : cols) {
      int &i = id[c.m | (c.r << h)];
      if (i < 0) {
        i = states.size();
        states.emplace_back(c.m, c.r);
      }
    }
    from.resize(states.size());
    for (int k = 0; k < int(cols.size()); k++) {
      auto c = cols[k];
      int j = lookup(c.m, c.r);
      int blank = mask ^ c.m;
      if (!c.l)
        starts.push_back(k);
      for (int u = blank;; u = (u - 1) & blank) {
        int i = lookup(u | c.l, c.l);
        if (i >= 0) {
          from[i].push_back(edges.size());
          edges.push_back({i, j, k, pc(blank ^ u)});
        }
        if (!u)
          break;
      }
    }
  }
  int n() const { return states.size(); }
  int price(int k) const {
    int z = mask ^ cols[k].m;
    return 4 * (pc(z & (z >> 1)) + (z & 1)) - 6 + 14 * cols[k].odd;
  }
  int cost(Arc a) const { return price(a.k) + 4 * a.empty; }
};

using V = vector<int>;

// Find a potential and prove that two ends can be charged independently.
V potential(const Graph &g) {
  V f(g.n(), INF);
  f[g.lookup(108, 36)] = 8;
  for (int pass = 0; pass < g.n(); pass++) {
    bool changed = false;
    for (auto a : g.edges)
      if (f[a.i] + g.cost(a) < f[a.j]) {
        f[a.j] = f[a.i] + g.cost(a);
        changed = true;
      }
    if (!changed)
      break;
  }
  for (int v : f)
    assert(-100 <= v && v <= 100 && v % 2 == 0);
  for (auto a : g.edges)
    assert(f[a.j] <= f[a.i] + g.cost(a));
  V v(g.n(), INF);
  for (int k = 0; k < int(g.cols.size()); k++) {
    auto c = g.cols[k];
    int i = g.lookup(c.m, c.l), j = g.lookup(c.m, c.r);
    v[j] = min(v[j], g.price(k) - f[i]);
  }
  for (int width = 2; width <= 17; width++) {
    V u(g.n(), INF);
    for (auto a : g.edges)
      u[a.j] = min(u[a.j], v[a.i] + g.cost(a));
    v.swap(u);
  }
  for (int i = 0; i < g.n(); i++)
    assert(f[i] <= v[i]);
  cout << "strip " << g.cols.size() << " columns " << g.n() << " states "
       << g.edges.size() << " arcs   length 17 OK" << endl;
  return f;
}

// A corner receives the two incident end potentials plus the two seam costs.
void corner(const Graph &g, const V &f) {
  V cap(1 << 16, INF);
  for (int i = 0; i < g.n(); i++) {
    auto [m, r] = g.states[i];
    int blank = m ^ 255;
    for (int u = blank;; u = (u - 1) & blank) {
      int k = u | r | (r << 8);
      cap[k] = min(cap[k], f[i] + 4 * pc(blank ^ u));
      if (!u)
        break;
    }
  }
  // Map the growing bottom interface to a vector indexed by the east interface.
  map<int, V> cur;
  cur[0] = V(g.n() + 1, INF);
  cur[0][g.n()] = 0;

  int answer = INF;
  for (int x = 0; x < 8; x++) {
    map<int, V> nxt;
    for (auto &item : cur) {
      int z = item.first;
      auto &row = item.second;
      array<int *, 3> fast{};
      for (int i = 0; i <= g.n(); i++)
        if (row[i] < INF) {
          auto add = [&](int j, int k, int seam) {
            auto c = g.cols[k];
            int m = c.m >> 7;
            int p = z | (m << x) | (c.south << (8 + x));
            if (square(p >> 8))
              return;
            int val = row[i] + g.price(k) - 6 + 4 * seam;
            if (x == 7) {
              answer = min(answer, val + cap[c.m | (c.r << 8)] + cap[p]);
            } else {
              int *&out = fast[m + c.south];
              if (!out)
                out = nxt.try_emplace(p, g.n() + 1, INF).first->second.data();
              out[j] = min(out[j], val);
            }
          };
          if (i == g.n()) {
            for (int k : g.starts) {
              auto c = g.cols[k];
              add(g.lookup(c.m, c.r), k, 8 - pc(c.m));
            }
          } else {
            for (int e : g.from[i]) {
              auto a = g.edges[e];
              add(a.j, a.k, a.empty);
            }
          }
        }
    }
    cur.swap(nxt);
  }
  assert(answer == -36);
  cout << "8 x 8 corner minimum " << answer << "   Delta <= 36 + 3e + 4b - u"
       << endl;
}
} // namespace

int main() {
  Graph g(8);
  V f = potential(g);
  corner(g, f);
}
