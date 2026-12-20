// Exhaustive frontier DP on even BFS distances. No seed boards are read.
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <vector>
using namespace std;
using U = uint64_t;
#ifdef NDEBUG
#error Assertions must be enabled
#endif
// Columns of faces are numbered 1..M. Column M and row len+1
// are zero padding for the corner labels.
int M;
unsigned capacity;
unsigned slots;
struct Table {
  vector<U> data = vector<U>(slots);
  vector<unsigned char> scores = vector<unsigned char>(slots);
  vector<U> bits = vector<U>(slots / 64);
  size_t count = 0;
  void clear() {
    if (count > slots / 15)
      fill(data.begin(), data.end(), 0);
    for (unsigned i = 0; i < slots / 64; i++)
      if (bits[i]) {
        if (count <= slots / 15)
          for (U b = bits[i]; b; b &= b - 1)
            data[i * 64 + __builtin_ctzll(b)] = 0;
        bits[i] = 0;
      }
    count = 0;
  }
  void add(U k, int n) {
    assert(n > 0 && n < 128 && k < (U(1) << 62));
    unsigned j = unsigned((k * 0x9e3779b97f4a7c15ULL) >> (64 - capacity));
    while (data[j] && data[j] != k + 1)
      j = (j + 1) & (slots - 1);
    if (!data[j]) {
      if (count >= slots * 3 / 4) {
        cerr << "limit" << endl;
        exit(3);
      }
      bits[j >> 6] |= 1ULL << (j & 63);
      count++;
    }
    scores[j] = max(data[j] ? int(scores[j]) : 0, n);
    data[j] = k + 1;
  }
};
struct Cell {
  int fixed = 0, flags = 3, domain = 1;
  int label(int code) const { return fixed < 0 ? code >> 2 : fixed; }
};
struct Face {
  int up = 0, down = 0, score = 0;
  int flags(int x) const {
    return !x ? 3 : (int(x == up) + 2 * int(x == down));
  }
};
Face face(int a, int b, int c, int d) {
  int hi = max({a, b, c, d});
  if (hi == 0)
    return {};
  bool unique = (a == hi) + (b == hi) + (c == hi) + (d == hi) == 1;
  if (hi == 1)
    return {0, unique ? 1 : 0, 1};
  int lo = min({a ? a : 99, b ? b : 99, c ? c : 99, d ? d : 99});
  if (lo != hi - 1)
    return {};
  return {lo, unique ? hi : 0, 0};
}
// Columns 1-6 and the carried diagonal may have labels above 7.
// The padding column M need not be stored.
int pos(int j) {
  return j <= 6 ? 6 * (j - 1) : (j == 12 ? 56 : 5 * (j - 1) + 6);
}
int code(U key, int j) {
  return j == 0 || j == M ? 3 : (key >> pos(j)) & (j <= 6 || j == 12 ? 63 : 31);
}
U put(U key, int j, int v) {
  if (!j || j == M)
    return key;
  U mask = j <= 6 || j == 12 ? 63 : 31;
  assert(U(v) <= mask);
  return (key & ~(mask << pos(j))) | (U(v) << pos(j));
}
// For an assigned cell x, what can a given unprocessed face still provide?
// y,z,w are bitsets of possible values of its three other corners.
int promises(int x, int y, int z, int w) {
  if (!x)
    return 3;
  int p = (1 << x), q = p << 1, t = p >> 1;
  bool up = (y & (1 | p | q)) && (z & (1 | p | q)) && (w & (1 | p | q)) &&
            ((y | z | w) & q);
  bool down =
      (y & (1 | t)) && (z & (1 | t)) && (w & (1 | t)) && ((y | z | w) & t);
  return up + 2 * down;
}
struct Filter {
  unsigned char last[14][14][14] = {}, side[14][14][14] = {};
  bool feasible[4][4][4] = {};
  void init() {
    for (int a = 0; a < 4; a++)
      for (int b = 0; b < 4; b++)
        for (int c = 0; c < 4; c++)
          feasible[a][b][c] = ((a | b | c) == 3 && (a || (b && c)));
  }
};
#include "strips.h"
void load(int len) {
  // Only prices used by some label quartet are supplied.
  // Serialize the 236 distinct tuples in lexicographic order.
  bool used[12][12][4][4] = {};
  for (int a = 0; a < 12; a++)
    for (int b = 0; b < 12; b++)
      for (int c = 0; c < 12; c++)
        for (int d = 0; d < 12; d++) {
          Face f = face(a, b, c, d);
          used[a][c][f.flags(a)][f.flags(c)] = true;
        }
  int count = 0;
  for (int r = 1; r <= len + 1; r++)
    for (auto &t : cost[r]) {
      t.clear();
      for (int a = 0; a < 12; a++)
        for (int c = 0; c < 12; c++)
          for (int i = 0; i < 4; i++)
            for (int j = 0; j < 4; j++) {
              if (!used[a][c][i][j])
                continue;
              int price;
              cin >> price;
              assert(cin && -320 <= price && price <= 320);
              t.add(a, c, i, j, price);
              count++;
            }
      t.finish();
    }
  assert(count == 236 * 4 * (len + 1));
  cin >> ws;
  assert(cin.eof());
  // A valid relaxation for every quartet, even for unreachable ones.
  for (int r = 1; r <= len + 1; r++)
    for (int side = 0; side < 4; side += 2) {
      auto &L = cost[r][side];
      auto &R = cost[r][side + 1];

      for (int a = 0; a < 12; a++)
        for (int b = 0; b < 12; b++)
          for (int c = 0; c < 12; c++)
            for (int d = 0; d < 12; d++) {
              Face f = face(a, b, c, d);
              assert(L.S[a][c][f.flags(a)][f.flags(c)] +
                         R.S[b][d][f.flags(b)][f.flags(d)] >=
                     Scale * f.score);
            }
    }
}
void solve(int len, int root, int K, int flags, int goal) {
  const int width = M - 1;
  Table A, B;
  Cell g[18][12];
  bool ban[18][12] = {};
  // The only required positive label is the one at (2,0).
  // Corner (row i, column j) stands for (2*j, 2*i-B) in the slanted frame.
  for (int j = 1; j <= width; j++)
    for (int y = 0; y < len; y++) {
      auto &p = g[y + 1][j];
      if (j == 1 && y <= root + 1)
        p.fixed = y == root ? K + 1 : 0;
      else
        p = {-1, 0, 1};
    }
  for (int i = 1; i <= root + 2; i++)
    ban[i][1] = true;
  if (flags & 4)
    ban[1][2] = true;
  if (flags & 1)
    ban[root + 3][1] = true;
  if (flags & 8)
    ban[1][M] = true;
  if (flags & 16)
    ban[len + 1][M] = true;
  if (flags & 2) {
    ban[root][2] = true;
    ban[root + 2][2] = true;
    g[root + 2][2] = Cell{};
  }

  // A free site of label k needs a compatible site of label k+1.
  for (int k = K; k >= 1; k--)
    for (int i = 1; i <= len; i++)
      for (int j = 1; j <= width; j++) {
        auto &p = g[i][j];
        if (p.fixed >= 0)
          continue;
        // Either d=3 cell forces (4,0), when present, to be at d=4.
        if (i == root + 1 && j == 2 && k != K)
          continue;
        for (int a = i; a <= i + 1; a++)
          for (int b = j; b <= j + 1; b++)
            if (!ban[a][b]) {
              bool ok = true, can = false;
              for (int x = a - 1; x <= a; x++)
                for (int y = b - 1; y <= b; y++) {
                  auto &q = g[x][y];
                  if (q.fixed > 0 && q.fixed != k && q.fixed != k + 1)
                    ok = false;
                  if ((x != i || y != j) &&
                      (q.fixed == k + 1 || ((q.domain >> (k + 1)) & 1)))
                    can = true;
                }
              if (ok && can)
                p.domain |= 1 << (k);
            }
      }
  // Suffix bound: could the face score even if its four labels
  // could be chosen separately from those of all the other faces?
  int rest[18][12] = {}, total = 0;
  for (int i = len + 1; i; i--)
    for (int j = M; j; j--) {
      rest[i][j] = total;
      bool viable = !ban[i][j], one = false;
      for (int x = i - 1; x <= i; x++)
        for (int y = j - 1; y <= j; y++) {
          auto &q = g[x][y];
          if (q.fixed > 1)
            viable = false;
          if (q.fixed == 1 || (q.domain & 2))
            one = true;
        }
      total += viable && one;
    }
  for (int i = 0; i <= len; i++)
    for (int j : {3, 4, 6, 7})
      assert(g[i][j].fixed < 12 && g[i][j].domain < 4096);
  for (int i = 1; i <= len; i++)
    for (int j = 7; j <= width; j++)
      assert(g[i][j].domain <= 255);
  Look L[3];
  load(len);
  Strip t{len, g, ban};
  for (int p = 0; p < 3; p++)
    L[p].build(t, p);
  A.clear();
  A.add(0, 1);
  size_t peak = 0, visits = 0;

  for (int i = 0; i <= len + 1; i++)
    for (int j = 0; j <= M; j++) {
      bool estimate = i >= 1 && i <= len;
      if (estimate && j == 0) {
        for (int a = 0; a < 3; a++)
          L[a].init(t, a, i);
      }
      // At a strip boundary, do both transitions before merging states.
      int end = (j == 3 || j == 6 || j == width) ? j + 1 : j;
      B.clear();
      Filter tables[12];
      int start = j;
      for (int j = start; j <= end; j++) {
        auto &ok = tables[j];
        ok.init();
        auto dom = [&](int i, int j) {
          auto &u = g[i][j];
          return u.fixed < 0 ? u.domain : 1 << u.fixed;
        };
        for (int x = 1; x <= 13; x++)
          for (int y = 0; y <= 13; y++) {
            if (i && j < M && !ban[i][j + 1])
              for (int z = 0; z <= 13; z++)
                ok.last[x][y][z] = promises(x, 1 << y, 1 << z, dom(i, j + 1));
            if (i && i <= len && j >= 2) {
              if (!ban[i + 1][j - 1])
                ok.side[0][x][y] =
                    promises(x, 1 << y, dom(i + 1, j - 2), dom(i + 1, j - 1));
              if (!ban[i + 1][j])
                ok.side[1][x][y] =
                    promises(x, 1 << y, dom(i + 1, j - 1), dom(i + 1, j));
            }
          }
      }
      // a b    pa is carried separately from the row. Once a's two
      // c d    roles are complete, b becomes the next carried corner.
      auto walk = [&](auto &&self, U key, int val, int j) -> void {
        auto &ok = tables[j];
        auto &s = g[i][j];
        int pa = code(key, 12), pb = code(key, j),
            pc = j ? code(key, j - 1) : 3;
        int a = i && j ? g[i - 1][j - 1].label(pa) : 0,
            b = i ? g[i - 1][j].label(pb) : 0,
            c = j ? g[i][j - 1].label(pc) : 0;
        int e = i && j < M ? g[i - 1][j + 1].label(code(key, j + 1)) : 0;
        int left =
            i && j >= 2 && i <= len ? g[i][j - 2].label(code(key, j - 2)) : 0;
        for (int mask = s.domain; mask; mask &= mask - 1) {
          int u = __builtin_ctz(mask), d = s.fixed < 0 ? u : s.fixed;
          int lb = pb, lc = pc, pd = 4 * u + (d ? s.flags : 3), value = val;
          U z = key;
          if (i && j) {
            Face f = ban[i][j] ? Face{} : face(a, b, c, d);
            if (((pa | f.flags(a)) & 3) != 3)
              continue;
            lb |= f.flags(b);
            lc |= f.flags(c);
            pd |= f.flags(d);
            value += f.score;
            if (value - 1 + rest[i][j] < goal)
              continue;
            if (j == M && (lb & 3) != 3)
              continue;
            if (i == len + 1 && (lc & 3) != 3)
              continue;
            z = put(z, j - 1, i == len + 1 ? 0 : lc);
          }
          if (i && j < M && b && (lb & 3) != 3 &&
              (!(lb & 3) || ((lb | ok.last[b][d][e]) & 3) != 3))
            continue;
          if (i && i <= len && j >= 2 && c &&
              !ok.feasible[lc & 3][ok.side[0][c][left]][ok.side[1][c][d]])
            continue;
          z = put(z, 12, j == M ? 0 : lb);
          z = put(z, j, pd);
          if (estimate && L[0].bound(z, 0, j) + L[1].bound(z, 3, j) +
                                  L[2].bound(z, 6, j) + Scale * (value - 1) <
                              Scale * goal)
            continue;
          if (j == end)
            B.add(z, value);
          else
            self(self, z, value, j + 1);
        }
      };
      for (unsigned num = 0; num < slots / 64; num++)
        for (U set = A.bits[num]; set; set &= set - 1) {
          unsigned idx = 64 * num + __builtin_ctzll(set);
          U key = A.data[idx] - 1;
          int val = A.scores[idx];
          walk(walk, key, val, j);
        }
      j = end;
      visits += A.count;
      peak = max(peak, B.count);
      swap(A, B);
      if (!A.count) {
        cout << " empty " << i << " " << j << " peak " << peak << " visited "
             << visits << " upper " << goal - 1 << endl;
        return;
      }
    }
  int best = 0;
  for (unsigned j = 0; j < slots; j++)
    if (A.data[j])
      best = max(best, int(A.scores[j]) - 1);
  assert(best >= goal);
  cout << " survives " << best << " peak " << peak << " visited " << visits
       << endl;
}
int main() {
  int w, b, c, d, h, f;
  cin >> w >> b >> c >> d >> h >> f >> capacity;
  assert(cin && (w == 20 || w == 22) && b >= 8 && c >= 8 && b + c <= 34 &&
         !(b % 2) && !(c % 2));
  assert(d >= w - 1 && d <= 27 && d % 2 && 0 <= h && h < 32 && 0 < f &&
         f < 127);
  assert(10 <= capacity && capacity <= 28);
  slots = 1u << capacity;
  M = w / 2;
  cout << w << " " << b << " " << c << " " << d << " " << h << " " << f;
  solve((b + c) / 2 - 1, b / 2 - 1, (d - 3) / 2, h, f);
}
