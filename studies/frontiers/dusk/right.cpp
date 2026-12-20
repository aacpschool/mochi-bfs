#include "grid.h"
#include <cstring>
// Columns x=8..15, in each of them faces y=10..2. Slot 0 is the
// departing upper-left corner. Slots 1..8 are the staircase, and
// bits 60..61 keep the two roles of the fixed y=1 corner.
int get(U k, int j) { return k >> (6 * j) & 63; }
U put(U k, int j, int v) { return k ^ (U(v ^ get(k, j)) << (6 * j)); }

bool up(int x, int y) { return !y || y == x || y == x + 1; }
static bool down(int x, int y) { return !y || y == x - 1; }
static bool twoLeft(int v, int a, int b) {
  int t = v >> 2;
  switch (v & 3) {
  case 3:
    return true;
  case 1:
    return down(t, a) || down(t, b);
  case 2:
    return up(t, a) || up(t, b);
  default:
    return (up(t, a) && down(t, b)) || (up(t, b) && down(t, a));
  }
}
static bool oneLeft(int v, int a, int b) {
  int t = v >> 2;
  switch (v & 3) {
  case 3:
    return true;
  case 1:
    return down(t, a) && down(t, b);
  case 2:
    return up(t, a) && up(t, b);
  default:
    return false;
  }
}
Board g;
int kind[16][11] = {};
int tail[16];
// y=1 is fixed by the join. Every possible label is tried at the other corners.
int mask(int i, int j) {
  int x = i + 7, y = 10 - j;
  if (j == 9)
    return 1 << tail[x];
  if (x == 15)
    return 1;
  return g.site[x][y].mask;
}
bool ban(int i, int j) { return i == 1 && j >= 8; }
int gain(int i, int j) { return kind[i + 7][11 - j]; }
int getlo(int k) { return k ? k : 100; }
using By = unsigned char;
using Vec = vector<By>;
inline int crush(int v) { return (v + 1) / 2; }
inline int digit(int h, int ok) { return h ? h >= 3 ? 5 : h * 2 - ok : 0; }
inline int unit(int x) { return digit(x >> 2, x & 1); }
// Relaxation for remaining new sites. Digits are empty, 1 with or
// without a predecessor, 2 with or without a predecessor, and >=3.
// Forget all private successors and both requirements on the final seam.
// Each entry is zero for impossible, or 1 + the best remaining new count.
struct Backward {
  const int W = 9;
  int dim[16], size, tmp;
  Vec old0, new0;
  Vec bound[9][10];
  int code(U k) const {
    int n = unit(get(k, 0));
    for (int j = 1; j < W; j++)
      n = n * 6 + unit(get(k, j));
    return n;
  }
  void face(int i, int j) {
    bool first = j == 1, bot = j == W;
    // The two adjacent digits to update are surrounded by a prefix
    // (reps choices) and suffix (stride choices). The extra digit A
    // gets replaced by P, except at the boundary.
    int stride = dim[max(0, W - 1 - j)], reps = dim[max(0, j - 2)],
        dx = stride * (first || bot ? 6 : 36);
    int m = mask(i, j);
    int opt = (m & 7) | ((m & ~7) ? 8 : 0);
    for (int a = 0; a < (first ? 1 : 6); a++)
      for (int b = 0; b < (bot ? 1 : 6); b++)
        for (int c = 0; c < (first ? 1 : 6); c++) {
          int in = a * tmp + (bot ? c : 6 * c + b) * stride;
          int f = crush(a), g = bot ? tail[i + 6] : crush(b), h = crush(c);
          int out[4], resc[4], num = 0;
          for (int tt = opt; tt; tt &= tt - 1) {
            int t = __builtin_ctz(tt);
            int hi = max({f, g, h, t}),
                lo = min({getlo(f), getlo(g), getlo(h), getlo(t)});
            int up = ban(i, j) || hi != lo + 1 ? -1 : lo,
                score = !ban(i, j) && hi == 1 && !gain(i, j);
            if (a && !(a & 1) && f != up)
              continue;
            int x = b - ((b & 1) == 0 && g == up),
                y = c - ((c & 1) == 0 && h == up), z = digit(t, t == up);
            out[num] = (bot ? 0 : x) * tmp + (bot ? y : 6 * y + z) * stride;
            resc[num] = score;
            num++;
          }
          for (int t0 = 0; t0 < reps; t0++) {
            auto *p = new0.data() + in + t0 * dx;
            const auto *q = old0.data() + t0 * dx;
            if (!num) {
              memset(p, 0, stride);
              continue;
            }
            for (int l = 0; l < num; l++) {
              const By *u = q + out[l];
              int h = resc[l];
              if (!l) {
                if (!h) {
                  memcpy(p, u, stride);
                  continue;
                }
                for (int ii = 0; ii < stride; ii++)
                  p[ii] = u[ii] + (u[ii] > 0);
              } else {
                if (h)
                  for (int ii = 0; ii < stride; ii++)
                    p[ii] = max<int>(p[ii], u[ii] + (u[ii] > 0));
                else
                  for (int ii = 0; ii < stride; ii++)
                    p[ii] = max(p[ii], u[ii]);
              }
            }
          }
        }
    swap(old0, new0);
  }
  void run() {
    dim[0] = 1;
    for (int j = 1; j <= W; j++)
      dim[j] = dim[j - 1] * 6;
    size = dim[W];
    tmp = dim[W - 1];
    old0.resize(size);
    new0.resize(size);
    fill(old0.begin(), old0.begin() + tmp, 1);
    for (int i = 8; i >= 1; i--)
      for (int j = W; j >= 1; j--) {
        bound[i][j] = old0;
        face(i, j);
      }
  }
} rev;
int main(int argc, char **argv) {
  assert(argc == 3);
  g.read();
  int n;
  bool bare;
  cin >> bare >> n;
  assert(g.part && g.r == 7 && !bare && g.site[7][4].mask == 1);
  for (int l = 0; l < n; l++) {
    int x, y, t;
    cin >> x >> y >> t;
    assert(cin && t == 1);
    kind[x][y] = t;
  }
  tail[8] = tail[12] = 2;
  tail[14] = atoi(argv[2]);
  assert(tail[14] == 0 || tail[14] == 1);
  // The only private successor of (8,1) must use the face (9,2).
  // No k>1 at (8,2) or (9,2) is compatible with it.
  assert((g.site[8][2].mask & 3) == 3 && (g.site[9][2].mask & 3) == 3);
  g.site[8][2].mask = g.site[9][2].mask = 3;
  rev.run();
  Table A(1 << 23), B(1 << 23);
  ifstream f(argv[1], ios::binary);
  assert(f);
  U cut;
  Pack r;
  int cup = 0, lo = 36;
  while (readRow(f, cut, r)) {
    assert(f && r && !(cut >> 30));
    U k = 0;
    for (int j = 1; j <= 8; j++) {
      int y = 10 - j;
      int v = y >= 5 ? ((cut >> (6 * (y - 5))) & 63) : y == 3 ? 39 : 3;
      k = put(k, j, v ? v : 3);
    }
    int b = rev.old0[rev.code(k)];
    if (!b)
      continue;
    cup = max(cup, b - 1 + fresh(r));
    if (b - 1 + fresh(r) >= lo)
      A.add(k, r);
  }
  assert(cup >= lo);
  int peak = A.count;
  long long visits = 0;
  for (int i = 1; i <= 8; i++)
    for (int j = 1; j <= 9; j++) {
      bool last = i == 8, bot = j == 9;
      int opt = mask(i, j);
      visits += A.count;
      A.each([&](U k, Pack val) {
        int a = j == 1 ? 3 : get(k, 0),
            p = bot ? 4 * tail[i + 6] + (k >> 60) : get(k, j),
            q = j == 1 ? 3 : get(k, j - 1);
        int f = a >> 2, g = p >> 2, h = q >> 2;
        if (!oneLeft(a, g, h))
          return;
        int prev = j <= 2 ? 0 : get(k, j - 2) >> 2,
            next = j >= 8 ? tail[i + 6] : get(k, j + 1) >> 2;
        for (int s = opt; s; s &= s - 1) {
          int t = __builtin_ctz(s);
          if (i == 1 && j == 8 && h == 9 && t)
            continue;
          Face u = ban(i, j) ? Face{} : match(f, g, h, t);
          if (((a | u.flags(f)) & 3) != 3)
            continue;
          // Both 2s on the seam still need private successors. Give the
          // last 1 both roles for free even when the seam alone cannot.
          int x = p | u.flags(g), y = q | u.flags(h),
              z = 4 * t + (bot      ? t == 2 ? 1 : 3
                           : t == 9 ? 3
                                    : 0);
          z |= u.flags(t);
          if (bot ? (x & 3) != 3 : !oneLeft(x, next, t))
            continue;
          if (j != 1 && (last ? (y & 3) != 3 : !twoLeft(y, prev, t)))
            continue;
          U v = put(k, 0, bot ? 0 : x);
          if (!bot)
            v = put(v, j, z);
          if (j > 1)
            v = put(v, j - 1, y);
          if (bot)
            v = (v & ((U(1) << 60) - 1)) + (U(z & 3) << 60);
          Pack sc = u.score ? increase(val, !gain(i, j)) : val;
          int b = rev.bound[i][j][rev.code(v)];
          if (b && fresh(sc) + b - 1 >= lo)
            B.add(v, sc);
        }
      });
      swap(A, B);
      peak = max(peak, A.count);
    }
  int best36 = -1, best37 = -1;
  A.each([&](U, Pack v) {
    eachPoint(v, [&](int old, int m) {
      if (m >= 36)
        best36 = max(best36, old);
      if (m >= 37)
        best37 = max(best37, old);
    });
  });
  cout << best36 << " " << best37 << " " << peak << " " << visits << endl;
}
