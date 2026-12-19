// Check the four exceptional corner bounds from the main proof.
// First optimize each ten-row arm for arbitrary length, then fill the
// 10 x 10 corner with an upper bound for the columns still to come.
#include "strip.h"
#include <tuple>
using namespace strip;
using Score = array<int, 3>;
constexpr Score none{-INF, -INF, -INF};
using Profile = vector<Score>;
using Pattern = array<int, 6>;

// Columns 10 to 15 from the corner. The bits in rows 2..9 describe the
// same interior in both patterns. Only the pairing at the edge changes.
const Pattern A{876, 438, 731, 877, 439, 728};
const Pattern B{877, 439, 728, 876, 438, 731};

Profile arm(const Graph &g, Pattern a) {
  array<Profile, 6> best;
  for (auto &row : best)
    row.assign(g.n(), none);
  using Item = tuple<int, int, int>;
  vector<Item> work;
  for (int j = 0; j < 6; j++) {
    int m = a[j];
    for (int y = 2; y < 10; y++)
      assert(((m >> y) & 1) == ((10 + j + y) % 3 != 2));
    int i = g.lookup(m, m & a[(j + 5) % 6]);
    assert(i >= 0);
    best[j][i][0] = 0;
    work.emplace_back(j, i, 0);
  }
  // Read from the far cut towards the corner, i.e. decreasing x.
  auto visit = [&](int phase, int i, int ends, auto update) {
    int j = (phase + 5) % 6;
    int ideal = a[j], inner = (10 + j + 10) % 3 != 2;
    for (int k : g.from[i]) {
      Arc edge = g.edges[k];
      auto c = g.cols[edge.k];
      // Row 9 may lose a cell, never gain one. A missing contact
      // is charged to the newly exposed endpoint in row 10.
      int last = c.m >> 9;
      if (last > (ideal >> 9) || c.south != last * inner)
        continue;
      int total = ends + c.ends + inner * ((ideal >> 9) - last);
      if (total > 2)
        continue;
      update(j, edge.j, total, best[phase][i][ends] + pc(c.m) - pc(ideal));
    }
  };
  int rounds = 0;
  while (!work.empty()) {
    vector<Item> next;
    for (auto [p, i, e] : work)
      visit(p, i, e, [&](int q, int j, int d, int v) {
        if (v > best[q][j][d]) {
          best[q][j][d] = v;
          next.emplace_back(q, j, d);
        }
      });
    work.swap(next);
    rounds++;
    assert(rounds <= 100);
  }
  // Verify the upper potential for every reachable step, not just
  // for the steps used in the last round of relaxations.
  long long arcs = 0;
  for (int p = 0; p < 6; p++)
    for (int i = 0; i < g.n(); i++)
      for (int e = 0; e <= 2; e++) {
        if (best[p][i][e] == -INF)
          continue;
        visit(p, i, e, [&](int q, int j, int d, int v) {
          assert(v <= best[q][j][d]);
          arcs++;
        });
      }
  cout << "arm " << (a == A ? 'A' : 'B') << "   " << arcs
       << " verified inequalities" << endl;
  // Index the final profile by the adjacent interface *inside* the corner.
  Profile answer(1 << 20, none);
  for (int i = 0; i < g.n(); i++) {
    auto [m, r] = g.states[i];
    int blank = g.mask ^ m;
    for (int z = blank;; z = (z - 1) & blank) {
      Score &out = answer[(r | z) | (r << 10)];
      for (int d = 0; d <= 2; d++)
        out[d] = max(out[d], best[0][i][d]);
      if (!z)
        break;
    }
  }
  return answer;
}

struct Corner {
  const Graph &g;
  array<Profile, 11> right, below;
  int goal, limit, found = -INF;
  long long visits = 0;
  Corner(const Graph &graph, const Profile &top, const Profile &left, int ends,
         int bound)
      : g(graph), goal(bound), limit(ends) {
    // right[x] bounds the suffix x..9 plus the upper arm. The as yet
    // unknown southern interface is completely unrestricted.
    for (auto &row : right)
      row.assign(g.n(), none);
    for (int i = 0; i < g.n(); i++) {
      auto [m, r] = g.states[i];
      right[10][i] = top[m | (r << 10)];
    }
    for (int x = 9; x >= 1; x--)
      for (auto a : g.edges) {
        auto c = g.cols[a.k];
        for (int e = c.ends; e <= limit; e++)
          right[x][a.i][e] =
              max(right[x][a.i][e], pc(c.m) + right[x + 1][a.j][e - c.ends]);
      }
    // below[x] is the largest gain of the left arm consistent with
    // just the first x bits of each of the southern interface masks.
    below[10] = left;
    for (int x = 9; x >= 1; x--) {
      below[x].assign(1 << (2 * x), none);
      for (int j = 0; j < (1 << (2 * x + 2)); j++) {
        int mask = (1 << x) - 1;
        int k = (j & mask) | (((j >> (x + 1)) & mask) << x);
        for (int e = 0; e <= limit; e++)
          below[x][k][e] = max(below[x][k][e], below[x + 1][j][e]);
      }
    }
    for (int k : g.starts) {
      auto c = g.cols[k];
      append(0, g.lookup(c.m, c.r), 0, 0, 0, 0, c);
    }
    assert(found == goal);
    cout << "ends " << limit << "   optimum " << found << "   visited "
         << visits << endl;
  }
  void append(int x, int j, int m, int b, int e, int n, Column c) {
    e += c.ends;
    if (e > limit)
      return;
    visits++;
    m |= (c.m >> 9) << x;
    b |= c.south << x;
    if (square(b))
      return;
    ++x;
    n += pc(c.m);
    int bound = -INF;
    for (int k = 0; k <= limit - e; k++)
      bound = max(bound,
                  n + right[x][j][k] + below[x][m | (b << x)][limit - e - k]);
    if (bound < goal || bound <= found)
      return;
    if (x == 10) {
      found = bound;
      return;
    }
    for (int ix : g.from[j]) {
      auto arc = g.edges[ix];
      append(x, arc.j, m, b, e, n, g.cols[arc.k]);
    }
  }
};

int main() {
  Graph g(10);
  cout << "ten rows   " << g.n() << " states   " << g.edges.size() << " arcs"
       << endl;
  auto a = arm(g, A), b = arm(g, B);
  // A starts at x=8 with 183, B with 182, in the first eight rows.
  for (auto p : {A, B}) {
    int m = p[4] & 255;
    assert(m == (p == A ? 183 : 182));
    assert((p[3] & m) == (p == A ? 37 : 36));
  }
  Corner(g, b, b, 0, 60);
  Corner(g, a, b, 1, 62);
  Corner(g, a, a, 2, 63);
  Corner(g, b, b, 2, 63);
}
