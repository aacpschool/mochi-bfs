// Read the exact X and R half tables of mist. Emit all ties, retaining labels.
#include "../mist/rows.h"
#include <set>
#include <tuple>

constexpr int low = 27, high = 34;
constexpr int firstRight = 30, lastRight = 37;
constexpr int done = 4095;
constexpr int sideBits = 1024;
constexpr int ceiling(int m) {
  return m == 64 ? 42 : m == 67 ? 33 : m == 68 ? 31 : m == 69 ? 25 : -1;
}
struct Partial {
  int flags;
  array<int, high - low + 1>
      score{}; // one plus best old count for each new threshold
};
vector<Partial> groups[1 << 18];
using Mask = bitset<sideBits>;
vector<Mask> possible[6];

// Enumerate the middle corners x=9..14. Horizontal coordinates are halved.
// The left half starts one face later. Its first middle corner has no
// earlier left face. Right-hand prefixes can skip incompatible left flags.
template <bool right, class Emit>
void visit(const Row &row, int force, Emit emit) {
  constexpr int start = right ? 8 : 9;
  int a[16] = {}, paid[16] = {};
  U z = row.k;
  for (int x = start; x <= 14; ++x, z >>= 6) {
    a[x] = (z >> 2) & 15;
    paid[x] = a[x] ? z & 3 : 3;
  }
  auto step = [&](auto &&self, int x, int prev, int from, int own, int word,
                  int roles, int score) -> void {
    if (x == 16) {
      emit(word, roles, score);
      return;
    }
    int hi = x == 15 ? 0 : min(7, 9 - max(2, x - 9));
    int lo = 0;
    if (force >= 0 && x < 15) {
      lo = hi = (force >> (3 * (x - 9))) & 7;
    }
    for (int value = lo; value <= hi; ++value) {
      Face face = match(a[x - 1], prev, a[x], value);
      if ((own | face.flags(a[x - 1])) != 3)
        continue;
      int h = roles;
      if (x >= 10)
        h |= (from | face.flags(prev)) << (2 * (x - 10));
      int u = word | (value << (3 * (x - 9)));
      if constexpr (right)
        if (x < 15 && !possible[x - 9][u][h])
          continue;
      int side = paid[x] | face.flags(a[x]);
      if (x < 15 && !side)
        continue; // only one face remains
      self(self, x + 1, value, face.flags(value), side, u, h,
           score + face.score);
    }
  };
  if constexpr (right)
    step(step, 9, 0, 3, paid[8], 0, 0, 0);
  else
    for (int k = 0; k <= 7; ++k)
      if (force < 0 || k == (force & 7))
        step(step, 10, k, 0, paid[9], k, 0, 0);
}

void prepare(const vector<Row> &left) {
  for (auto &r : left) {
    assert(!r.a[high + 1]);
    if (!r.a[low])
      continue;
    visit<false>(r, -1, [&](int word, int roles, int gain) {
      auto &rows = groups[word];
      auto f = find_if(rows.begin(), rows.end(),
                       [&](auto &q) { return q.flags == roles; });
      if (f == rows.end()) {
        rows.push_back({roles, {}});
        f = prev(rows.end());
      }
      for (int i = low; i <= high && r.a[i]; i++)
        f->score[i - low] = max(f->score[i - low], r.a[i] + gain);
    });
  }
  Mask covers[sideBits];
  for (int i = 0; i < sideBits; i++)
    for (int j = 0; j < sideBits; j++)
      if ((i & j) == i)
        covers[i].set(j);
  for (int p = 0; p < 6; p++)
    possible[p].resize(1 << (3 * (p + 1)));
  for (int word = 0; word < (1 << 18); word++) {
    for (auto &q : groups[word])
      for (int p = 0; p < 6; p++) {
        int w = word & ((1 << (3 * (p + 1))) - 1);
        int missing = (~q.flags) & ((1 << (2 * p)) - 1);
        possible[p][w] |= covers[missing];
      }
  }
}

string digits(U key, int n, int advance, int skip) {
  string out;
  for (int i = 0; i < n; i++, key >>= advance) {
    int d = (key & ((1 << advance) - 1)) >> skip;
    assert(d <= 7);
    out += char('0' + d);
  }
  return out;
}
int main(int argc, char **argv) {
  assert(argc == 3);
  auto left = readAll(argv[1]), right = readAll(argv[2]);
  prepare(left);
  // One record per compatible middle word, left roles, right labels
  // and score split. On a tie recover *all* contributing left labels.
  set<tuple<int, int, U, int, int, int, int>> want;
  for (auto &r : right) {
    assert(!r.a[lastRight + 1]);
    if (!r.a[firstRight] || !(r.k & 63))
      continue;
    visit<true>(r, -1, [&](int word, int flags, int gain) {
      for (const auto &q : groups[word])
        if ((flags | q.flags) == done) {
          for (int i = low; i <= high && q.score[i - low]; i++)
            for (int j = firstRight; j <= lastRight && r.a[j]; j++) {
              int o = ceiling(i + j);
              if (o < 0)
                continue;
              int a = q.score[i - low] - 1, b = r.a[j] - 1;
              assert(a + b + gain <= o);
              if (a + b + gain == o)
                want.emplace(word, q.flags, r.k & fixedLabels(), i, j, a, b);
            }
        }
    });
  }
  set<tuple<int, string, string, string, int, int, int, int>> out;
  for (auto item : want) {
    int word, flags, i, j, best, b;
    U key;
    tie(word, flags, key, i, j, best, b) = item;
    bool found = false;
    for (auto &r : left)
      if (r.a[i])
        visit<false>(r, word, [&](int w, int f, int gain) {
          assert(w == word);
          if (f != flags || r.a[i] - 1 + gain != best)
            return;
          found = true;
          out.emplace(i + j, digits(w, 6, 3, 0), digits(r.k, 6, 6, 2),
                      digits(key, 7, 6, 2), i, r.a[i] - 1, j, b);
        });
    assert(found);
  }
  for (auto [m, word, l, r, i, u, j, v] : out)
    cout << m << " " << word << " " << l << " " << r << " " << i << " " << u
         << " " << j << " " << v << "\n";
}
