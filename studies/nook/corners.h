#pragma once
#include "patchwork.h"
#include <fstream>

// Prices are antisymmetric on strips. Windows are given in their NW views.
// No implicit variable is created at query time.
namespace patchwork {
using Prices = unordered_map<U, int>;
int price(const Prices &costs, const vector<Edge> &layer, int a, int b) {
  U x = along(a, b, layer), y = along(layer[a].rows, layer[b].cols, layer);
  if (x == y)
    return 0;
  auto it = costs.find(min(x, y));
  return it == costs.end() ? 0 : (x < y ? it->second : -it->second);
}
struct Corner {
  const Parts &parts;
  unordered_map<U, int> cache;
  S tried = 0;
  bool initial;
  int bound(int start, int end) {
    auto [it, inserted] = cache.emplace(pairKey(start, end), 0);
    if (!inserted)
      return it->second;
    auto &base = parts.base;
    auto fee = [&](int i, int j) { return price(parts.prices, base, i, j); };

    // Known strips (d,c) and (m(r(b)),m(c(c))) of the missing square.
    U x = parts.nodes.at(start), y = parts.nodes.at(end);
    int d = x >> 32, c = uint32_t(x), b = base[base[y >> 32].mirror].rows;
    assert(c == base[base[uint32_t(y)].mirror].cols);
    // If even one of the three children is a wildcard, use zero.
    if (min({base[b].from, base[c].from, base[d].from}) < 0)
      return 0;
    assert(base[b].to == base[c].from && base[c].to == base[d].from);
    int v = base[b].score + base[c].score + base[d].score - fee(b, c) -
            fee(c, d) - parts.bias;
    // When child a is unlisted its score is <= 0 and both incident fees vanish.
    if (v >= 0)
      return 0;
    int ans = v;
    for (int a = parts.starts[base[d].to]; a != -1; a = parts.links[a]) {
      ++tried;
      if (base[a].to != base[b].from)
        continue;
      int u = v + base[a].score - fee(a, b) - fee(d, a);
      // A positive score for four listed children is never missing.
      if (u <= ans || u > 0)
        continue;
      if (initial) {
        int q[] = {a, b, c, d};
        if (!accepts(q, base) ||
            wide::reject(oriented[a], oriented[b], oriented[c], oriented[d],
                         base[a].dist >> 12))
          continue;
      }
      ans = u;
    }
    return it->second = ans;
  }
};
struct Strips {
  Prices costs;
  vector<int> gain;
  int cap = 0;
  void read(const char *file) {
    ifstream f(file);
    assert(f);
    gain.assign(edges.size(), 0);
    int a, b, t;
    while (f >> a) {
      f >> b >> t;
      assert(f);
      assert(-40000000 <= t && t <= 40000000 && t != 0);
      assert(edges.at(a).to == edges.at(b).from);
      int r = edges[a].rows, c = edges[b].cols;
      U k = pairKey(a, b);
      assert(k == along(a, b) && k < along(r, c));
      bool inserted = costs.emplace(k, t).second;
      assert(inserted);
      cap = max(cap, abs(t));
      // Both signs and both representations of each sign.
      auto mark = [&](int x, int y, int v) {
        assert(edges[x].to == edges[y].from && price(costs, edges, x, y) == v);
        gain[x] = max(gain[x], -v);
      };
      mark(a, b, t);
      mark(edges[b].mirror, edges[a].mirror, t);
      mark(r, c, -t);
      mark(edges[c].mirror, edges[r].mirror, -t);
    }
    assert(f.eof() && !costs.empty());
  }
};
Quad representative(Quad q) {
  Quad best = q;
  for (int i = 0; i < 4; i++) {
    best = min(best, q);
    best = min(best, Quad{edges[q[0]].mirror, edges[q[3]].mirror,
                          edges[q[2]].mirror, edges[q[1]].mirror});
    rotate(q.begin(), q.begin() + 1, q.end());
  }
  return best;
}
Answer extend(int width, int bias, const char *input, int high,
              const Parts &previous, Parts *save) {
  Strips strips;
  strips.read(input);
  cout << "width " << width << " bias " << bias << " cap " << strips.cap
       << endl;
  assert(high > 0 && 4LL * high + 4LL * strips.cap < 1500000000);
  int simple = max(3 * high, 2 * high + strips.cap);
  assert(simple <= bias);
  cout << "nonzero strips " << strips.costs.size() << " simple " << simple
       << endl;
  int full = 0, partial = 0, excluded = 0;
  S queried = 0, triples = 0, refined = 0;
  Patterns chosen;
  auto fee = [&](int a, int b) { return price(strips.costs, edges, a, b); };
  // A cheap upper bound on every outgoing rebate, even before looking at
  // the next child. sweep visits every cycle up to symmetry.
  sweep(false, 0, [&](const Quad &q, int s) {
    int upper = s;
    for (int i : q)
      upper += strips.gain[i];
    if (upper <= bias) {
      excluded = max(excluded, upper);
      return;
    }
    ++queried;
    for (int i = 0; i < 4; i++)
      s -= fee(q[i], q[(i + 1) % 4]);
    assert(s <= upper);
    full = max(full, s);
    if (s > bias)
      chosen.emplace_back(representative(q), s - bias);
  });
  cout << "four listed queried " << queried << " peak " << full << endl;
  // Any high triple has a negative fee. Reflect to put one such arc first.
  // The unlisted child gets one new symbol, fixed by all symmetries.
  int wild = edges.size();
  edges.push_back({-1, -1, wild, wild, wild, 0, 0});
  Corner gap{previous, {}, 0, width == 6};
  auto visit = [&](int a, int b, int t) {
    assert(t < 0 && t == fee(a, b));
    int prefix = edges[a].score + edges[b].score - t;
    for (int c = leave[edges[b].to]; c != -1; c = nextEdge[c]) {
      ++triples;
      int upper = prefix + edges[c].score;
      if (upper + strips.gain[b] <= bias)
        continue;
      int s = upper - fee(b, c);
      if (s <= bias)
        continue;
      ++refined;
      int delta = gap.bound(edges[c].to, edges[a].from);
      assert(delta <= 0);
      s += delta;
      partial = max(partial, s);
      if (s > bias)
        chosen.emplace_back(representative({a, b, c, wild}), s - bias);
    }
  };
  for (auto [k, t] : strips.costs) {
    int a = k >> 32, b = uint32_t(k);
    if (t > 0) {
      a = edges[a].rows;
      b = edges[b].cols;
      t = -t;
    }
    visit(a, b, t);
    if (a != edges[b].mirror)
      visit(edges[b].mirror, edges[a].mirror, t);
  }
  cout << "triples " << triples << " refined " << refined << " peak " << partial
       << endl;
  cout << "distinct gaps " << gap.cache.size() << " probes " << gap.tried
       << endl;
  // A common upper envelope for each class, including all of its views.
  sort(chosen.begin(), chosen.end());
  int n = 0, unknown = 0;
  for (auto [q, v] : chosen) {
    if (n && chosen[n - 1].first == q) {
      chosen[n - 1].second = max(chosen[n - 1].second, v);
    } else {
      chosen[n++] = {q, v};
      if (find(q.begin(), q.end(), wild) != q.end())
        ++unknown;
    }
  }
  chosen.resize(n);
  int peak = max(full, partial);
  cout << "wildcard classes " << unknown << endl;
  cout << "missing " << simple << " excluded " << excluded << " listed " << peak
       << " high " << n << endl;
  assert((n > 0) == (peak > bias));
  if (save) {
    save->bias = bias;
    save->prices = std::move(strips.costs);
  }
  return {max(0, peak - bias), std::move(chosen)};
}
void finish(S smallMax) {
  possibilities();
  form();
  vector<Small>().swap(pool);
  for (auto &e : edges)
    e.score -= keep;
  S offset = keep, denominator = 2000000000;
  assert(smallMax > keep && smallMax < 500000000);
  int high = smallMax - keep;
  auto advance = [&](int bias, Answer answer, Parts *save) {
    offset = 4 * offset + bias;
    denominator *= 4;
    high = answer.maximum;
    cout << "upper " << offset + high << "/" << denominator << endl;
    if (save)
      lift(answer.keepers, [](const Quad &) {}, save);
  };
  Parts five, six;
  Plan p = {195000000, 12960000, 0, 214000000, 2400, 80, 65, 2000000};
  advance(p.bias, step(5, p, high, true, &five), &five);
  constexpr int b6 = 87000000, b7 = 25500000;
  advance(b6, extend(6, b6, "six.txt", high, five, &six), &six);
  five = Parts();
  vector<U>().swap(oriented);
  advance(b7, extend(7, b7, "seven.txt", high, six, nullptr), nullptr);
  assert(high == 0);
}
} // namespace patchwork
