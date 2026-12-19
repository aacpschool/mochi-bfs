#pragma once
#include "panes.h"
#include <map>

// Retain a six-square by its four five-square codes, including any absent
// children. The same tuple in two overlapping seven-squares has one score.
namespace sieve {
using namespace patchwork;
constexpr int cut = 81500000;
constexpr int cap6 = 90376400;
constexpr int penalty6 = 400000000;

struct Six {
  const Parts &five;
  Scale scale;
  Charge cost;
  Patterns &chosen;
  S calls[5] = {}, incompatible[5] = {}, lost[5] = {};
  int peak[5] = {};
  int fee(int i, int j) const { return cost.fee(i, j); }
  int shift(int i) const { return scale.amount(five, i); }
  int inner(int i) const {
    // SE four-square of a five-square, turned into its NW view.
    return int(uint32_t(five.nodes[edges[i].from]));
  }
  int opposite(int i) const { return five.base[five.base[i].rows].cols; }

  // A tied minimum or several negative fees may enumerate more than one
  // orientation. Normalize before lift(), including the incomplete tuples.
  Quad canonical(Quad q) const {
    Quad best = q;
    for (int i = 0; i < 4; i++) {
      Quad other{edges[q[0]].mirror, edges[q[3]].mirror, edges[q[2]].mirror,
                 edges[q[1]].mirror};
      best = min({best, q, other});
      rotate(q.begin(), q.begin() + 1, q.end());
    }
    return best;
  }

  void keep(Quad q, int score) {
    if (score <= cut)
      return;
    int n = 4 - count(q.begin(), q.end(), cost.wild);
    ++calls[n];
    Picture board;
    board.build(q, cost.wild, five);
    for (int i : q)
      if (i != cost.wild)
        assert(shift(i) == scale.amount(board));
    switch (board.reject()) {
    case 1:
      ++incompatible[n];
      return;
    case 2:
      ++lost[n];
      return;
    }
    peak[n] = max(peak[n], score);
    assert(score <= cap6);
    chosen.emplace_back(canonical(q), score - cut);
  }

  void enumerate(int high) {
    scale.read();
    cost.read();
    int wild = cost.wild, tip = cost.tip, peakShift = scale.peak;
    assert(high == 24348701 && 3 * high + peakShift <= cut);
    assert(4LL * high + 4LL * max(tip, cost.full) + peakShift <= penalty6);
    cout << "width 6 cut " << cut << " simple " << 3 * high + peakShift << endl;
    sweep(false, 0, [&](const Quad &q, int raw) {
      int bound = raw;
      for (int i : q)
        bound += cost.gain[i];
      if (bound + peakShift <= cut)
        return;
      int central = shift(q[0]);
      if (bound + central <= cut)
        return;
      int score = raw + central;
      for (int j = 0; j < 4; j++)
        score -= fee(q[j], q[(j + 1) % 4]);
      assert(score <= bound + central);
      keep(q, score);
    });

    assert(wild == int(edges.size()));
    edges.push_back({-1, -1, wild, wild, wild, 0, 0});
    Corner gap{five, {}, 0, true};
    S adjacent = 0, diagonal = 0, triples = 0;
    auto pairCase = [&](int a, int b, int position) {
      Quad q{a, wild, wild, wild};
      q[position] = b;
      int score = edges[a].score + edges[b].score + shift(a);
      for (int i = 0; i < 4; i++)
        score -= fee(q[i], q[(i + 1) % 4]);
      keep(q, score);
    };
    auto triple = [&](int a, int b, int c, int score) {
      ++triples;
      if (score <= cut)
        return;
      // The missing square has three known quadrants on its two strips.
      int delta = gap.bound(edges[c].to, edges[a].from);
      assert(delta <= 0);
      keep({a, b, c, wild}, score + delta);
    };

    // Start with an ordinary negative fee. Reflect to put any third
    // retained child after b. Both endpoints of the fee are known.
    auto ordinary = [&](int a, int b, int v) {
      assert(v < 0 && v == fee(a, b) && edges[a].to == edges[b].from);
      ++adjacent;
      pairCase(a, b, 1);
      int start = edges[a].score + edges[b].score - v + shift(a);
      for (int c = leave[edges[b].to]; c != -1; c = nextEdge[c]) {
        int upper = start + edges[c].score;
        if (upper + cost.gain[b] + 2 * tip <= cut)
          continue;
        triple(a, b, c, upper - fee(b, c) - fee(c, wild) - fee(wild, a));
      }
    };

    // Any negative fee with one missing endpoint can be written (*,a).
    vector<int> tips;
    auto missing = [&](int a) {
      int v = fee(wild, a);
      assert(v < 0);
      tips.push_back(a);
      tips.push_back(edges[a].mirror);
      for (int b = leave[edges[a].to]; b != -1; b = nextEdge[b]) {
        ++adjacent;
        pairCase(a, b, 1);
        int start = edges[a].score + edges[b].score - v - fee(a, b) + shift(a);
        if (start + high + cost.gain[b] + tip <= cut)
          continue;
        for (int c = leave[edges[b].to]; c != -1; c = nextEdge[c])
          triple(a, b, c, start + edges[c].score - fee(b, c) - fee(c, wild));
      }
    };
    for (auto [key, v] : cost.values) {
      int a = key >> 32, b = uint32_t(key);
      if (b == wild) {
        missing(edges[v < 0 ? a : edges[a].rows].mirror);
        continue;
      }
      if (v > 0) {
        a = edges[a].rows;
        b = edges[b].cols;
        v = -v;
      }
      ordinary(a, b, v);
      if (a != edges[b].mirror)
        ordinary(edges[b].mirror, edges[a].mirror, v);
    }

    // Opposite children need one negative incident fee each. Their
    // inward 4x4 squares must coincide after a half turn.
    assert(2 * high + 2 * tip + peakShift > cut);
    // Check a tighter one-sided bound instead of using 2*tip blindly.
    sort(tips.begin(), tips.end());
    tips.erase(unique(tips.begin(), tips.end()), tips.end());
    int largest = 0;
    map<int, vector<int>> groups;
    for (int a : tips) {
      largest = max(largest, edges[a].score - fee(wild, a) - fee(a, wild) + shift(a));
      groups[inner(a)].push_back(a);
    }
    assert(largest + high <= cut);
    for (int a : tips)
      for (int c : groups[opposite(inner(a))]) {
        ++diagonal;
        pairCase(a, c, 2);
      }
    cout << "two adjacent " << adjacent << " opposite " << diagonal << " one sided "
         << largest + high << endl;
    cout << "three probes " << triples << " distinct gaps " << gap.cache.size() << endl;
    for (int i = 2; i <= 4; i++)
      cout << "six children " << i << " candidates " << calls[i] << " inconsistent "
           << incompatible[i] << " lose " << lost[i] << " peak " << peak[i] << endl;
    sort(chosen.begin(), chosen.end());
    for (size_t i = 1; i < chosen.size(); i++)
      if (chosen[i].first == chosen[i - 1].first)
        assert(chosen[i].second == chosen[i - 1].second);
  }
};
} // namespace sieve
