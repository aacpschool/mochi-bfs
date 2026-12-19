// For a path to an odd target, list only the corners at even distances.
// This is a relaxation: different paths need not agree with one another.
#include <algorithm>
#include <array>
#include <bitset>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <deque>
#include <iostream>
#include <vector>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace std;

constexpr int S = 32, M = 22 * S;
// Times >=63 share one bit. Verify this bit disappears before use.
using Times = uint64_t;
using Slots = bitset<128>;
struct List {
  int n = 0, p[4]{};
  void add(int v) {
    assert(n < 4);
    p[n++] = v;
  }
  int *begin() { return p; }
  int *end() { return p + n; }
};
struct Link {
  int v;
  // Other corners of the two possible bridging faces. 0 is never visited.
  array<int, 2> alt[2]{};
};
struct Row {
  Times last[M]{}, inner[M]{}, goal[M]{}, allowed = 0;
};
int choose2(int n) { return n * (n - 1) / 2; }
int choose3(int n) { return n * (n - 1) * (n - 2) / 6; }

struct Search {
  int w, b, h, entry;
  int origin, r, n;
  bool face[M]{}, corner[M]{};
  vector<int> vertices;
  vector<int> goals{0}; // index 0 pads sets of size <3
  List near[M], adj[M], risk[M];
  Link moves[M][8];
  int degree[M]{};
  vector<int> index;
  deque<Row> rows; // stable references during DFS
  int singles, pairs;
  bool on[M]{}, missing[M]{};
  int dropped[7]{}, used = 0;
  Slots left[M], right[M];
  Times out[63][M]{};
  int depth = 0;
  long long prefixes = 0;

  void prepare(int W, int B, int C, int s, const vector<int> &core) {
    w = W;
    b = B;
    h = B + C;
    entry = s;
    origin = S + s;
    for (int i = 1; i < w; i++)
      for (int j = 1; j < h; j++) {
        int v = i * S + j;
        if (i == 1 && j <= s + 1 && j != s)
          continue;
        corner[v] = true;
        vertices.push_back(v);
      }
    for (int i = 1; i <= w; i++)
      for (int j = 1; j <= h; j++) {
        int f = i * S + j;
        if (i == 1 && j <= s + 1)
          continue;
        face[f] = true;
        for (int v : {f, f - S, f - 1, f - S - 1})
          if (corner[v]) {
            near[f].add(v);
            adj[v].add(f);
          }
      }
    r = 3;
    for (int f : core) {
      if (!face[f] || (f / S == 2 && (f % S == s || f % S == s + 1))) {
        --r;
        continue;
      }
      for (int v : near[f])
        risk[v].add(int(goals.size()));
      goals.push_back(f);
    }
    if (r < 0)
      return;
    assert(!risk[origin].n);
    n = int(goals.size()) - 1;
    singles = 1 + n;
    pairs = singles + choose2(n);
    index.resize(r == 3   ? pairs + choose3(n)
                 : r == 2 ? pairs
                 : r == 1 ? singles
                          : 1,
                 0);
    // Row zero represents an empty family of paths.
    rows.emplace_back();
    for (int v : vertices)
      for (int a : {-S, 0, S})
        for (int y : {-1, 0, 1}) {
          int u = v + a + y;
          if (u == v || !corner[u])
            continue;
          Link e{};
          e.v = u;
          int k = 0;
          for (int f : adj[v]) {
            if (find(near[f].begin(), near[f].end(), u) == near[f].end())
              continue;
            int j = 0;
            for (int p : near[f])
              if (p != v && p != u)
                e.alt[k][j++] = p;
            ++k;
          }
          assert(k <= 2);
          if (k == 1)
            e.alt[1] = e.alt[0];
          if (k)
            moves[v][degree[v]++] = e;
        }
  }
  // Rank nonempty sets in decreasing order of their members a>b>c.
  int rank2(int a, int b) const { return singles + choose2(a - 1) + b - 1; }
  int rank3(int a, int b, int c) const {
    return pairs + choose3(a - 1) + choose2(b - 1) + c - 1;
  }
  int key() const {
    if (!used)
      return 0;
    int a = dropped[0];
    if (used == 1)
      return a;
    int b = dropped[1];
    if (b > a)
      swap(a, b);
    if (used == 2)
      return rank2(a, b);
    int c = dropped[2];
    if (c > b)
      swap(c, b);
    if (b > a)
      swap(a, b);
    return rank3(a, b, c);
  }
  // A step has a slot for each of its two choices. x,y remember choices
  // already erased. left[v],right[v] say which choices adding v would erase.
  void dfs(int u, int t, Slots x, Slots y) {
    assert(t < 127);
    ++prefixes;
    on[u] = true;
    int &id = index[key()];
    if (!id) {
      id = int(rows.size());
      rows.emplace_back();
    }
    auto &row = rows[id];
    row.inner[u] |= Times(1) << min(63, t);
    Slots mark;
    mark.set(t);
    for (int j = 0; j < degree[u]; j++) {
      auto &e = moves[u][j];
      int v = e.v;
      if (on[v])
        continue;
      Slots l = x | left[v], rr = y | right[v];
      if ((l & rr).any())
        continue;
      auto [a, b] = e.alt[0];
      auto [c, d] = e.alt[1];
      if (on[a] || on[b])
        l |= mark;
      if (on[c] || on[d])
        rr |= mark;
      if ((l & rr).any())
        continue;
      // The last corner is allowed to touch targets. Charge it only if
      // we use it as an intermediate corner on a longer path.
      row.last[v] |= Times(1) << min(63, t + 1);
      depth = max(depth, t + 1);
      int was = used;
      for (int i : risk[v])
        if (!missing[i]) {
          missing[i] = true;
          dropped[used++] = i;
        }
      if (used <= r) {
        left[a] |= mark;
        left[b] |= mark;
        right[c] |= mark;
        right[d] |= mark;
        dfs(v, t + 1, l, rr);
        left[a] &= ~mark;
        left[b] &= ~mark;
        right[c] &= ~mark;
        right[d] &= ~mark;
      }
      while (used > was)
        missing[dropped[--used]] = false;
    }
    on[u] = false;
  }
  // Pad the set of losses to exactly r. For each remaining goal, at least
  // one path with a subset of those losses must reach it at the common time.
  void check(int a, int b, int c) {
    int ids[] = {index[0],
                 index[a],
                 index[b],
                 index[c],
                 b ? index[rank2(a, b)] : 0,
                 c ? index[rank2(a, c)] : 0,
                 c ? index[rank2(b, c)] : 0,
                 c ? index[rank3(a, b, c)] : 0};
    const Times *mask[8];
    int cnt = 0;
    for (int i : ids)
      if (i)
        mask[cnt++] = rows[i].goal;
    Times possible = ~Times(0);
    for (int i = 1; i <= n && possible; i++)
      if (i != a && i != b && i != c) {
        Times q = 0;
        for (int j = 0; j < cnt; j++)
          q |= mask[j][i];
        possible &= q;
      }
    assert((possible >> 63) == 0);
    if (possible)
      for (int i : ids)
        if (i)
          rows[i].allowed |= possible;
  }
  void solve() {
    if (r < 0)
      return;
    dfs(origin, 1, {}, {});
    for (auto &row : rows)
      for (int i = 1; i <= n; i++)
        for (int v : near[goals[i]])
          row.goal[i] |= row.last[v];
    if (!r)
      check(0, 0, 0);
    for (int a = 1; r && a <= n; a++) {
      if (r == 1)
        check(a, 0, 0);
      for (int b = 1; r >= 2 && b < a; b++) {
        if (r == 2)
          check(a, b, 0);
        if (r == 3)
          for (int c = 1; c < b; c++)
            check(a, b, c);
      }
    }
    Times all = 0;
    for (auto &row : rows)
      if (row.allowed) {
        all |= row.allowed;
        for (int k = 1; k < 63; k++)
          if ((row.allowed >> k) & 1) {
            Times end = Times(1) << k;
            for (int v : vertices)
              out[k][v] |= (row.inner[v] & (end - 1)) | (row.last[v] & end);
          }
      }
    cout << "entry " << 2 * (entry - b) << " " << r << " " << depth << " "
         << prefixes << " " << rows.size() - 1 << "\n";
    for (int k = 1; k < 63; k++)
      if ((all >> k) & 1) {
        assert(out[k][origin] == 2);
        cout << "time " << 2 * k + 1 << " " << vertices.size() << "\n";
        for (int v : vertices)
          cout << 2 * (v / S) << " " << 2 * (v % S - b) << " " << out[k][v]
               << "\n";
      }
    cout << flush;
  }
};

int main() {
  int w, b, c, n, lo, hi;
  if (!(cin >> w >> b >> c >> n >> lo >> hi))
    return 1;
  assert(w == 42 && b == 30 && (c == 30 || c == 32) && n >= 265 && n <= 270);
  vector<int> core;
  for (int z = 0; z < n; z++) {
    int i, j;
    if (!(cin >> i >> j))
      return 1;
    assert(i % 2 == 1 && abs(j) % 2 == 1 && i > 0 && i < w && j > -b && j < c);
    core.push_back((i + 1) / 2 * S + (j + b + 1) / 2);
  }
  for (int s = 1; s < (b + c) / 2; s++)
    if (lo <= 2 * s - b && 2 * s - b <= hi) {
      Search q;
      q.prepare(w / 2, b / 2, c / 2, s, core);
      q.solve();
    }
}
