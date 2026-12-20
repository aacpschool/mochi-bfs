#include <array>
#include <fstream>
#include <unordered_map>

using Map = unordered_map<int, int>;
const int Scale = 64, Inf = 1000000;
struct Effect {
  int x, y, score;
};
struct Edge {
  int S[12][12][4][4];
  vector<Effect> terms[12][12];
  void clear() {
    for (auto &a : S)
      for (auto &b : a)
        for (auto &c : b)
          fill(c, c + 4, -Inf);
  }
  void add(int a, int c, int x, int y, int score) {
    auto &t = S[a][c][x][y];
    t = max(t, score);
  }
  void finish() {
    for (int a = 0; a < 12; a++)
      for (int c = 0; c < 12; c++) {
        auto &t = terms[a][c];
        t.clear();
        for (int x = 0; x < 4; x++)
          for (int y = 0; y < 4; y++) {
            int v = S[a][c][x][y];
            if (v > -Inf)
              t.push_back({x, y, v});
          }
      }
  }
};
Edge cost[19][4];

static int get(int r, int j) { return (r >> (6 * j)) & 63; }
static int setcode(int r, int j, int v) {
  return (r & ~(63 << (6 * j))) | (v << (6 * j));
}
inline void putmap(Map &m, int key, int val) {
  auto p = m.emplace(key, val);
  if (!p.second)
    p.first->second = max(p.first->second, val);
}
int blank(int p) {
  return 3 + (3 << 6) + (3 << 12) + (p == 2 && M == 11 ? (3 << 18) : 0);
}
// The reverse sweep adds the top left corner and retires the bottom
// right. At a shared face only the two corners inside this strip are
// retained. Their flags and price come from the checked price list.
struct Strip {
  int len;
  Cell (*g)[12];
  bool (*ban)[12];
  Map step(const Map &A, int panel, int i, int j) {
    int off = panel * 3;
    bool l = j > 1, r = j < 4 + (panel == 2 && M == 11);
    int Y = off + j;
    Map h;
    h.reserve(A.size());
    for (auto row : A) {
      int k = row.first, n = row.second;
      int pa = 3;
      int pb = r ? get(k, j) : 3;
      int pc = l ? get(k, j - 2) : 3;
      int pd = r ? get(k, j - 1) : 3;
      Cell X = l ? g[i - 1][Y - 1] : Cell{};
      for (int mask = X.domain; mask; mask &= mask - 1) {
        int u = __builtin_ctz(mask), m = X.fixed < 0 ? u : X.fixed;
        pa = 4 * u + (m ? X.flags : 3);
        int a = l ? g[i - 1][Y - 1].label(pa) : 0,
            b = r ? g[i - 1][Y].label(pb) : 0;
        int c = l ? g[i][Y - 1].label(pc) : 0, d = r ? g[i][Y].label(pd) : 0;
        auto add = [&](int xa, int xb, int xc, int xd, int gain) {
          int z = k;
          if (((pd | xd) & 3) != 3)
            return;
          if (l) {
            z = setcode(z, j - 2, pc | xc);
            z = setcode(z, j - 1, pa | xa);
          }
          if (r)
            z = setcode(z, j, pb | xb);
          if (!l)
            z >>= 6;
          putmap(h, z, n + gain);
        };
        if (ban[i][Y])
          add(0, 0, 0, 0, 0);
        else if (Y == 1 || Y == M || (l && r)) {
          Face f = face(a, b, c, d);
          add(f.flags(a), f.flags(b), f.flags(c), f.flags(d), Scale * f.score);
        } else if (l) {
          for (auto p : cost[i][2 * panel].terms[a][c])
            add(p.x, 0, p.y, 0, p.score);
        } else {
          for (auto p : cost[i][2 * panel - 1].terms[b][d])
            add(0, p.x, 0, p.y, p.score);
        }
      }
    }
    return h;
  }
};
// Reverse sweep of a strip of three or four columns.
// The units in the suffix tables are 1/64 of a point.
using Score = int16_t;
struct Look {
  vector<Score> opt[6];
  static int set(int r, int j, int v) {
    return (r & ~(63 << (6 * j))) | (v << (6 * j));
  }
  vector<pair<int, int>> cache[18];
  int stride[6][6], width;
  int index(int j, int key) const {
    int result = 0;
    int k = width + int(j && j <= width);
    for (int a = 0; a < k; a++) {
      int num = get(key, a);
      if (num * stride[j][a] >= stride[j][a + 1])
        return -1;
      result += num * stride[j][a];
    }
    return result;
  }
  // Complement the two support flags, then take maxima over supersets.
  void store(int j, const unordered_map<int, int> &states) {
    int k = width + int(j && j <= width);
    int size = 1;
    int maxima[5] = {};
    for (auto [key, n] : states)
      for (int a = 0; a < k; a++)
        maxima[a] = max(maxima[a], get(key, a) | 3);
    stride[j][0] = 1;
    for (int a = 0; a < k; a++)
      stride[j][a + 1] = size *= maxima[a] + 1;
    auto &v = opt[j];
    v.assign(size, -24000);
    for (auto [key, n] : states) {
      int p = key;
      for (int a = 0; a < k; a++)
        p ^= 3 << (6 * a);
      int r = index(j, p);
      assert(r >= 0 && n >= -16000 && n <= 16000);
      v[r] = max<int>(v[r], n);
    }
    for (int a = 0; a < k; a++)
      for (int f = 1; f <= 2; f++) {
        int delta = f * stride[j][a];
        for (int base = 0; base < size; base += 2 * delta)
          for (int t = base; t < base + delta; t++)
            v[t + delta] = max(v[t + delta], v[t]);
      }
  }

  // Checkpoints at complete rows suffice. For each new row in the
  // forward sweep, init() reconstructs its intermediate tables.
  void build(Strip &t, int p) {
    width = 3 + (p == 2 && M == 11);
    Map A{{blank(p), 0}};
    for (int i = t.len + 1; i >= 1; i--) {
      cache[i].assign(A.begin(), A.end());
      for (int j = width + 1; j >= 1; j--)
        A = t.step(A, p, i, j);
    }
    assert(A.count(blank(p)));
  }
  void init(Strip &t, int p, int i) {
    Map A(cache[i].begin(), cache[i].end());
    store(0, A);
    for (int j = width + 1; j >= 1; j--) {
      A = t.step(A, p, i, j);
      store(j > 1 ? j - 1 : width + 1, A);
    }
  }
  int bound(U k, int offset, int j) const {
    int t = j - offset;
    int key = 0, n = 0;
    for (int r = 1; r <= width; r++) {
      key = set(key, n++, code(k, offset + r));
      if (t == r)
        key = set(key, n++, code(k, 12));
    }
    int a = t <= 0 ? width + 1 : (t > width ? 0 : t);
    int p = index(a, key);
    return p < 0 ? -24000 : opt[a][p];
  }
};
