// Exact finite problems for nested squares. All distances below are in mesh
// steps.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <vector>
#ifdef NDEBUG
#error Compile with assertions.
#endif
using namespace std;
using Mask = uint32_t;

Mask expand(Mask a, int n) {
  Mask b = 0;
  for (int i = 0; i < n; i++) {
    b |= (a & ((Mask(1) << n) - 1)) << (i * (n + 1));
    a >>= n;
  }
  b |= b << 1;
  return b | (b << (n + 1));
}

// Minimum number of edges from one root down to the prescribed last level.
vector<uint8_t> step(const vector<uint8_t> &cost, int n) {
  assert(n >= 1 && n <= 4 && cost.size() == (1u << (n * n)));
  unsigned B = (n + 1) * (n + 1);
  vector<uint8_t> a(1u << B, 127);
  for (Mask i = 0; i < cost.size(); i++) {
    Mask j = expand(i, n);
    a[j] = min(a[j], cost[i]);
  }
  // Allow any subset of the positions reached from the parent set.
  for (unsigned b = 1; b < a.size(); b *= 2)
    for (unsigned p = 0; p < a.size(); p += b * 2)
      for (unsigned j = p; j < p + b; j++)
        a[j] = min(a[j], a[j + b]);
  for (Mask i = 0; i < a.size(); i++) {
    assert(a[i] <= 30);
    a[i] += __builtin_popcount(i);
  }
  return a;
}

struct Best {
  int x = 0, y = 0;
  Mask w = 0;
  void accept(int u, int v, Mask s) {
    if (!y || x * v > u * y) {
      x = u;
      y = v;
      w = s;
    }
  }
};

// Split up to five rows into a top half and a bottom half. Precompute
// the expanded cells for each half. A leaf covers an m by m square.
struct Area {
  vector<uint64_t> top, bottom;
  unsigned low;
  Area(int n, int m) {
    assert(n <= 5 && m >= 1 && m + n - 1 <= 8);
    int width = m + n - 1;
    auto fill = [&](int j, int v) {
      vector<uint64_t> u(1 << v);
      for (unsigned b = 1; b < u.size(); b++) {
        int z = j + __builtin_ctz(b);
        uint64_t r = 0;
        for (int y = z / n; y < z / n + m; y++)
          r |= ((uint64_t(1) << m) - 1) << (y * width + z % n);
        u[b] = u[b & (b - 1)] | r;
      }
      return u;
    };
    low = n * n / 2;
    top = fill(0, low);
    bottom = fill(low, n * n - low);
  }
  int operator()(Mask a) const {
    return __builtin_popcountll(top[a & ((1u << low) - 1)] | bottom[a >> low]);
  }
};

int main() {
  vector<uint8_t> cost = {0, 0};
  array<Best, 5> cap{};
  cout << "mesh depth masks  fixed L/A witness  best (L+2s)/A so far\n";
  for (int d = 0; d <= 4; d++) {
    if (d)
      cost = step(cost, d);
    for (int m = 1; m <= 4; m++) {
      Area area(d + 1, m);
      Best fixed;
      for (Mask a = 1; a < cost.size(); a++) {
        int u = area(a);
        fixed.accept(m * cost[a], u, a);
        cap[m].accept(m * (cost[a] + 2 * (m + d)), u, a);
      }
      assert(fixed.x * cap[m].y <= cap[m].x * fixed.y);
      assert(4 * cap[m].x >= 7 * cap[m].y);
      int gap = cap[m].x * fixed.y - fixed.x * cap[m].y;
      assert(int64_t(gap) * gap * (m + d) <=
             4LL * fixed.y * fixed.y * cap[m].y * cap[m].y * m);
      cout << m << " " << d << " " << cost.size() - 1 << "  " << fixed.x << "/"
           << fixed.y << " 0x" << hex << fixed.w << dec << "  " << cap[m].x
           << "/" << cap[m].y << "\n";
    }
  }
}
