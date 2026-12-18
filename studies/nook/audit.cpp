#include "corners.h"
#ifdef NDEBUG
#error Use assertions
#endif

// A small independent model. Start with single cells, two high letters
// and a third letter that is already missing. Extract every child directly
// from the array. Do not generate boards by following overlap keys.
namespace audit {
using namespace patchwork;
using Board = array<array<int, 4>, 4>;
struct View {
  int id, score;
};
struct Catalogue {
  map<Quad, int> numbers;
  vector<Edge> layer;
  vector<int> fees;
  int size() const { return layer.size(); }
  int fee(int a, int b) const {
    if (a < 0 || b < 0)
      return 0;
    return fees.at(a * size() + b);
  }
  void tolls(const char *path, int cap, int seed) {
    ofstream out(path);
    fees.assign(size() * size(), 0);
    for (int i = 0; i < size(); i++)
      for (int j = 0; j < size(); j++) {
        if (layer[i].to != layer[j].from)
          continue;
        int r = layer[i].rows, c = layer[j].cols;
        auto k = pairKey(i, j);
        if (along(i, j) != k || k >= along(r, c))
          continue;
        int t = ((i * 53 + j * 37 + seed) % 7 < 4 ? 1 : -1) * cap;
        out << i << " " << j << " " << t << "\n";
        auto write = [&](int a, int b, int v) {
          int &x = fees[a * size() + b];
          assert(!x || x == v);
          x = v;
        };
        write(i, j, t);
        write(layer[j].mirror, layer[i].mirror, t);
        write(r, c, -t);
        write(layer[c].mirror, layer[r].mirror, -t);
      }
    out.close();
    assert(out);
  }
  void add(Patterns &chosen, Parts *save) {
    lift(
        chosen,
        [&](Quad q) {
          int id = numbers.size();
          bool first = numbers.emplace(q, id).second;
          assert(first);
        },
        save);
    layer = edges;
    assert(numbers.size() == edges.size());
  }
};
Catalogue bySize[5];
int bias[5] = {0, 0, 36, 36, 0};
int missing[5] = {0, 2, 0, 0, 0}, countWild[5] = {}, loose[5] = {},
    tight[5] = {}, positive[5] = {};
Board crop(Board tile, int n, int direction) {
  for (int i = 0; i < direction; i++) {
    Board rotated{};
    for (int x = 0; x < n; x++)
      for (int y = 0; y < n; y++)
        rotated[x][y] = tile[y][n - 1 - x];
    tile = rotated;
  }
  return tile;
}
template <typename Children> View evaluate(int n, Corner *gap, Children child) {
  auto &prev = bySize[n - 1], &current = bySize[n];
  int sum = -bias[n], absent = 0, last = -1;
  View sub[4];
  Quad q;
  for (int i = 0; i < 4; i++) {
    sub[i] = child(i);
    sum += sub[i].score;
    if (sub[i].id < 0) {
      absent++;
      last = i;
      q[i] = missing[n - 1];
    } else
      q[i] = sub[i].id;
  }
  for (int i = 0; i < 4; i++) {
    int a = sub[i].id, b = sub[(i + 1) % 4].id;
    if (a >= 0 && b >= 0)
      assert(prev.layer[a].to == prev.layer[b].from);
    sum -= prev.fee(a, b);
  }
  if (gap && absent == 1) {
    int start = prev.layer[q[(last + 3) % 4]].to,
        end = prev.layer[q[(last + 1) % 4]].from;
    int bound = gap->bound(start, end);
    assert(sub[last].score <= bound && bound <= 0);
    if (bound < 0)
      ++tight[n];
  }
  auto found = current.numbers.find(q);
  if (found == current.numbers.end()) {
    assert(sum <= 0);
    return {-1, sum};
  }
  int id = found->second, upper = current.layer[id].score;
  assert(upper >= sum && upper > 0);
  if (gap) {
    positive[n] += sum > 0;
    countWild[n] += absent == 1;
    loose[n] += upper > sum;
  }
  return {id, upper};
}
View direct(const Board &board, int n, Corner *gap = nullptr) {
  if (n == 1) {
    int z = board[0][0];
    return {z == 2 ? -1 : z, z == 2 ? -9 : 12 - 4 * z};
  }
  return evaluate(n, gap,
                  [&](int i) { return direct(crop(board, n, i), n - 1); });
}
// Ternary code, row-major with the NW cell least significant.
Board decode(int n, int t) {
  Board b{};
  for (int i = 0; i < n; i++)
    for (int j = 0; j < n; j++) {
      b[i][j] = t % 3;
      t /= 3;
    }
  return b;
}
int code3(const Board &b) {
  int t = 0;
  for (int i = 2; i >= 0; i--)
    for (int j = 2; j >= 0; j--)
      t = 3 * t + b[i][j];
  return t;
}
void run() {
  edges = {{0, 0, 0, 0, 0, 0, 12}, {0, 0, 1, 1, 1, 0, 8}};
  bySize[1].layer = edges;
  bySize[1].fees.assign(4, 0);
  links(1);
  Patterns chosen;
  sweep(false, 0, [&](Quad q, int s) {
    if (s > bias[2])
      chosen.emplace_back(q, s - bias[2]);
  });
  Parts last;
  last.bias = bias[2];
  bySize[2].add(chosen, &last);
  vector<View> small;
  int high = 12;
  for (int n : {3, 4}) {
    int m = n - 1;
    missing[m] = edges.size();
    bias[n] = 3 * high;
    bySize[m].tolls("tiny.txt", high, n == 3 ? 3 : 0);
    Parts next;
    auto a = extend(n, bias[n], "tiny.txt", high, last, &next);
    high = a.maximum;
    bySize[n].add(a.keepers, &next);
    Corner gap{last, {}, 0, false};
    int total = 0;
    if (n == 3) {
      for (int code = 0; code < 19683; code++) {
        auto b = decode(3, code);
        assert(code3(b) == code);
        small.push_back(direct(b, 3, &gap));
        ++total;
      }
    } else {
      // The upper and lower halves of a 4x4 board supply disjoint digits
      // of the four child indices. Add their contributions independently.
      array<int, 4> upper[6561], lower[6561];
      for (int i = 0; i < 6561; i++)
        for (int j = 0; j < 4; j++) {
          upper[i][j] = code3(crop(decode(4, i), 4, j));
          lower[i][j] = code3(crop(decode(4, i * 6561), 4, j));
        }
      for (auto u : upper)
        for (auto l : lower) {
          evaluate(4, &gap, [&](int i) { return small.at(u[i] + l[i]); });
          ++total;
        }
      assert(total == 43046721);
    }
    cout << "width tested " << n << " arrays " << total << " positive "
         << positive[n] << " wildcard " << countWild[n] << " overestimates "
         << loose[n] << " negative gap " << tight[n] << endl;
    last = std::move(next);
  }
  for (int n : {3, 4})
    assert(countWild[n] > 0 && tight[n] > 0 && loose[n] > 0);
}
} // namespace audit
int main() { audit::run(); }
