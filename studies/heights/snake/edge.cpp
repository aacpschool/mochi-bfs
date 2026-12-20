// Certificates for the perimeter, the two periodic strip graphs and the
// table of reference corner sizes. C++17. No external data or solver.
#include "strip.h"
using namespace strip;

using V = vector<int>;
const V STANDARD{108, 182, 219, 109, 183, 216};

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
V corner(const Graph &g, const V &f) {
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
  V side(g.n(), INF);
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
              side[j] = min(side[j], val + cap[p] + 36);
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
  cout << "8 x 8 corner minimum " << answer << "   rectangular excess <= 42"
       << endl;
  // Leave the east interface open, including the bottom potential and
  // the 36 credit. Charge its seam to the first column of a side.
  V h(g.n(), INF);
  for (auto a : g.edges) {
    auto c = g.cols[a.k];
    int j = g.lookup(c.m, c.l);
    assert(j >= 0);
    h[j] = min(h[j], side[a.i] + 4 * a.empty);
  }
  for (int i = 0; i < g.n(); i++)
    assert(h[i] + f[i] >= 0);
  return h;
}

// The phase q advances by dir at the next column. Positions q+y == 0
// (mod 3) in rows 7 and 8 are blank.
set<int> periodic(const Graph &g, const V &f, int dir) {
  using Link = pair<int, int>;
  set<Link> edges;
  for (auto a : g.edges) {
    auto c = g.cols[a.k];
    if (c.ends || f[a.j] != f[a.i] + g.cost(a))
      continue;
    for (int q = 0; q < 3; q++) {
      int u = (q + 7) % 3 != 0, b = (q + 8) % 3 != 0;
      if (c.m >> 7 == u && c.south == u * b)
        edges.emplace(3 * a.i + (q - dir + 3) % 3, 3 * a.j + q);
    }
  }
  int rounds = 0;
  set<int> survivors;
  for (;;) {
    set<int> out, in;
    for (auto [i, j] : edges) {
      out.insert(i);
      in.insert(j);
    }
    set<Link> keep;
    for (auto [i, j] : edges)
      if (in.count(i) && out.count(j))
        keep.emplace(i, j);
    if (keep == edges)
      break;
    survivors.clear();
    set_intersection(in.begin(), in.end(), out.begin(), out.end(),
                     inserter(survivors, survivors.begin()));
    edges.swap(keep);
    rounds++;
  }
  assert(rounds <= 7);
  set<int> verts;
  for (auto [i, j] : edges) {
    verts.insert(i);
    verts.insert(j);
  }
  assert(verts == survivors);
  for (int start : verts) {
    set<int> seen{start};
    for (size_t step = 0; step < verts.size(); step++)
      for (auto [i, j] : edges)
        if (seen.count(i))
          seen.insert(j);
    assert(seen == verts);
  }
  V loop;
  for (int x = 0; x < 6; x++) {
    int k = (dir * x + 6) % 6;
    int m = STANDARD[k], n = STANDARD[(k + dir + 6) % 6];
    int q = (k + 2) % 3, r = m & n;
    int i = g.lookup(m, r), j = g.lookup(n, r);
    assert(i >= 0 && j >= 0);
    assert(f[i] + f[j] + 4 * pc(255 ^ (m | n)) == 0);
    loop.push_back(3 * i + q);
  }
  for (int i = 0; i < 6; i++)
    assert(edges.count({loop[i], loop[(i + 1) % 6]}));
  cout << "periodic " << dir << "   " << rounds << " pruning rounds   "
       << verts.size() << " vertices   " << edges.size() << " arcs" << endl;
  assert(verts.size() == 23 && edges.size() == 33);
  return verts;
}
// Test whether one side can avoid all places where a periodic detour
// can be inserted. The direction is chosen so that the phase increases.
// Coordinates x=8..W-9 are strip columns. x=8,W-9 are unrestricted.
void avoid(const Graph &g, const V &f, const V &h, const set<int> &usable) {
  const int n = g.n();
  V start(n, INF), finish(n, INF);
  for (int k = 0; k < int(g.cols.size()); k++) {
    auto c = g.cols[k];
    int i = g.lookup(c.m, c.l), j = g.lookup(c.m, c.r);
    assert(i >= 0 && j >= 0);
    start[j] = min(start[j], h[i] + g.price(k) - f[j]);
  }
  for (auto a : g.edges)
    finish[a.i] = min(finish[a.i], g.cost(a) + f[a.i] + h[a.j]);
  // Include two end corners, the side, a charge for each marked pair
  // of columns, and any forced endpoint just inside this side.
  V lower(43, INF);
  int prefix = INF;
  for (int phase = 0; phase < 3; phase++) {
    // bit encoded as 3*leftGood + current, where current is
    // 0 = good, 1 = first of pair, 2 = second of pair.
    using Layer = array<V, 6>;
    Layer dp;
    for (auto &row : dp)
      row.assign(n, INF);
    dp[0] = dp[1] = start;
    for (auto &v : dp[1])
      v += 4;
    for (int x = 9; x <= 32; x++) {
      Layer next;
      for (auto &row : next)
        row.assign(n, INF);
      int q = (phase + x) % 3;
      auto selected = [&](int y) { return (q + y) % 3 != 0; };
      int inner = selected(8), down = selected(9);
      int west = selected(7), east = selected(9);
      for (int t = 0; t < 6; t++) {
        bool left = t >= 3, good = (t % 3 == 0);
        for (int r = 0; r < 3; r++) {
          if ((t % 3 == 1) != (r == 2))
            continue;
          bool right = r == 0;
          V &out = next[3 * good + r];
          for (int i = 0; i < n; i++)
            if (dp[t][i] < INF)
              for (int ix : g.from[i]) {
                auto a = g.edges[ix];
                auto c = g.cols[a.k];
                int cost = dp[t][i] + g.cost(a) + f[i] - f[a.j];
                if (good) {
                  int outer = c.m >> 7;
                  if (!(outer || inner) || c.south != outer * inner)
                    continue;
                  if (inner) {
                    int least = outer + down + west * left + east * right;
                    int most = least + !left + !right;
                    if (least > 2 || most < 1)
                      continue;
                    if (most == 1)
                      cost += 14;
                  }
                  if (right && usable.count(3 * a.j + q))
                    continue;
                }
                out[a.j] = min(out[a.j], cost + 4 * (r == 1));
                // If x=W-10, the column on the right is unrestricted.
                // Do not pay for a pair starting outside the tested range.
                if (!right && x >= 23)
                  lower[x + 10] = min(lower[x + 10], cost + finish[a.j]);
              }
        }
      }
      dp.swap(next);
    }
    for (auto &row : dp)
      prefix = min(prefix, *min_element(row.begin(), row.end()));
  }
  cout << "avoiding an insertion, W=33..42";
  for (int w = 33; w <= 42; w++) {
    assert(lower[w] > (w < 38 ? 16 : 24));
    cout << " " << lower[w];
  }
  assert(prefix > 24);
  cout << "   prefix for W>=43 " << prefix << endl;
}

// Compare an arbitrary quadrant with the periodic filling except for its
// 8-by-8 corner. a,b are outside columns, r,t the two sets of crossing edges.
using Key = array<int, 5>;
int reference(const Graph &g, Key key) {
  const int a = key[0], b = key[1], r = key[2], t = key[3], d = key[4];
  using Entry = array<int, 3>;
  vector<Entry> old(g.n(), {-INF, -INF, -INF});
  for (int x = 0; x < 8; x++) {
    vector<Entry> next(g.n(), {-INF, -INF, -INF});
    auto add = [&](int j, int k, const Entry &v) {
      auto c = g.cols[k];
      if (c.south != ((t >> x) & 1) || ((c.m >> 7) & (b >> x)) != c.south)
        return;
      for (int e = c.ends; e <= d; e++)
        next[j][e] = max(next[j][e], pc(c.m) + v[e - c.ends]);
    };
    if (x == 0) {
      for (int k : g.starts) {
        auto c = g.cols[k];
        add(g.lookup(c.m, c.r), k, {0, -INF, -INF});
      }
    } else
      for (auto z : g.edges)
        add(z.j, z.k, old[z.i]);
    old.swap(next);
  }
  int n = -INF;
  for (int i = 0; i < g.n(); i++) {
    auto [m, out] = g.states[i];
    if ((m & a) == r && out == r)
      n = max(n, old[i][d]);
  }
  assert(n >= 0);
  return n;
}

// The allowance from the perimeter inequality is in units of 1/12 cell.
// In the absence of endpoints the number added must be even.
int allowance(const Graph &g, const V &f, Key key) {
  auto [a, b, r, t, e] = key;
  int n = reference(g, key);
  int cross = pc(r) + pc(t);
  assert((cross + e) % 2 == 0);
  assert(g.lookup(a, r) >= 0 && g.lookup(b, t) >= 0);
  int excess = 4 * (144 - 3 * n - (e + cross) / 2 - pc(a) - pc(b) + cross) +
               f[g.lookup(a, r)] + f[g.lookup(b, t)] - 96 + 14 * e + 36;
  assert(excess >= 0);
  int extra = e ? excess / 12 : 2 * (excess / 24);
  if ((a == 182 || a == 183) && (b == 182 || b == 183)) {
    assert(r == (a == 182 ? 36 : 37) && t == (b == 182 ? 36 : 37));
    // The four improvements forbidden by corners.cpp.
    if (extra) {
      assert(excess - 12 * extra == 4);
      int at10 = n + pc(a) + pc(b) + 2 * pc(216) + 2;
      // At x=9 the mask is 219 when x=8 is 182.
      at10 += ((a == 182) + (b == 182)) * (pc(219) - pc(216));
      assert((e == 0 && at10 == 60) || (e == 1 && at10 == 62) ||
             (e == 2 && at10 == 63));
      extra = 0;
    }
  }
  cout << a << " " << b << " " << r << " " << t << " " << e << " " << n << " "
       << excess << " " << extra << '\n';
  return n + extra;
}

// Reference without its four squares. Physical coordinates, zero-based.
// A blank in the bulk has x+y == phase modulo 3.
int mod(int x, int m) { return (x % m + m) % m; }
struct Layout {
  int h, w, phase, choice;
  bool inside(int x, int y) const {
    auto cap = [&](int axis, int depth, int side, bool far, int span) {
      int parity = (choice >> side) & 1;
      int u = mod(axis - 2 - 3 * parity - phase - (far ? 5 - span : 1), 6);
      if (depth == 0)
        return u >= 1 - int(far) && u <= 3 - int(far);
      return u == 0 || u == 3 || u == (far ? 2 : 1);
    };
    if (y < 2)
      return cap(x, y, 0, false, h);
    if (y >= h - 2)
      return cap(x, h - 1 - y, 1, true, h);
    if (x < 2)
      return cap(y, x, 2, false, w);
    if (x >= w - 2)
      return cap(y, w - 1 - x, 3, true, w);
    return (x + y) % 3 != phase;
  }
  Key cornerKey(int c) const {
    auto at = [&](int x, int y) {
      return inside(c & 1 ? w - 1 - x : x, c & 2 ? h - 1 - y : y);
    };
    int a = 0, b = 0, r = 0, t = 0;
    for (int y = 0; y < 8; y++) {
      if (at(8, y)) {
        a |= 1 << y;
        r |= int(at(7, y)) << y;
      }
      if (at(y, 8)) {
        b |= 1 << y;
        t |= int(at(y, 7)) << y;
      }
    }
    // The special entries are on the x+y diagonals with blank residue 2
    // in coordinates measured from that corner.
    if ((a == 182 || a == 183) && (b == 182 || b == 183)) {
      for (int x = 8; x < 14; x++)
        for (int y = 8; y < 14; y++)
          assert(at(x, y) == ((x + y) % 3 != 2));
    }
    return {a, b, r, t, (pc(r) + pc(t)) % 2};
  }
  // The two choices on each side exhaust the two rotations of STANDARD
  // compatible with the interior phase. Read top and left forwards.
  int rotation(int side) const {
    for (int shift = 0; shift < 6; shift++) {
      bool good = true;
      for (int t = 0; t < 6; t++) {
        int m = 0;
        for (int d = 0; d < 8; d++) {
          int y = (side & 1) ? (side < 2 ? h : w) - 1 - d : d;
          if (side < 2 ? inside(8 + t, y) : inside(y, 8 + t))
            m |= 1 << d;
        }
        if (m != STANDARD[mod(shift + ((side & 1) ? -t : t), 6)])
          good = false;
      }
      if (good)
        return shift;
    }
    assert(false);
    return -1;
  }
  void check() const {
    for (int side = 0; side < 4; side++) {
      Layout other = *this;
      other.choice ^= 1 << side;
      assert(mod(rotation(side) - other.rotation(side), 6) == 3);
    }
    Layout taller{h + 6, w, phase, choice}, wider{h, w + 6, phase, choice};
    assert(taller.middle() == middle() + 4 * (w - 1));
    assert(wider.middle() == middle() + 4 * (h - 1));
    for (int j = 0; j < 4; j++) {
      assert(cornerKey(j) == taller.cornerKey(j));
      assert(cornerKey(j) == wider.cornerKey(j));
    }
  }
  int middle() const {
    int n = 0;
    for (int y = 0; y < h; y++)
      for (int x = 0; x < w; x++)
        if ((8 <= x && x < w - 8) || (8 <= y && y < h - 8))
          n += inside(x, y);
    return n;
  }
};

void table(const Graph &g, const V &f) {
  int upper[6][6]{};
  map<Key, int> memo;
  cout << "a b r t ends reference slack extra" << endl;
  for (int h = 30; h < 36; h++)
    for (int w = 30; w < 36; w++) {
      for (int p = 0; p < 3; p++)
        for (int q = 0; q < 16; q++) {
          Layout z{h, w, p, q};
          z.check();
          array<Key, 4> t;
          int sum = 0;
          for (int c = 0; c < 4; c++) {
            t[c] = z.cornerKey(c);
            sum += t[c][4];
          }
          if (sum > 2)
            continue;
          for (int place = 0; place < (sum ? 1 : 4); place++) {
            int n = z.middle();
            for (int j = 0; j < 4; j++) {
              auto k = t[j];
              if (!sum && place == j)
                k[4] = 2;
              if (!memo.count(k))
                memo.emplace(k, allowance(g, f, k));
              n += memo.at(k);
            }
            int &v = upper[h % 6][w % 6];
            v = max(v, 3 * n - 2 * (h * w - h - w));
          }
        }
    }
  assert(memo.size() == 36);
  cout << "upper" << endl;
  for (auto &row : upper) {
    for (int i = 0; i < 6; i++)
      cout << (i ? " " : "") << row[i];
    cout << endl;
  }
}
int main() {
  Graph g(8);
  V f = potential(g);
  V h = corner(g, f);
  auto usable = periodic(g, f, 1);
  periodic(g, f, -1);
  avoid(g, f, h, usable);
  table(g, f);
}
