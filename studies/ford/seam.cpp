#include "rows.h"
#include <map>

constexpr int countMax = 1 << 18;
vector<int> listByLabel[countMax];
unordered_map<unsigned, unsigned> refs;
vector<Row> records;
int top[2 * K];
// (left new, right new, P, first three middle labels) -> max O+d+1.
// At an absolute maximum neither half can gain a new site, so discarding
// points dominated in O+d at the same M preserves this projection.
map<array<int, 6>, int> paths;
long long calls[3], hits, links;
// For x processed middle labels, all but the last have final flags.
constexpr int width = 1 << 10;
using Set = bitset<width>;
Set upper[width];
vector<Set> prefix[6];
// prefix[p][word][f] tests whether the first p+1 labels
// can occur on the left with compatible roles for the first p.
// The sixth label is finalized only at the last face.
void indexLeft() {
  for (int m = 0; m < width; m++)
    for (int q = 0; q < width; q++)
      if ((q & m) == m)
        upper[m].set(q);
  for (int p = 0; p < 6; p++)
    prefix[p].resize(1 << (3 * (p + 1)));
  for (auto &r : records) {
    int labels = r.k >> 12, sf = r.k & 4095;
    for (int p = 0; p < 6; p++) {
      int word = labels & ((1 << (3 * (p + 1))) - 1);
      int miss = (~sf) & ((1 << (2 * p)) - 1);
      prefix[p][word] |= upper[miss];
    }
  }
}
inline void meet(const Row &l, const Row &r, int gain) {
  for (int i = 0; i < K && l.a[i]; i++) {
    if (i + 1 < K && l.a[i] == l.a[i + 1])
      continue;
    int u = l.a[i] - 1;
    for (int j = 0; j < K && r.a[j]; j++) {
      if (j + 1 < K && r.a[j] == r.a[j + 1])
        continue;
      int v = r.a[j] + gain - 1;
      top[i + j] = max(top[i + j], u + v + 1);
      if (i + j == 69) {
        int p = (r.k >> 2) & 15, word = l.k >> 12;
        int &best =
            paths[{i, j, p, word & 7, (word >> 3) & 7, (word >> 6) & 7}];
        best = max(best, u + v + 1);
      }
    }
  }
}
template <int pass> void savePart(const Row &b, int labels, int sf, int g) {
  if constexpr (pass == 1) {
    unsigned z = (labels << 12) | sf;
    auto [it, first] = refs.emplace(z, records.size());
    if (first) {
      listByLabel[labels].push_back(records.size());
      records.push_back({z, {}});
    }
    enlarge(records[it->second].a, b.a, g);
  } else {
    hits++;
    for (int id : listByLabel[labels]) {
      const auto &r = records[id];
      if (((r.k & 4095) | sf) != 4095)
        continue;
      links++;
      meet(r, b, g);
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
    calls[pass]++;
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
        if constexpr (right)
          if (!prefix[x - 9][next][sf])
            continue;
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
int main(int argc, char **argv) {
  assert(argc == 4);
  string mode = argv[3];
  bool onlyNew = mode == "new";
  assert(onlyNew || mode == "straight" || mode == "bend");
  auto left = readAll(argv[1]), right = readAll(argv[2]);
  // With no lower bound on old+D, keep only max M. All seam
  // faces are old. The seam gains will then be ignored.
  if (onlyNew)
    for (auto p : {&left, &right})
      for (auto &r : *p)
        for (auto &v : r.a)
          if (v)
            v = 1;
  refs.reserve(3000000);
  records.reserve(3200000);
  for (auto &b : left)
    scan<1>(b);
  cout << "left " << calls[1] << " records " << records.size() << " time "
       << double(clock()) / CLOCKS_PER_SEC << endl;
  refs.clear();
  indexLeft();
  for (auto &b : right)
    if (onlyNew || bool(b.k & 63) == (mode == "bend"))
      scan<2>(b);
  cout << "right " << calls[2] << " hits " << hits << " links " << links
       << " time " << double(clock()) / CLOCKS_PER_SEC << endl;
  // top[m] is now 1 + max(old+D) for at least m new terminals.
  for (int m = 2 * K - 2; m >= 0; m--)
    top[m] = max(top[m], top[m + 1]);
  for (int m = 0; m < 2 * K && top[m]; m++) {
    if (onlyNew) {
      if (m + 1 == 2 * K || !top[m + 1])
        cout << "limit " << m << endl;
    } else
      cout << m << " " << 132 - top[m] << "\n";
  }
  assert(top[0]);
  if (!onlyNew)
    for (auto [key, value] : paths) {
      cout << "path";
      for (int v : key)
        cout << " " << v;
      cout << " " << 132 - value << "\n";
    }
}
