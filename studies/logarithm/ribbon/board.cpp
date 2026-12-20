#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <vector>
#ifdef NDEBUG
#error Enable assertions to check the boundary search.
#endif
using namespace std;
using U = uint64_t;
U one(U t) { return t & (-t); }
int count(U t) { return __builtin_popcountll(t); }
struct Board {
  int n, N, best = 0, cost;
  bool interior;
  long long calls = 0, options = 0, roads = 0, full = 0;
  U all, left = 0, right = 0, in = 0, white = 0, copy = 0, saved = 0;
  vector<U> layers, result;
  Board(int n, bool required)
      : n(n), N(n * n), cost(N), interior(required), all(~U(0) >> (64 - N)),
        layers(N + 2) {
    for (int i = 0; i < N; i++) {
      U a = U(1) << i;
      if (i % n == 0)
        left |= a;
      if (i % n == n - 1)
        right |= a;
      if ((i / n + i % n) % 2 == 0)
        white |= a;
    }
    in = all &
         ~(left | right | (all >> (N - n)) | ((all >> (N - n)) << (N - n)));
  }
  U near(U t) const {
    return ((t & ~left) >> 1 | (t & ~right) << 1 | t >> n | t << n) & all;
  }
  U reach(U t) const {
    U u = t & ~in;
    for (;;) {
      U v = u | (near(u) & t);
      if (v == u)
        return u;
      u = v;
    }
  }
  // Locations with at least two neighbors in t (used only inside all).
  U two(U t) const {
    U a = (t & ~left) >> 1, b = (t & ~right) << 1, c = t >> n, d = t << n;
    return (a & b) | (c & d) | ((a | b) & (c | d));
  }
  // An interior road cell needs two neighbors. Each component must
  // reach the frame. Peel to a superset of all possible roads.
  U strip(U t) const {
    for (;;) {
      U u = t & (~in | two(t));
      if (u == t)
        return reach(u);
      t = u;
    }
  }
  // Bound cost * targets + best * road cells. Each possible target
  // pays its own lost road cell and a share 1/d of each lost neighbor,
  // where d is the number of undecided neighboring target positions.
  bool potential(U z, U opt) const {
    U u = strip(all & ~(z | near(z)));
    if (interior && !(u & in))
      return false;
    U c = u & near(opt);
    U a = (opt & ~left) >> 1, b = (opt & ~right) << 1, d = opt >> n,
      e = opt << n;
    U high2 = two(opt), high3 = ((a & b) & (d | e)) | ((d & e) & (a | b)),
      high4 = a & b & d & e;
    int total = 12 * (cost * count(z) + best * count(u));
    for (U t = opt; t; t -= one(t)) {
      U p = one(t), f = near(p) & c;
      int tax = 12 * ((p & u) != 0) + 12 * count(f) - 6 * count(f & high2) -
                2 * count(f & high3) - count(f & high4);
      total += max(0, 12 * cost - best * tax);
    }
    return total > 12 * best * N;
  }
  bool improves(int n0, U u) const {
    return (!interior || (u & in)) && n0 * cost > (N - count(u)) * best;
  }
  // Branch on the first deletion from a forbidden star or cycle.
  void path(int depth, U marked, U u, int n0) {
    ++roads;
    u = strip(u);
    if (!improves(n0, u) || (marked & ~u))
      return;
    // Reject degree >=3
    U a = (u & ~left) >> 1, b = (u & ~right) << 1, c = u >> n, d = u << n;
    U bad = u & (((a & b) & (c | d)) | ((c & d) & (a | b)));
    if (!bad) {
      // degree <=2 and all interior sites have degree 2; find a potential
      // cycle.
      for (U x = u; x;) {
        U comp = one(x);
        for (;;) {
          U step = comp | (near(comp) & u);
          if (step == comp)
            break;
          comp = step;
        }
        if ((comp & ~two(comp)) == 0) {
          bad = comp;
          break;
        }
        x ^= comp;
      }
      if (!bad) {
        assert(n0 > 0);
        best = n0;
        cost = N - count(u);
        copy = layers[0];
        saved = u;
        result.assign(layers.begin(), layers.begin() + depth + 1);
        return;
      }
    } else {
      U q = one(bad);
      bad = q | (near(q) & u);
    }
    for (U t = bad & ~marked; t; t -= one(t)) {
      U p = one(t);
      path(depth, marked, u ^ p, n0);
      marked |= p;
      if (!improves(n0, u ^ p))
        return;
    }
  }
  // Include a parent for each internal level-d cell. As in study 012,
  // a cell in its neighborhood cannot be used above level d+1.
  void up(int depth, U x, U free, int n0) {
    ++options;
    layers[depth] = x;
    U need = x & in;
    U rest = free & ~near(x);
    if (!improves(n0, rest))
      return;
    if (!need) {
      path(depth, 0, rest, n0);
      return;
    }
    U avail = free & near(need);
    if (need & ~near(avail))
      return;
    rest = reach(rest);
    if (!improves(n0, rest))
      return;
    avail &= ~in | near(rest);
    auto rec = [&](auto &&self, U remaining, U take, U list) -> void {
      if (!remaining) {
        up(depth + 1, take, rest, n0);
        return;
      }
      U candidates = 0;
      int least = 5;
      for (U t = remaining; t; t -= one(t)) {
        U opts = near(one(t)) & list;
        if (count(opts) < least) {
          least = count(opts);
          candidates = opts;
        }
        if (!least)
          return;
      }
      for (U t = candidates; t; t -= one(t)) {
        U b = one(t);
        list ^= b;
        self(self, remaining & ~near(b), take | b, list);
      }
    };
    rec(rec, need, 0, avail);
  }
  void visit(U z, U opt) {
    ++calls;
    if (!opt) {
      if (z && improves(count(z), all & ~(z | near(z)))) {
        ++full;
        up(0, z, all ^ z, count(z));
      }
      return;
    }
    if (!potential(z, opt))
      return;
    U p = one(opt);
    visit(z | p, opt ^ p);
    visit(z, opt ^ p);
  }
  void start() {
    visit(0, white);
    if (n % 2)
      visit(0, all ^ white);
    assert(copy && cost > 0);
    cout << n << " " << interior << " " << best << " " << cost << " " << calls
         << " " << full << " " << options << " " << roads << "\n";
    if (copy) {
      for (int i = 0; i < N; i++) {
        U p = U(1) << i;
        int val = (saved & p) ? -2 : -1;
        for (int v = 0; v < int(result.size()); v++)
          if (result[v] & p)
            val = v;
        cout << val << (i % n == n - 1 ? '\n' : ' ');
      }
    }
  }
};
int main() {
  for (int i = 3; i <= 8; ++i) {
    Board(i, false).start();
    Board(i, true).start();
  }
}
