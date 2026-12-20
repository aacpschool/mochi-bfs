#include "rows.h"
constexpr int countMax = 1 << 18;
vector<int> listByLabel[countMax];
unordered_map<unsigned, unsigned> refs;
vector<Row> records;
int bestOld[2 * K];
long long calls[3], hits, links;
// For x processed middle labels, all but the last have final flags.
constexpr int width = 1 << 10;
using Set = bitset<width>;
Set upper[width];
vector<Set> prefix[6];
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
      bestOld[i + j] = max(bestOld[i + j], u + v + 1);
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
  } else if constexpr (pass == 2) {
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
  assert(argc == 4 &&
         (string(argv[3]) == "bend" || string(argv[3]) == "straight"));
  auto left = readAll(argv[1]), right = readAll(argv[2]);
  refs.reserve(3000000);
  records.reserve(3200000);
  for (auto &b : left)
    scan<1>(b);
  cout << "left " << calls[1] << " records " << records.size() << " time "
       << double(clock()) / CLOCKS_PER_SEC << endl;
  refs.clear();
  indexLeft();
  for (auto &b : right)
    if (bool(b.k & 63) == (string(argv[3]) == "bend"))
      scan<2>(b);
  cout << "right " << calls[2] << " hits " << hits << " links " << links
       << " time " << double(clock()) / CLOCKS_PER_SEC << endl;
  for (int n = 2 * K - 2; n >= 0; n--)
    bestOld[n] = max(bestOld[n], bestOld[n + 1]);
  for (int n = 0; n < 2 * K && bestOld[n]; n++)
    cout << n << " " << bestOld[n] - 1 << "\n";
}
