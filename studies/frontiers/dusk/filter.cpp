#include "rows.h"
// Join only the end of the two curves. Keep the case and boundary
// on each side so they can be reused when changing the score.
struct Item {
  U key;
  int v, fl, base;
};
vector<Item> p[1 << 18];
int c, m, rr, lim;
template <int pass> void savePart(const Row &b, int labels, int sf, int g) {
  if constexpr (pass == 1) {
    p[labels].push_back({b.k, b.a[m] - 1 + g, sf, b.a[m] - 1});
  } else {
    int q = b.a[68 - m] - 1 + g;
    for (auto x : p[labels]) {
      if ((x.fl | sf) != 4095)
        continue;
      int z = x.v + q;
      if (z < lim)
        continue;
      cout << c << " " << rr << " " << m << " " << x.key << " " << b.k << " "
           << labels << " " << x.base << " " << x.v - x.base << " " << q - g
           << " " << g << "\n";
    }
  }
}
int cap(int x) { return x == 15 ? 0 : min(7, 9 - max(2, x - 9)); }
template <int pass> void scan(const Row &b) {
  constexpr bool right = pass == 2;
  constexpr int start = right ? 8 : 9;
  int a[16] = {}, done[16] = {};
  U z = b.k;
  for (int x = start; x <= 14; x++, z >>= 6) {
    a[x] = (z & 63) >> 2;
    done[x] = a[x] ? z & 3 : 3;
  }
  // Behind x, flags holds the roles of completed middle corners.
  // For x-1, got and own are the roles of its middle and side corners.
  auto dfs = [&](auto &&self, int x, int prev, int got, int own, int labels,
                 int flags, int gain) -> void {
    for (int k = 0; k <= cap(x); k++) {
      Face f = match(a[x - 1], prev, a[x], k);
      if ((own | f.flags(a[x - 1])) != 3)
        continue;
      int sf = flags;
      if (x >= 10)
        sf |= (got | f.flags(prev)) << (2 * (x - 10));
      int g = gain + f.score;
      if (x < 15) {
        int h = done[x] | f.flags(a[x]);
        if (!h)
          continue;
        int next = labels | (k << (3 * (x - 9)));
        self(self, x + 1, k, f.flags(k), h, next, sf, g);
      } else
        savePart<pass>(b, labels, sf, g);
    }
  };
  if (right)
    dfs(dfs, 9, 0, 3, done[8], 0, 0, 0);
  else
    for (int k = 0; k <= cap(9); k++)
      dfs(dfs, 10, k, 0, done[9], k, 0, 0);
}

void extract(bool focus) {
  for (int right = 0; right <= int(!focus); ++right) {
    int low = focus ? 32 : (right ? 34 : 31);
    for (int group = 0; group < 3; ++group) {
      if (focus && group != 1)
        continue;
      string name =
          focus ? "halffocus81"
                : (right ? "halfnormal7" : "halfbend8") + to_string(group);
      for (auto &b : readAll(name.c_str())) {
        // P is positive, by the straight-path bound of 094.
        if (right && !(b.k & 63))
          continue;
        if (!focus)
          assert(!b.a[low + 4]);
        if (!b.a[low])
          continue;
        if (focus)
          cout << 32 << " " << group << " " << b.k << " " << int(b.a[32]) - 1;
        else {
          cout << right << " " << group << " " << b.k;
          for (int i = low; i < low + 4; i++)
            cout << " " << int(b.a[i]) - 1;
        }
        cout << "\n";
      }
    }
  }
}

int main(int argc, char **argv) {
  assert(argc == 2);
  string op = argv[1];
  if (op == "extract" || op == "left") {
    extract(op == "left");
    return 0;
  }
  assert(op == "both" || op == "count");
  bool focus = op == "count";
  vector<Row> left[3], right[3];
  int side, group;
  while (cin >> side >> group) {
    int start = side == 0 ? 31 : side == 1 ? 34 : 32;
    assert((side == 0 || side == 1 || side == 32) && group >= 0 && group < 3);
    Row a{};
    cin >> a.k;
    assert(cin && !(a.k >> (side == 1 ? 42 : 36)));
    for (int j = 0; j < (side == 32 ? 1 : 4); j++) {
      int v;
      cin >> v;
      assert(cin && v >= -1 && v < 255);
      a.a[start + j] = v + 1;
    }
    if (side == 1)
      right[group].push_back(a);
    else if ((side == 32) == focus)
      left[group].push_back(a);
  }
  assert(cin.eof());
  // O>=31 implies O+d>=35. After recounting L, O+d_R>=33.
  lim = focus ? 33 : 35;
  for (c = 0; c < 3; c++)
    for (m = 31; m <= 34; m++) {
      if (focus && (m != 32 || c != 1))
        continue;
      for (auto &v : p)
        v.clear();
      for (auto &x : left[c])
        if (x.a[m])
          scan<1>(x);
      for (rr = 0; rr < 3; rr++) {
        if (focus && rr != 1)
          continue;
        for (auto &x : right[rr])
          if (x.a[68 - m])
            scan<2>(x);
      }
    }
}
