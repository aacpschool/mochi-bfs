#include "window.h"
#include <fstream>
#include <iostream>
#include <string>
#include <unordered_map>
#include <vector>

namespace shade {
constexpr int side = 6 * 6 * 6 * 6;
constexpr int tri = side / 6;
int rev[side];
int digits[side][4];
struct Rule {
  Word shape;
  array<int, 4> key;
};
vector<Rule> rules;
unordered_map<Word, int> id;
vector<Int> prices(1);

Word three(int a, int b, int c) {
  Word z = 0;
  for (int row : {a, b, c})
    for (int t : digits[row])
      z = z * 8 + t;
  return z;
}
int band(int a, int b, int c) {
  Word p = min(three(a, b, c), three(rev[a], rev[b], rev[c]));
  Word q = min(three(c, b, a), three(rev[c], rev[b], rev[a]));
  if (p == q)
    return 0;
  const auto [it, fresh] = id.emplace(min(p, q), int(prices.size()));
  if (fresh)
    prices.push_back(0);
  return p < q ? it->second : -it->second;
}

void check(const array<int, 4> &r) {
  array<int, 4> c{};
  for (int i = 0; i < 4; ++i)
    for (int j = 0; j < 4; ++j)
      c[j] = c[j] * 6 + digits[r[i]][j];
  for (auto u : {r, c}) {
    if (u < r)
      return;
    reverse(u.begin(), u.end());
    if (u < r)
      return;
    for (int &x : u)
      x = rev[x];
    if (u < r)
      return;
    reverse(u.begin(), u.end());
    if (u < r)
      return;
  }
  Grid g;
  for (int i = 0; i < 4; ++i)
    for (int j = 0; j < 4; ++j)
      g.v[i][j] = digits[r[i]][j];
  if (!g.valid())
    return;
  rules.push_back({g.pack(),
                   {band(r[0], r[1], r[2]), band(r[3], r[2], r[1]),
                    band(c[0], c[1], c[2]), band(c[3], c[2], c[1])}});
}

void enumerate() {
  for (int i = 0; i < side; ++i) {
    int u = i;
    for (int j = 3; j >= 0; --j) {
      digits[i][j] = u % 6;
      rev[i] = rev[i] * 6 + u % 6;
      u /= 6;
    }
  }
  // Each pair of three-digit rows indexes a list of possible third rows.
  Grid g;
  vector<vector<int>> small(tri * tri);
  int squares = 0, strips = 0;
  for (int a = 0; a < tri; ++a)
    for (int b = 0; b < tri; ++b) {
      for (int j = 0; j < 3; ++j) {
        g.v[0][j] = digits[a][j + 1];
        g.v[1][j] = digits[b][j + 1];
      }
      for (int c = 0; c < tri; ++c) {
        for (int j = 0; j < 3; ++j)
          g.v[2][j] = digits[c][j + 1];
        if (g.small()) {
          small[a * tri + b].push_back(c);
          ++squares;
        }
      }
    }
  vector<vector<int>> next(side * side);
  for (int a = 0; a < side; ++a)
    for (int b = 0; b < side; ++b) {
      auto &left = small[(a / 6) * tri + b / 6];
      auto &right = small[(a % tri) * tri + b % tri];
      for (int p : left)
        for (int q : right)
          if (p % 36 == q / 6) {
            next[a * side + b].push_back(6 * p + q % 6);
            ++strips;
          }
    }
  rules.reserve(20000000);
  id.reserve(800000);
  for (int a = 0; a < side; ++a)
    for (int b = 0; b < side; ++b)
      for (int c : next[a * side + b])
        for (int d : next[b * side + c])
          if (a <= d)
            check({a, b, c, d});
  cout << "3x3 " << squares << " strips " << strips << " representatives "
       << rules.size() << '\n';
}

// A nonzero oriented band must also occur with the opposite sign.
// One deletion round only needs information one step farther away.
void trim() {
  vector<unsigned char> used(prices.size());
  for (int step = 1;; ++step) {
    fill(used.begin(), used.end(), 0);
    used[0] = 3;
    for (auto &r : rules)
      for (int k : r.key)
        used[abs(k)] |= k < 0 ? 1 : 2;
    size_t before = rules.size();
    rules.erase(remove_if(rules.begin(), rules.end(),
                          [&](const Rule &r) {
                            for (int k : r.key)
                              if (used[abs(k)] != 3)
                                return true;
                            return false;
                          }),
                rules.end());
    cout << "round " << step << " remaining " << rules.size() << '\n';
    if (rules.size() == before)
      break;
  }
}

void read() {
  Word prev = 0;
  int count = 0;
  string s;
  Int v;
  while (cin >> s) {
    cin >> v;
    assert(cin && s.size() == 12 && v != 0 && v >= -20000000 && v <= 20000000);
    Word key = 0;
    for (char c : s) {
      assert(c >= '0' && c <= '5');
      key = key * 8 + c - '0';
    }
    assert(key > prev && id.count(key));
    prev = key;
    prices[id.at(key)] = v;
    ++count;
  }
  assert(cin.eof());
  cout << "nonzero prices " << count << '\n';
}

void verify(const string &path) {
  ofstream out(path);
  assert(out);
  int tight = 0, kept = 0;
  Int high = INT64_MIN, rejected = INT64_MIN;
  Grid g;
  for (auto &r : rules) {
    g.unpack(r.shape);
    Int s = score(g);
    for (int k : r.key)
      s -= k < 0 ? -prices[-k] : prices[k];
    assert(s <= 0);
    high = max(high, s);
    tight += s == 0;
    if (s <= -gap) {
      rejected = max(rejected, s);
      continue;
    }
    ++kept;
    for (auto &row : g.v)
      for (int z : row)
        out << z;
    out << " " << s << '\n';
  }
  out.close();
  assert(out);
  cout << "maximum " << high << " tight " << tight << " kept " << kept
       << " other maximum " << rejected << '\n';
}
} // namespace shade

int main(int argc, char **argv) {
  assert(argc == 2);
  shade::initialize();
  shade::enumerate();
  shade::trim();
  shade::read();
  shade::verify(argv[1]);
}
