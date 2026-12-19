#ifdef NDEBUG
#error Enable assertions
#endif
// Cross-check the virtual reduction on actual shortest paths.
// No coefficient or bound depends on the choice of test boards.
#include "features.h"
#include "picture.h"
long long full6, hit6, loss6, partial6;
#include "wide.h"
int checked = 0;
#include <deque>
#include <map>
#include <set>
#include <utility>
using P = pair<int, int>;
using Board = map<P, int>;
constexpr int ox[] = {0, 1, 0, -1}, oy[] = {1, 0, -1, 0};
using Cells = set<P>;
array<P, 4> around(P v, int s) {
  array<P, 4> out{};
  for (int i = 0; i < 4; i++)
    out[i] = {v.first + s * dx[i], v.second + s * dy[i]};
  return out;
}
int read(const Board &a, P p) {
  auto it = a.find(p);
  return it == a.end() ? 0 : it->second;
}
bool target(const Board &a, P f) {
  for (P x : around(f, 1))
    if (read(a, x))
      return false;
  for (P x : around(f, 1))
    for (P g : around(x, -1)) {
      int high = 0;
      for (P y : around(g, 1))
        high = max(high, read(a, y));
      if (high == 1)
        return true;
    }
  return false;
}
bool has_parent(const Board &a, P x) {
  int k = read(a, x);
  for (P f : around(x, -1)) {
    int high = 0, low = 100000;
    for (P y : around(f, 1)) {
      int v = read(a, y);
      if (v)
        high = max(high, v), low = min(low, v);
    }
    if (high == k + 1 && low == k)
      return true;
  }
  return false;
}
S tests, windows, removed, actual_count, enlarged, diagrams;
#include "trials.h"
void test(const vector<string> &cells, P source, int gap) {
  int H = cells.size(), W = cells[0].size();
  deque<P> q{source};
  Board depth{{source, 0}};
  int far = 0;
  while (!q.empty()) {
    auto [i, j] = q.front();
    q.pop_front();
    for (int t = 0; t < 4; t++) {
      P p{i + ox[t], j + oy[t]};
      auto [x, y] = p;
      if (x < 0 || x >= H || y < 0 || y >= W || cells[x][y] != '#' ||
          depth.count(p))
        continue;
      far = depth[p] = depth.at({i, j}) + 1;
      q.push_back(p);
    }
  }
  int D = far - gap;
  if (D < 17)
    return;
  tests++;
  P anchor{source.first + 1 - (D & 1), source.second};
  Cells goals;
  Board a;
  // Store only centers on some real shortest path to layer D.
  Cells core;
  for (auto [z, d] : depth)
    if (d == D)
      core.insert(z);
  for (int d = D - 1; d >= 0; d--)
    for (auto [z, dd] : depth)
      if (d == dd) {
        for (int k = 0; k < 4; k++)
          if (core.count({z.first + ox[k], z.second + oy[k]})) {
            core.insert(z);
            break;
          }
      }
  for (auto [z, d] : depth) {
    if (!core.count(z))
      continue;
    int t = D - d;
    if (t < 0 || (t != 0 && (t < 3 || !(t & 1))))
      continue;
    int x = z.first - anchor.first, y = z.second - anchor.second;
    int u = x + y - !t, v = x - y - !t;
    assert(!(u % 2 || v % 2));
    P p{u / 2, v / 2};
    if (t == 0)
      goals.insert(p);
    else
      a[p] = (t - 1) / 2;
  }

  const int root = (D - 1) / 2;
  for (P f : goals)
    assert(target(a, f));
  for (auto [p, k] : a)
    if (k < root)
      assert(has_parent(a, p));
  // Delete any redundant center while preserving all actual targets.
  size_t prev;
  do {
    prev = a.size();
    Board tmp = a;
    for (auto [p, k] : tmp) {
      a.erase(p);
      bool ok = true;
      for (P f : around(p, -1))
        for (P z : around(f, 1))
          if (read(a, z) == k - 1 && k > 1 && !has_parent(a, z))
            ok = false;
      if (ok && k == 1)
        for (P z : goals)
          if (!target(a, z)) {
            ok = false;
            break;
          }
      if (!ok)
        a.emplace(p, k);
      else
        removed++;
    }
  } while (a.size() < prev);
  for (P f : goals)
    assert(target(a, f));
  actual_count += goals.size();
  Cells frames, excluded;
  for (auto [p, k] : a) {
    if (k < root)
      assert(has_parent(a, p));
    for (int d = -2; d <= 1; d++)
      for (int e = -2; e <= 1; e++) {
        P z{p.first + d, p.second + e};
        frames.insert(z);
        if (k == root)
          excluded.insert(z);
      }
  }
  for (P f : frames) {
    Grid g;
    for (int i = 0; i < 4; i++)
      for (int j = 0; j < 4; j++)
        g.g[i][j] = min(K, read(a, {f.first + i - 1, f.second + j - 1}));
    assert(g.target() == target(a, f));
    enlarged += g.target();
    if (excluded.count(f))
      continue;
    if (root > K) {
      wide::Square w;
      int r = 100;
      for (int i = 0; i < 5; i++)
        for (int j = 0; j < 5; j++) {
          P pt{f.first + i - 1, f.second + j - 1};
          int t = read(a, pt);
          if (t == root)
            r = -1;
          if (t >= K)
            r = min(r, max(abs(i - 2), abs(j - 2)));
          w.h[i][j] = min(K, t);
        }
      if (r >= 0) {
        U b[4] = {};
        for (int i = 0; i < 4; i++)
          for (int j = 0; j < 4; j++) {
            int u = i, v = j;
            for (int k = 0; k < 4; k++) {
              b[k] |= U(w.h[u][v]) << (4 * (4 * i + j));
              int t = u;
              u = v;
              v = 4 - t;
            }
          }
        assert(wide::reject(b[0], b[1], b[2], b[3], r) == 0);
        checked++;
      }
    }
    patchwork::Picture p;
    bool rootwin = false;
    for (int i = 0; i < 6; i++)
      for (int j = 0; j < 6; j++) {
        P pt{f.first + i - 2, f.second + j - 2};
        int r = read(a, pt);
        if (r == root)
          rootwin = true;
        p.h[i * 6 + j] = min(K, r);
        if (i > 0 && i < 5 && j > 0 && j < 5) {
          int small = 11;
          for (auto [w, l] : a)
            if (l >= 10)
              small = min(small, max(abs(w.first - pt.first),
                                     abs(w.second - pt.second)));
          p.d[i * 6 + j] = small;
        }
      }
    if (root > K && !rootwin) {
      original::Check v;
      for (int miss : {-1, 0, 5, 30, 35}) {
        auto u = p;
        if (miss >= 0) {
          u.h[miss] = -1;
          u.d[(miss / 6 ? 4 : 1) * 6 + (miss % 6 ? 4 : 1)] = -1;
        }
        assert(u.consistent());
        int error = v.test(u.h);
        bool all = true;
        for (int i = 0; i < 5; i++)
          for (int j = 0; j < 5; j++)
            if (v.goals >> (6 * i + j) & 1) {
              P q{f.first + i - 2, f.second + j - 2};
              assert(target(a, q));
              if (!goals.count(q))
                all = false;
            }
        if (miss < 0) {
          full6++;
          hit6 += all;
          loss6 += error > 0;
        } else
          partial6++;
        assert(!all || !error);
      }
    }
    trial7(a, goals, f, root);
    g.classify(K);
    windows++;
    assert(g.possible(K) && g.escapes(g.high, g.occupied));
    for (int i = 0; i < 2; i++)
      for (int j = 0; j < 2; j++) {
        Block b;
        for (int u = 0; u < 3; u++)
          for (int v = 0; v < 3; v++)
            b.g[u][v] = g.g[i + u][j + v];
        for (int u = 0; u < 3; u++)
          for (int v = 0; v < 3; v++)
            assert(b.incident(u, v, 3, K));
        diagrams++;
      }
  }
}
uint32_t state = 1234567;
unsigned rng() {
  state ^= state << 13;
  state ^= state >> 17;
  state ^= state << 5;
  return state;
}
int main() {
  for (int i = 0; i < 1050; i++) {
    int n = 14 + rng() % 18, m = 14 + rng() % 18;
    int density = 53 + rng() % 48;
    vector<string> chars(n, string(m, '.'));
    for (auto &row : chars)
      for (char &x : row)
        if (int(rng() % 100) < density)
          x = '#';
    P src{rng() % n, rng() % m};
    if (i % 3 == 0)
      src = {0, 0};
    chars[src.first][src.second] = '#';
    int gap = rng() % 13;
    test(chars, src, gap);
  }
  cout << "reduced boards " << tests << " deleted " << removed
       << " real terminals " << actual_count << " virtual terminals "
       << enlarged << endl;
  cout << "non-root windows " << windows << " small diagrams " << diagrams
       << endl;
  cout << "large windows " << checked << endl;
  cout << "full " << full6 << " exact " << hit6 << " certificate " << loss6
       << " partial " << partial6 << endl;
  cout << "seven full " << trials << " partial " << partial
       << " exact " << actual << " rejected " << excluded << endl;
  assert(checked > 1000 && trials > 1000 && actual > 1000);
  assert(tests > 200 && windows > 10000 && enlarged >= actual_count);
}
