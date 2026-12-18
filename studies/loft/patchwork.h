#pragma once
#include "features.h"
#include <array>
#include <cassert>
#include <iostream>
#include <iterator>
#include <limits>
#include <map>
#include <set>
#include <tuple>
#include <unordered_map>
#include <vector>

// One 4 by 4 record.  Distances are stored only for the middle four sites.
#include "wide.h"
namespace patchwork {
static_assert(K == wide::top);
constexpr int keep = 405000000;
struct Small {
  U digits;
  int dist, score;
  bool operator<(const Small &b) const {
    return tie(digits, dist, score) < tie(b.digits, b.dist, b.score);
  }
  int label(int i, int j) const { return (digits >> (4 * (i * 4 + j))) & 15; }
  int radius(int i, int j) const {
    return (dist >> (4 * ((i - 1) * 2 + j - 1))) & 15;
  }
  Small view(int s) const {
    Small b{0, 0, score};
    for (int i = 0; i < 4; i++)
      for (int j = 0; j < 4; j++) {
        int r = i, c = j;
        if (s & 4)
          swap(r, c);
        if (s & 1)
          r = 3 - r;
        if (s & 2)
          c = 3 - c;
        b.digits |= U(label(r, c)) << (4 * (4 * i + j));
        if (1 <= i && i <= 2 && 1 <= j && j <= 2)
          b.dist |= radius(r, c) << (4 * (2 * i + j - 3));
      }
    return b;
  }
  // From the left strip to the top strip, in the frame of the NW quadrant.
  U border(bool top) const {
    U answer = 0;
    for (int r = 1; r <= 3; r++)
      for (int c = 0; c <= 3; c++) {
        int i = top ? c : r, j = top ? 4 - r : c;
        answer = answer * 16 + label(i, j);
      }
    for (int c = 1; c <= 2; c++)
      answer = answer * 16 + (top ? radius(c, 2) : radius(2, c));
    return answer;
  }
};
vector<Small> pool;
inline void record(const Grid &g, const int *d, S score) {
  if (score < keep)
    return;
  assert(score < 500000000);
  static_assert(4LL * 500000000 + 4LL * 16000000 < 2147483647);
  Small a{0, 0, int(score)};
  for (int i = 0; i < 4; i++)
    for (int j = 0; j < 4; j++)
      a.digits |= U(g.g[i][j]) << (4 * (4 * i + j));
  for (int j = 0; j < 4; j++)
    a.dist |= d[j] << (4 * j);
  Small low = a;
  for (int s = 1; s < 8; s++)
    low = min(low, a.view(s));
  pool.push_back(low);
}
struct Edge {
  int from, to, mirror, rows, cols, dist, score;
};
vector<Edge> edges;
vector<U> oriented;
S failed[4] = {};
using List = vector<int>;
List enter, leave, prevEdge, nextEdge;
void links(int count);
void form() {
  sort(pool.begin(), pool.end());
  int n = 0;
  for (auto &a : pool) {
    if (n == 0 || pool[n - 1].digits != a.digits || pool[n - 1].dist != a.dist)
      n++;
    pool[n - 1] = a; // If a key occurs more than once, use its greatest score.
  }
  pool.resize(n);
  cout << "retained small windows " << n << endl;
  unordered_map<U, int> ids;
  auto node = [&](U z) {
    return ids.emplace(z, int(ids.size())).first->second;
  };
  edges.reserve(8 * pool.size());
  oriented.reserve(8 * pool.size());
  for (auto &w : pool) {
    Small view[8];
    int id[8];
    for (int k = 0; k < 8; k++) {
      view[k] = w.view(k);
      int j = 0;
      while (j < k &&
             (view[j].digits != view[k].digits || view[j].dist != view[k].dist))
        j++;
      if (j < k)
        id[k] = id[j];
      else {
        id[k] = int(edges.size());
        oriented.push_back(view[k].digits);
        edges.push_back({node(view[k].border(false)),
                         node(view[k].border(true)), -1, -1, -1, view[k].dist,
                         w.score});
      }
    }
    // Transposition reverses the order around the central point.
    for (int k = 0; k < 8; k++) {
      auto bind = [](int &slot, int v) {
        assert(slot == -1 || slot == v);
        slot = v;
      };
      auto &e = edges[id[k]];
      bind(e.mirror, id[k ^ 4]);
      bind(e.rows, id[k ^ (k & 4 ? 2 : 1)]);
      bind(e.cols, id[k ^ (k & 4 ? 1 : 2)]);
    }
  }
  links(ids.size());
}
void links(int count) {
  enter.assign(count, -1);
  leave.assign(count, -1);
  prevEdge.resize(edges.size());
  nextEdge.resize(edges.size());
  for (int i = int(edges.size()) - 1; i >= 0; i--) {
    auto &e = edges[i];
    nextEdge[i] = leave[e.from];
    leave[e.from] = i;
    prevEdge[i] = enter[e.to];
    enter[e.to] = i;
  }
  cout << "oriented windows " << edges.size() << " overlap keys " << count
       << endl;
}
// Relative distances at the eight neighbours, clockwise from NW.
using Halo = array<int, 8>;
set<Halo> valid[K + 2];
void possibilities() {
  int dr[] = {-1, -1, -1, 0, 1, 1, 1, 0}, dc[] = {-1, 0, 1, 1, 1, 0, -1, -1};
  for (int s = 1; s <= K; s++) {
    set<Halo> out;
    Halo ones;
    ones.fill(1);
    out.insert(ones);
    // Include the distance at the middle site by tracking whether a nearest
    // witness has already been chosen.
    for (int i = -s - 1; i <= s + 1; i++)
      for (int j = -s - 1; j <= s + 1; j++) {
        int d = max(abs(i), abs(j));
        if (d < s)
          continue;
        Halo a;
        for (int k = 0; k < 8; k++)
          a[k] = min(1, max(abs(i - dr[k]), abs(j - dc[k])) - s);
        auto add = [&](const set<Halo> &old, set<Halo> &to) {
          for (Halo h : old) {
            for (int k = 0; k < 8; k++)
              h[k] = min(h[k], a[k]);
            to.insert(h);
          }
        };
        auto old = valid[s];
        add(old, valid[s]);
        if (d == s)
          add(out, valid[s]);
        else {
          auto copy = out;
          add(copy, out);
        }
      }
  }
  cout << "distance patterns";
  for (int s = 1; s <= K; s++)
    cout << " " << valid[s].size();
  cout << endl;
}
bool accepts(const int *ids) {
  int s = edges[ids[0]].dist >> 12;
  if (s == 0 || s == K + 1)
    return true;
  Halo h;
  for (int i = 0; i < 4; i++) {
    int d = edges[ids[i]].dist;
    assert((d >> 12) == s);
    h[2 * i] = (d & 15) - s;
    h[2 * i + 1] = ((d >> 4) & 15) - s;
  }
  return valid[s].count(h);
}
unordered_map<U, int> variables;
// The two quadrants are the left and right halves of the top strip.
// Transposing both and swapping halves reflects the strip horizontally.
// Flipping the first vertically and the second horizontally reverses its sign.
U pairKey(int a, int b) { return U(a) << 32 | U(b); }
U along(int a, int b) {
  return min(pairKey(a, b), pairKey(edges[b].mirror, edges[a].mirror));
}
int index(int a, int b) {
  assert(edges[a].to == edges[b].from);
  U x = along(a, b), y = along(edges[a].rows, edges[b].cols);
  if (x == y)
    return 0;
  int j = variables.emplace(min(x, y), int(variables.size()) + 1).first->second;
  return 2 * j + int(x > y);
}
struct Large {
  int score, term[4];
};
vector<Large> rows;
using Quad = array<int, 4>;
template <class F> void sweep(bool initial, int cutoff, F handle) {
  S total = 0, skipped = 0;
  List head(enter.size(), -1), link(edges.size());

  // Find every cycle of four directed edges. At least one dihedral image
  // starts with a minimum edge among the four edges and their mirrors.
  for (int a = 0; a < int(edges.size()); a++) {
    if (edges[a].mirror < a)
      continue;
    int p = edges[a].from, q = edges[a].to;
    for (int d = enter[p]; d != -1; d = prevEdge[d]) {
      if (d < a)
        continue;
      if (edges[d].mirror < a)
        continue;
      auto &start = head[edges[d].from];
      link[d] = start;
      start = d;
    }
    for (int b = leave[q]; b != -1; b = nextEdge[b]) {
      if (b < a || edges[b].mirror < a)
        continue;
      for (int c = leave[edges[b].to]; c != -1; c = nextEdge[c]) {
        if (c < a || edges[c].mirror < a)
          continue;
        for (int d = head[edges[c].to]; d != -1; d = link[d]) {
          int score =
              edges[a].score + edges[b].score + edges[c].score + edges[d].score;
          if (score <= cutoff) {
            skipped++;
            continue;
          }
          if (initial) {
            int group[] = {a, b, c, d};
            if (!accepts(group))
              continue;
            int issue = wide::reject(oriented[a], oriented[b], oriented[c],
                                     oriented[d], edges[a].dist >> 12);
            if (issue) {
              failed[issue]++;
              continue;
            }
          }
          int v[4] = {a, b, c, d};
          for (int h = 0; h < 4; h++) {
            int x = v[h], y = v[(h + 1) % 4];
            assert(edges[edges[x].rows].to == edges[edges[y].cols].from);
            assert(edges[edges[y].mirror].to == edges[edges[x].mirror].from);
          }
          handle(Quad{a, b, c, d}, score);
          total++;
        }
      }
    }
    for (int d = enter[p]; d != -1; d = prevEdge[d])
      head[edges[d].from] = -1;
  }
  cout << "processed " << total << " omitted " << skipped << endl;
}
// A larger square in NW orientation is the cyclic list of its four
// quadrants. Each quadrant has itself been turned to the NW orientation.
// The list starts at the top left, then NE, SE, SW.
using Patterns = vector<pair<Quad, int>>;
template <class F> void lift(Patterns &chosen, F remember) {
  sort(chosen.begin(), chosen.end());
  chosen.erase(unique(chosen.begin(), chosen.end()), chosen.end());
  vector<Edge> next;
  unordered_map<U, int> ids;
  auto node = [&](int i, int j) {
    return ids.emplace(pairKey(i, j), int(ids.size())).first->second;
  };
  int count = 0;
  for (auto [row, score] : chosen) {
    auto v = row;
    array<Quad, 8> q;
    for (int i = 0; i < 4; i++) {
      q[i] = v;
      q[i + 4] = {edges[v[0]].mirror, edges[v[3]].mirror, edges[v[2]].mirror,
                  edges[v[1]].mirror};
      rotate(v.begin(), v.begin() + 1, v.end());
    }
    // sweep may visit a tied minimum more than once.
    if (row != *min_element(q.begin(), q.end()))
      continue;
    ++count;
    int id[8];
    for (int i = 0; i < 8; i++) {
      int j = 0;
      while (j < i && q[j] != q[i])
        j++;
      if (j < i)
        id[i] = id[j];
      else {
        id[i] = next.size();
        remember(q[i]);
        auto [a, b, c, d] = q[i];
        // The bottom strip is represented by its SW and SE children.
        // Turn the right strip counterclockwise. Its two children now
        // need the same SW and SE orientations before comparison.
        int left = edges[edges[b].rows].mirror,
            right = edges[edges[c].cols].mirror;
        next.push_back({node(d, c), node(left, right), -1, -1, -1, 0, score});
      }
    }
    for (int i = 0; i < 8; i++) {
      auto &e = next[id[i]];
      int reflected = (i & 4) ^ 4, step = i < 4 ? 1 : -1;
      int m = id[i ^ 4];
      int r = id[((i + 3 * step) & 3) + reflected];
      int c = id[((i + step) & 3) + reflected];
      if (e.mirror != -1)
        assert(e.mirror == m && e.rows == r && e.cols == c);
      e.mirror = m;
      e.rows = r;
      e.cols = c;
    }
  }
  cout << "retained squares " << count << endl;
  for (int i = 0; i < (int)next.size(); i++) {
    auto &e = next[i];
    assert(e.mirror >= 0 && next[e.mirror].mirror == i);
    assert(next[e.rows].rows == i && next[e.cols].cols == i);
  }
  edges.swap(next);
  links(ids.size());
}
// All scores at this step are relative to the previous layer's offset.
// A retained square has positive excess. Everything else has excess <= 0.
struct Plan {
  int bias, cap, minPair, goal, iterations, period, momentum, slack;
};
inline int adjusted(const Large &r, const vector<int> &v) {
  int value = r.score;
  for (int a : r.term)
    value -= v[a];
  return value;
}
// Only a price search. Any result satisfying the subsequent exact checks works.
vector<int> suggest(const Plan &p, const vector<int> &limit) {
  int n = limit.size();
  vector<int> prev(n), price(2 * n), best(2 * n), peaks(2 * n, p.goal), active,
      order;
  vector<bool> seen(n);
  int low = numeric_limits<int>::max();
  for (int k = 0; k <= p.iterations; k++) {
    bool all = k % p.period == 0 || k == p.iterations;
    if (all)
      active.clear();
    int count = all ? rows.size() : active.size(), hi = 0;
    for (int j : order)
      peaks[2 * j] = peaks[2 * j + 1] = p.goal;
    for (int r = 0; r < count; r++) {
      int i = all ? r : active[r];
      auto &q = rows[i];
      int value = adjusted(q, price);
      if (all && value >= p.goal - p.slack)
        active.push_back(i);
      hi = max(hi, value);
      if (value <= p.goal)
        continue;
      for (int a : q.term) {
        peaks[a] = max(peaks[a], value);
        if (a >= 2 && !seen[a / 2]) {
          seen[a / 2] = true;
          order.push_back(a / 2);
        }
      }
    }
    if (all && hi < low) {
      best = price;
      low = hi;
    }
    for (int j : order) {
      int u = 2 * j;
      int delta = int((S(peaks[u]) - peaks[u + 1]) * 13 / 100);
      int v = clamp(price[u] + delta, -limit[j], limit[j]);
      price[u] = clamp(v + int(S(v - prev[j]) * p.momentum / 100), -limit[j],
                       limit[j]);
      price[u + 1] = -price[u];
      prev[j] = v;
    }
    if (k % 20 == 0) {
      int t = 0;
      for (int j : order) {
        if (peaks[2 * j] > p.goal || peaks[2 * j + 1] > p.goal ||
            price[2 * j] != prev[j])
          order[t++] = j;
        else
          seen[j] = false;
      }
      order.resize(t);
    }
  }
  return best;
}
struct Answer {
  int maximum;
  Patterns keepers;
};
Answer step(int width, const Plan &p, int high, bool keepNext) {
  cout << "width " << width << " bias " << p.bias << " cap " << p.cap << endl;
  assert(high > 0 && 4LL * high + 4LL * p.cap < 1500000000);
  assert(p.cap >= 0 && p.bias >= 3LL * high);
  int cutoff = max(0, p.bias - 4 * p.cap);
  // Every other strip costs zero. A positive or negative price has
  // the same bound because the reflected endpoints keep their scores.
  auto bound = [&](int a, int b) {
    if (a + b < p.minPair)
      return 0;
    return min(p.cap, (p.bias - a - b - max(a, b)) / 2);
  };
  variables.clear();
  rows.clear();
  bool first = width == 5;
  if (first)
    rows.reserve(59000000);
  if (width == 6)
    rows.reserve(100000000);
  auto term = [&](int a, int b) {
    if (edges[a].score + edges[b].score < p.minPair)
      return 0;
    return index(a, b);
  };
  auto signature = [&](const Quad &q, int score) {
    return Large{score,
                 {term(q[0], q[1]), term(q[1], q[2]), term(q[2], q[3]),
                  term(q[3], q[0])}};
  };
  // An inexpensive second cutoff, also independent of the chosen prices.
  auto ceiling = [&](const Quad &q, int score) {
    for (int j = 0; j < 4; j++)
      score += bound(edges[q[j]].score, edges[q[(j + 1) % 4]].score);
    return score;
  };
  int excluded = cutoff ? cutoff + 4 * p.cap : 0;
  sweep(first, cutoff, [&](const Quad &q, int score) {
    int u = ceiling(q, score);
    if (u <= p.bias)
      excluded = max(excluded, u);
    else
      rows.push_back(signature(q, score));
  });
  assert(excluded <= p.bias &&
         rows.size() < size_t(numeric_limits<int>::max()));
  cout << "listed rows " << rows.size() << endl;
  if (first)
    cout << "wide tests rejected " << failed[1] << " " << failed[2] << " "
         << failed[3] << endl;
  int n = variables.size() + 1;
  cout << "strip variables " << n - 1 << endl;
  vector<int> pairBase(n), limit(n);
  for (auto e : variables) {
    int a = edges.at(e.first >> 32).score,
        b = edges.at(uint32_t(e.first)).score;
    int base = a + b + max(a, b);
    pairBase[e.second] = base;
    limit[e.second] = bound(a, b);
  }
  vector<int> price = suggest(p, limit);
  // Check all unlisted squares, the absolute price limit and antisymmetry.
  assert(price[0] == 0 && price[1] == 0);
  int missing = 3 * high;
  for (int j = 1; j < n; j++) {
    assert(price[2 * j] == -price[2 * j + 1] && abs(price[2 * j]) <= limit[j] &&
           limit[j] <= p.cap);
    missing = max(missing, pairBase[j] + 2 * abs(price[2 * j]));
  }
  assert(missing <= p.bias);
  int top = 0;
  S kept = 0;
  for (const auto &r : rows) {
    S v = r.score;
    for (int j : r.term)
      v -= price.at(j);
    if (v > p.bias)
      kept++;
    if (v > top)
      top = v;
  }
  cout << "missing " << missing << " excluded " << excluded << " listed " << top
       << " high " << kept << endl;
  Answer result{max(0, top - p.bias), {}};
  if (keepNext) {
    vector<Large>().swap(rows);
    sweep(first, cutoff, [&](const Quad &q, int score) {
      if (ceiling(q, score) <= p.bias)
        return;
      auto r = signature(q, score);
      assert(variables.size() + 1 == unsigned(n));
      int v = adjusted(r, price) - p.bias;
      if (v > 0)
        result.keepers.emplace_back(q, v);
    });
    assert(variables.size() + 1 == unsigned(n) &&
           S(result.keepers.size()) == kept);
  }
  vector<Large>().swap(rows);
  decltype(variables)().swap(variables);
  return result;
}
void finish(S smallMax) {
  // Integers only. Columns after the first three tune the heuristic.
  // The proof only uses the values rechecked by step().
  const Plan plans[] = {
      {195000000, 12960000, 0, 214000000, 2400, 80, 65, 2000000},
      {94900000, 18000000, 35800000, 93400000, 1600, 100, 70, 2000000},
      {1050000, 400000, 0, 900000, 1000, 50, 70, 200000}};
  possibilities();
  form();
  vector<Small>().swap(pool);
  for (auto &e : edges)
    e.score -= keep;
  S offset = keep, denominator = 2000000000;
  assert(smallMax > keep && smallMax < 500000000);
  int high = smallMax - keep;
  int width = 5;
  for (auto &p : plans) {
    bool next = &p != end(plans) - 1;
    auto result = step(width, p, high, next);
    offset = 4 * offset + p.bias;
    denominator *= 4;
    high = result.maximum;
    cout << "upper " << offset + high << "/" << denominator << endl;
    if (next) {
      vector<U>().swap(oriented);
      lift(result.keepers, [](const Quad &) {});
    }
    width++;
  }
}
} // namespace patchwork
