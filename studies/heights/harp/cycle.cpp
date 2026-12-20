// Finiteness, upper recurrence and a matching set of repeatable
// paths. The score counts vertices. Every horizontal or vertical contact is
// mandatory.
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <utility>
#ifdef NDEBUG
#error Enable assertions
#endif
#include <algorithm>
#include <cassert>
#include <unordered_map>
#include <vector>
using namespace std;
using U = uint64_t;
constexpr int MAX = 15, inf = 1 << 24;
int pc(int m) { return __builtin_popcount(m); }
int bit(int m) { return __builtin_ctz(m); }
struct State {
  int m, r;
  U pairs;
  int ends;
};
struct Col {
  int m, r, d;
};

struct Graph {
  int h, n;
  vector<vector<Col>> cols;
  vector<State> states;
  unordered_map<U, int> lookup;
  vector<int> targets, offset;
  vector<int> last;
  // For each open end, record the row of its partner plus one, or zero
  // if its component already contains one of the two final endpoints.
  int intern(int m, int r, U p, int e) {
    U code = 0;
    for (int v = r; v; v &= v - 1)
      code = (code << 4) | ((p >> (4 * bit(v))) & 15);
    U k = m | (U(r) << h) | (code << (2 * h));
    auto [it, a] = lookup.try_emplace(k, states.size());
    if (a)
      states.push_back({m, r, p, e});
    assert(states[it->second].ends == e && states[it->second].pairs == p);
    return it->second;
  }
  // Add one maximal vertical run at a time. Each end can go left,
  // right, or terminate. An isolated cell cannot send both ends the same way.
  void make(int m, int y, int l, int r, int d) {
    if (d > 2 || (l & (l >> 1)) || (r & (r >> 1)))
      return;
    if (y == h) {
      cols[l].push_back({m, r, d});
      return;
    }
    if (!(m >> y & 1))
      return make(m, y + 1, l, r, d);
    int z = y;
    while (m >> (z + 1) & 1)
      z++;
    if (y == z) {
      make(m, y + 1, l | (1 << y), r | (1 << y), d);
      make(m, y + 1, l | (1 << y), r, d + 1);
      make(m, y + 1, l, r | (1 << y), d + 1);
      return;
    }
    for (int a : {0, 1, 2})
      for (int b : {0, 1, 2}) {
        int u = l | (a == 1 ? 1 << y : 0) | (b == 1 ? 1 << z : 0);
        int v = r | (a == 2 ? 1 << y : 0) | (b == 2 ? 1 << z : 0);
        make(m, z + 1, u, v, d + (!a) + (!b));
      }
  }
  void add(int i, const State &s, const Col &c) {
    int m = c.m, r = c.r, l = s.r, e = s.ends + c.d;
    if ((s.m & m) != l || e > 2 || pc(r) < (r ? e : 0) || (!r && e != 2))
      return;
    // Slots for left ends, right ends and up to two new terminal ends.
    int f[2 * MAX + 2];
    for (int k = 0; k < 2 * h + 2; k++)
      f[k] = k;
    auto root = [&](int k) {
      while (f[k] != k)
        k = f[k];
      return k;
    };
    for (int u = l; u; u &= u - 1) {
      int y = bit(u), q = (s.pairs >> (4 * y)) & 15;
      if (q > y + 1)
        f[y] = q - 1;
    }
    int used = 0;
    for (int u = m; u;) {
      int y = bit(u);
      int z = y + bit(~(u >> y)) - 1;
      u &= ~((2 << z) - (1 << y));
      int a = (l >> y & 1)             ? y
              : y != z && (r >> y & 1) ? y + h
                                       : 2 * h + used++;
      int b = (r >> z & 1)             ? z + h
              : y != z && (l >> z & 1) ? z
                                       : 2 * h + used++;
      a = root(a);
      b = root(b);
      if (a == b)
        return;
      f[a] = b;
    }
    assert(used == c.d);
    if (!r) {
      if (pc(m) > pc(last[i]))
        last[i] = m;
      return;
    }
    int pending[2 * MAX + 2] = {};
    U p = 0;
    int open = 0;
    for (int u = r; u; u &= u - 1) {
      int y = bit(u), z = root(y + h);
      int a = pending[z];
      if (a) {
        p |= U(a) << (4 * y);
        p |= U(y + 1) << (4 * (a - 1));
        open--;
      } else {
        pending[z] = y + 1;
        open++;
      }
    }
    // Both final endpoints would already be in one closed component
    // if an endpoint no longer had a representative on the right.
    if (open != e)
      return;
    int j = intern(m, r, p, e);
    targets.push_back(j);
  }
  Graph(int h) : h(h), cols(1 << h) {
    for (int m = 1; m < (1 << h); m++)
      make(m, 0, 0, 0, 0);
    intern(0, 0, 0, 0);
    offset.push_back(0);
    for (int i = 0; i < (int)states.size(); i++) {
      auto s = states[i];
      last.push_back(0);
      for (auto c : cols[s.r])
        add(i, s, c);
      offset.push_back(targets.size());
    }
    n = states.size();
    last[0] = (1 << h) - 1; // A single full column, even when h=1.
    lookup.clear();
    cols.clear();
  }
  // Search for the first block of p consecutive lengths with both certificates.
  void run(int period, int gain) {
    vector<vector<int>> hold(period);
    vector<int> cur(n, -inf), weight(n), ans{0};
    cur[0] = 0;
    for (int i = 0; i < n; i++)
      weight[i] = pc(states[i].m);
    vector<vector<int>> trace(1);
    int ready = -1, streak = 0;
    for (int k = 0; k < 180; k++) {
      // k nonfinal columns, followed by exactly one closing column.
      int best = 0, j = -1;
      vector<int> v(n, -inf), pre(n, -1);
      for (int i = 0; i < n; i++)
        if (cur[i] >= 0) {
          if (last[i] && cur[i] + pc(last[i]) > best) {
            best = cur[i] + pc(last[i]);
            j = i;
          }
          for (int t = offset[i]; t < offset[i + 1]; t++) {
            int z = targets[t], score = cur[i] + weight[z];
            if (v[z] < score) {
              v[z] = score;
              pre[z] = i;
            }
          }
        }
      assert(j >= 0 && best > ans.back());
      ans.push_back(best);
      trace.push_back(std::move(pre));
      // In a reachable state the old value must be finite and within gain.
      auto &old = hold[k % period];
      if (ready < 0 && !old.empty()) {
        bool ok = true;
        for (int i = 0; i < n; i++)
          if (cur[i] >= 0 && (old[i] < 0 || cur[i] > old[i] + gain))
            ok = false;
        if (ok)
          ready = k;
      }
      vector<int> path(k + 1);
      int close = last[j];
      for (int i = k; i >= 1; i--) {
        path[i] = j;
        j = trace[i][j];
      }
      assert(j == 0);
      int score = 0, cut = 0;
      for (int i = 1; i <= k; i++) {
        score += weight[path[i]];
        if (i > period)
          score -= weight[path[i - period]];
        if (i > period && path[i] == path[i - period] && score == gain)
          cut = i - period;
      }
      cout << h << " " << k + 1 << " " << best << " " << cut;
      for (int i = 1; i <= k; i++)
        cout << " " << states[path[i]].m;
      cout << " " << close << '\n';
      streak = (ready >= 0 && cut) ? streak + 1 : 0;
      if (streak == period) {
        cout << "end " << h << " " << n << " " << targets.size() << " " << ready
             << " " << period << " " << gain << " " << k + 2 - period << endl;
        return;
      }
      old.swap(cur);
      cur.swap(v);
    }
    assert(false);
  }
};
int main(int argc, char **argv) {
  assert(argc <= 2);
  int cap = argc < 2 ? MAX : atoi(argv[1]);
  assert(1 <= cap && cap <= MAX);
  // The program checks both the proposed period and increment.
  int periods[] = {0, 1, 4, 4, 6, 14, 8, 6, 16, 8, 18, 8, 6, 6, 6, 6};
  int gains[] = {0, 1, 6, 8, 16, 44, 30, 26, 78, 44, 110, 54, 44, 48, 52, 56};
  for (int h = 1; h <= cap; h++) {
    Graph g(h);
    g.run(periods[h], gains[h]);
  }
}
