#pragma once
#include "route.h"
#include "six.h"

namespace sieve {
constexpr int limit = 34415845;
constexpr int penalty7 = 100000000;

// Expand only the seven-squares still above the proposed bound. An absent
// five-square can hide a disagreement, even when all shared codes match.
struct Seven {
  int h[49], d[49];
  bool conflict = false;
  Seven() {
    fill(h, h + 49, -1);
    fill(d, d + 49, -1);
  }
  void set(int &slot, int value) {
    if (slot != -1 && slot != value)
      conflict = true;
    slot = value;
  }
  void build(Quad q, const vector<Quad> &views, const vector<Edge> &layer5,
             const Parts &parts) {
    for (int k = 0; k < 4; k++)
      for (int j = 0; j < 4; j++) {
        int id = views[q[k]][j];
        if (layer5.at(id).from < 0)
          continue;
        U below = parts.nodes[layer5[id].from],
          above = parts.nodes[layer5[layer5[id].rows].from];
        Quad four{parts.base[above >> 32].mirror, parts.base[uint32_t(above)].mirror,
                  int(uint32_t(below)), int(below >> 32)};
        for (int m = 0; m < 4; m++) {
          Small tile{oriented[four[m]], parts.base[four[m]].dist, 0};
          for (int u = 0; u < 4; u++)
            for (int v = 0; v < 4; v++) {
              int a = u, b = v;
              rotate_back(5, m, a, b);
              rotate_back(6, j, a, b);
              rotate_back(7, k, a, b);
              set(h[7 * a + b], tile.label(u, v));
              if (u > 0 && u < 3 && v > 0 && v < 3)
                set(d[7 * a + b], tile.radius(u, v));
            }
        }
      }
  }
  bool possible(int x, int y) const {
    if (0 <= x && x < 7 && 0 <= y && y < 7 && h[7 * x + y] >= 0 && h[7 * x + y] != 10)
      return false;
    for (int i = 1; i <= 5; i++)
      for (int j = 1; j <= 5; j++) {
        if (nearest(x - i, y - j) < d[7 * i + j])
          return false;
      }
    return true;
  }
  bool distancesFit() const {
    for (int k = 0; k < 49; k++)
      if (h[k] == 10 && !possible(k / 7, k % 7))
        return false;
    for (int i = 1; i <= 5; i++)
      for (int j = 1; j <= 5; j++) {
        int r = d[7 * i + j];
        if (r < 0 || r == 11)
          continue;
        bool found = false;
        for (int a = -r; a <= r; a++)
          if (possible(i - r, j + a) || possible(i + r, j + a) ||
              possible(i + a, j - r) || possible(i + a, j + r)) {
            found = true;
            break;
          }
        if (!found)
          return false;
      }
    return true;
  }
};

void last(const vector<Edge> &layer5, const Parts &five, const vector<Quad> &views) {
  Prices costs;
  vector<int> extra(edges.size());
  int cap = 0;
  auto fee = [&](int a, int b) { return price(costs, edges, a, b); };
  ifstream file("seven.txt");
  int a, b, t;
  while (file >> a) {
    file >> b >> t;
    assert(file && a >= 0 && b >= 0 && a < int(edges.size()) && b < int(edges.size()));
    assert(edges[a].to == edges[b].from && t && t >= -3700000 && t <= 3700000);
    U key = pairKey(a, b);
    int i = edges[a].rows, j = edges[b].cols;
    assert(key == along(a, b) && key < along(i, j));
    bool fresh = costs.emplace(key, t).second;
    assert(fresh);
    auto check = [&](int x, int y, int v) {
      assert(edges[x].to == edges[y].from && fee(x, y) == v);
      extra[x] = max(extra[x], -v);
    };
    check(a, b, t);
    check(edges[b].mirror, edges[a].mirror, t);
    check(i, j, -t);
    check(edges[j].mirror, edges[i].mirror, -t);
    cap = max(cap, abs(t));
  }
  assert(file.eof() && costs.size() == 820239);
  int high = cap6 - cut;
  int simple = 3 * high + 2 * cap;
  assert(simple <= limit && 4 * (high + cap) <= penalty7);
  static_assert(4LL * 25 * penalty6 + 36LL * penalty7 <= 64LL * 1000000000);
  cout << "width 7 prices " << costs.size() << " cap " << cap << " simple " << simple
       << endl;
  S tested = 0, above = 0, conflicts = 0, impossible = 0, lost = 0;
  int peak = 0, before = 0;
  string strongest;
  sweep(false, 0, [&](const Quad &q, int raw) {
    int upper = raw;
    for (int x : q)
      upper += extra[x];
    if (upper <= limit)
      return;
    ++tested;
    int score = raw;
    for (int i = 0; i < 4; i++)
      score -= fee(q[i], q[(i + 1) % 4]);
    assert(score <= upper);
    if (score <= limit) {
      peak = max(peak, score);
      return;
    }
    ++above;
    Seven view;
    view.build(q, views, layer5, five);
    if (view.conflict) {
      ++conflicts;
      return;
    }
    if (!view.distancesFit()) {
      ++impossible;
      return;
    }
    if (score >= before) {
      string example;
      for (int x : view.h)
        example += "?0123456789A"[x + 1];
      if (score > before || example < strongest)
        strongest = example;
      before = score;
    }
    seven_path::Check check;
    if (check.test(view.h)) {
      ++lost;
      return;
    }
    peak = max(peak, score);
  });
  cout << "seven tested " << tested << " over " << above << " disagree " << conflicts
       << " inconsistent " << impossible << " lose " << lost << " before " << before
       << " peak " << peak << endl;
  cout << "strongest " << strongest << endl;
  assert(peak <= limit && above == conflicts + impossible + lost);
}

void finish(S smallMax) {
  // Reuse the width-five setup before enumerating both larger windows.
  possibilities();
  form();
  vector<Small>().swap(pool);
  for (auto &e : edges)
    e.score -= keep;
  assert(smallMax > keep && smallMax < 500000000);
  Parts five;
  Plan p = {195000000, 12960000, 0, 214000000, 2400, 80, 65, 2000000};
  auto answer = step(5, p, int(smallMax - keep), true, &five);
  S offset = 4LL * keep + p.bias;
  cout << "upper " << offset + answer.maximum << "/8000000000" << endl;
  lift(answer.keepers, [](const Quad &) {}, &five);
  Patterns().swap(answer.keepers);

  Patterns chosen;
  Six{five, {}, {}, chosen}.enumerate(answer.maximum);
  vector<Quad> views;
  vector<Edge> layer5 = edges;
  lift(chosen, [&](Quad q) { views.push_back(q); });
  Patterns().swap(chosen);
  last(layer5, five, views);
  cout << "upper " << 4 * (4 * offset + cut) + limit << "/128000000000" << endl;
}
} // namespace sieve
