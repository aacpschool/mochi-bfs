#include "beams.h"
#include "marks.h"
#include <fstream>
#include <limits>
#ifdef NDEBUG
#error This checker requires assertions
#endif

// At levels >= 8 use four bits per digit. Every distinct strip gets
// its ordinal at its first occurrence, in the order of traversal.
struct Stage {
  vector<int> ids;
  vector<U> keys;
  vector<int> priority;
  vector<S> fee;
  S total = 0, prioritized = 0, ordinary = 0;
  void read(ifstream &f, int level, S unit) {
    int n = 0;
    f >> n;
    assert(f && f.get() == '\n' && n > 0 && n <= 20000000);
    priority.resize(n);
    if (level == K)
      fee.resize(n);
    if (level > 7) {
      int m = 1;
      while (m < 2 * n)
        m *= 2;
      ids.resize(m);
      keys.reserve(n);
      keys.push_back(0);
    }
    for (int i = 1; i < n; i++) {
      int v = f.get();
      assert(v >= 0);
      if (v >= 128)
        v -= 256;
      if (abs(v) <= 116) {
        if (level == K)
          fee[i] = v * unit;
        else
          assert(!v);
      } else if (v == -128) {
        assert(level == K);
        S a = 0;
        for (int j = 0; j < 4; j++) {
          int byte = f.get();
          assert(byte >= 0);
          a += S(byte) << (8 * j);
        }
        if (a >= (S(1) << 31))
          a -= S(1) << 32;
        fee[i] = a;
      } else {
        assert(abs(v) <= 126);
        priority[i] = (v > 0 ? 1 : -1) * (abs(v) - 116);
      }
    }
  }
  int index(U code) {
    U t = (code ^ (code >> 27)) * 0x9e3779b97f4a7c15ULL;
    size_t i = (t ^ (t >> 32)) & (ids.size() - 1);
    while (ids[i]) {
      if (keys[ids[i]] == code)
        return ids[i];
      i = (i + 1) & (ids.size() - 1);
    }
    assert(keys.size() < priority.size());
    int pos = keys.size();
    keys.push_back(code);
    return ids[i] = pos;
  }
  int strip(const Grid &g, int offset, bool transposed) {
    U x[3] = {}, y[3] = {};
    for (int i = 0; i < 3; i++)
      for (int j = 0; j < 4; j++) {
        U c = transposed ? g.g[j][offset + i] : g.g[offset + i][j];
        x[i] |= c << (4 * j);
        y[i] |= c << (4 * (3 - j));
      }
    U a = min(x[0] + (x[1] << 16) + (x[2] << 32),
              y[0] + (y[1] << 16) + (y[2] << 32));
    U b = min(x[2] + (x[1] << 16) + (x[0] << 32),
              y[2] + (y[1] << 16) + (y[0] << 32));
    return a == b ? 0 : a < b ? index(a) : -index(b);
  }
  bool regular(const int *id) {
    int positive = 11, negative = 11;
    for (int t = 0; t < 4; t++) {
      int k = id[t];
      int v = (k < 0 ? -1 : 1) * priority.at(abs(k));
      if (v > 0)
        positive = min(positive, v);
      if (v < 0)
        negative = min(negative, -v);
    }
    if (positive < 11 || negative < 11) {
      assert(positive < negative);
      prioritized++;
      return false;
    }
    ordinary++;
    return true;
  }
};
struct Check {
  S scale, unit, Ulimit;
  Stage stages[K + 1];
  S worst = std::numeric_limits<S>::min(), corners = 0, near = 0;
  void read(size_t n) {
    ifstream f("strip.bin", ios::binary);
    f >> scale >> unit >> Ulimit;
    assert(scale == 1000000000 && unit > 0 && unit <= scale);
    assert(Ulimit >= 0 && Ulimit <= scale);
    for (S &t : weights) {
      f >> t;
      assert(t >= 0 && t <= scale);
    }
    init_tables();
    extras.load();
    compass.load();
    mixed.load();
    assert(f && f.get() == '\n');
    for (int k = 7; k <= K; k++)
      stages[k].read(f, k, unit);
    assert(stages[7].priority.size() == n);
    distances.load(stages[K].fee);
    assert(f.get() == EOF);
  }
  void visit(int k, const Grid &g, const int *id) {
    Stage &s = stages[k];
    if (!s.regular(id))
      return;
    if (k < K) {
      extend(k + 1, g);
      return;
    }

    int C = (g.occupied & inside) != 0, T = g.target();
    assert(C + T <= 1);
    corners += T;
    near += C;
    S cost = T * scale + charge(g, C + T) + extras.eval(g, C + T);
    cost += distances.peak(cost, g, id, s.keys, s.fee);
    worst = max(worst, cost);
    assert(cost <= Ulimit);
  }
  void extend(int k, const Grid &base) {
    auto &s = stages[k];
    Grid g = base;
    int high = base.high;
    for (int u = high;; u = (u - 1) & high) {
      s.total++;
      if (g.escapes(u, g.occupied)) {
        g.high = u;
        for (int v = high; v; v &= v - 1) {
          int p = __builtin_ctz(v);
          g.g[p / 4][p % 4] = k - 1 + ((u >> p) & 1);
        }
        bool valid = true;
        if (high)
          for (int i = 0; i < 4 && valid; i++)
            for (int j = 0; j < 4; j++) {
              int h = g.g[i][j];
              if (h >= k - 2 && (!g.incident(i, j, 4, k) ||
                                 (h == k - 1 && !g.lower(i, j, k - 1)))) {
                valid = false;
                break;
              }
            }
        if (valid) {
          int id[] = {s.strip(g, 0, false), -s.strip(g, 1, false),
                      s.strip(g, 0, true), -s.strip(g, 1, true)};
          visit(k, g, id);
        }
      }
      if (!u)
        break;
    }
  }
};
#include "corners.h"
int main() {
  Catalogue c;
  c.build();
  Check test;
  test.read(c.keys.size());
  c.enumerate([&](const Grid &g, int *id) { test.visit(7, g, id); });
  cout << "scale " << test.scale << endl;
  for (int i = 0; i < features; i++)
    if (weights[i])
      cout << "level " << i / stride + 1 << " term " << i % stride << " weight "
           << weights[i] << endl;
  for (int k = 7; k <= K; k++) {
    auto &s = test.stages[k];
    if (k > 7) {
      assert(s.keys.size() == s.priority.size());
      cout << "expanded " << k << " trials " << s.total << " prices "
           << s.keys.size() - 1 << endl;
    }
    cout << "stage " << k << " priority " << s.prioritized << " ordinary "
         << s.ordinary << endl;
  }
  cout << "admissible distances " << distances.count << endl;
  cout << "terminal " << test.corners << " adjacent " << test.near << endl;

  cout << "small cap " << test.Ulimit << " reached " << test.worst << endl;
  // No further small windows are needed from these indices.
  for (Stage &s : test.stages)
    s = Stage();
  c = Catalogue();
  distances.price.clear();
  distances.price.shrink_to_fit();
  distances.slot.clear();
  distances.slot.shrink_to_fit();
  patchwork::finish(test.worst);
}
