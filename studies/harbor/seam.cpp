#include "grid.h"
#include <iomanip>
#include <set>
#include <unordered_map>

// Case u + 4*d, with u and d the upper/lower branches (0, outer,
// inner, both). Retain the four top choices separately up to the join.
using Scores = array<unsigned char, 12>;
struct Row {
  U k;
  Scores v;
};
const int target = 133; // Each side's value includes a sentinel offset of one.
// Add c(a)+c(b) to the two scores. A value above 131 then means
// that this pair did better than its fixed-L22 reference.
constexpr int charge[12] = {0, 1, 1, 1, 2, 3, 3, 3, 2, 3, 3, 4};
int maximum(const Scores &v) { return *max_element(v.begin(), v.end()); }
vector<Row> load(const char *path, int side) {
  ifstream f(path, ios::binary);
  assert(f);
  vector<pair<U, Pack>> all;
  U z;
  Pack v;
  while (readRow(f, z, v)) {
    int d = z >> 62;
    U k = z & ((U(1) << 62) - 1);
    assert(k < (U(1) << (6 * (6 + side))));
    all.emplace_back((k << 2) | d, v);
  }
  sort(all.begin(), all.end());
  vector<Row> rows;
  for (auto [key, p] : all) {
    U k = key >> 2;
    if (rows.empty() || rows.back().k != k)
      rows.push_back({k, {}});
    for (int u = 0; u < 4; u++)
      if (int score = lane(p, u)) {
        int d = key & 3, code = u + (d == 3 ? 10 : 4 * d);
        assert(!(d & u & 2) && code < 12);
        rows.back().v[code] =
            max<int>(score + charge[code], rows.back().v[code]);
      }
  }
  return rows;
}
int prefix[7][1 << 18];
vector<int> bucket[1 << 18];
unordered_map<unsigned, int> table;
vector<Row> records;
int rough;
int bestPair[12][12];
set<int> midline[12][12];
long long steps[3], matched;
void add(int labels, int flags, const Scores &v, int gain) {
  unsigned z = (labels << 12) | flags;
  auto [it, unique] = table.emplace(z, int(records.size()));
  if (unique) {
    bucket[labels].push_back(records.size());
    records.push_back({z, {}});
  }
  auto &row = records[it->second];
  for (int j = 0; j < 12; j++)
    if (v[j])
      row.v[j] = max<int>(row.v[j], v[j] + gain);
}
int cap(int x) { return x == 15 ? 0 : min(7, 9 - max(2, x - 9)); }

// mode 0: first bound the entire right edge without any help required
// from the middle line. mode 1: list the left. mode 2: join the right.
template <int mode> void scan(const Row &b) {
  constexpr bool right = mode != 1;
  constexpr int start = right ? 8 : 9;
  int a[16] = {}, done[16] = {}, suffix[17] = {};
  U z = b.k;
  for (int x = start; x <= 14; x++, z >>= 6) {
    a[x] = (z & 63) >> 2;
    done[x] = a[x] ? z & 3 : 3;
  }
  for (int x = 15; x > start; x--)
    suffix[x] = suffix[x + 1] + (a[x - 1] < 2 && a[x] < 2);
  int score = maximum(b.v);
  auto dfs = [&](auto &&self, int x, int prev, int got, int own, int labels,
                 int flags, int gain) -> void {
    steps[mode]++;
    int other = mode == 2 ? prefix[x - 9][labels] : rough;
    if (mode == 0 ? score + gain + suffix[x] <= rough
                  : score + gain + suffix[x] + other < target)
      return;
    for (int k = 0; k <= cap(x); k++) {
      int next = labels;
      if (x < 15)
        next |= k << (3 * (x - 9));
      if (mode == 2 && x < 15 && !prefix[x - 8][next])
        continue;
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
        self(self, x + 1, k, f.flags(k), h, next, sf, g);
      } else if (mode == 0)
        rough = max(rough, score + g);
      else if (score + g + other >= target) {
        if (mode == 1)
          add(labels, sf, b.v, g);
        else
          for (int id : bucket[labels]) {
            const auto &r = records[id];
            if (((r.k & 4095) | sf) != 4095)
              continue;
            matched++;
            for (int l = 0; l < 12; l++)
              if (r.v[l])
                for (int q = 0; q < 12; q++)
                  if (b.v[q]) {
                    int value = r.v[l] + b.v[q] + g - 2;
                    bestPair[l][q] = max(bestPair[l][q], value);
                    if (value > 131)
                      midline[l][q].insert(labels);
                  }
          }
      }
    }
  };
  if (right)
    dfs(dfs, 9, 0, 3, done[8], 0, 0, 0);
  else
    for (int k = 0; k <= cap(9); k++)
      dfs(dfs, 10, k, 0, done[9], k, 0, 0);
}
int main(int argc, char **argv) {
  assert(argc == 3);
  auto right = load(argv[2], 1), left = load(argv[1], 0);
  cout << "keys " << left.size() << " " << right.size() << endl;
  for (auto &b : right)
    scan<0>(b);
  cout << "right cap " << rough - 1 << " steps " << steps[0] << endl;
  for (auto &b : left)
    scan<1>(b);
  cout << "left steps " << steps[1] << " records " << records.size() << endl;
  for (auto &b : records) {
    int mx = maximum(b.v);
    int lab = b.k >> 12;
    for (int i = 0; i <= 6; i++) {
      auto &u = prefix[i][lab & ((1 << (3 * i)) - 1)];
      u = max(u, mx);
    }
  }
  for (auto &b : right)
    scan<2>(b);
  cout << "right steps " << steps[2] << " matched " << matched << endl;
  for (int a = 0; a < 12; a++) {
    for (int b = 0; b < 12; b++)
      cout << setw(4) << bestPair[a][b];
    cout << endl;
  }

  for (int a = 0; a < 12; a++)
    for (int b = 0; b < 12; b++) {
      if (midline[a][b].empty())
        continue;
      cout << "gain " << a << " " << b;
      for (int v : midline[a][b]) {
        cout << ' ';
        for (int k = 0; k < 6; k++)
          cout << ((v >> (3 * k)) & 7);
      }
      cout << endl;
    }
}
