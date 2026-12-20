#include "panes.h"
#include <cassert>
#include <string>
#ifdef NDEBUG
#error Enable assertions
#endif

// Direct coordinate check. Store the label in the low nibble, the distance
// in the high nibble. Distances on the boundary of a window are forgotten.
namespace test {
using namespace patchwork;
using Tile = vector<vector<int>>;
Tile crop(const Tile &g, int r, int c, int h, int w) {
  Tile x(h, vector<int>(w));
  for (int i = 0; i < h; i++)
    for (int j = 0; j < w; j++)
      x[i][j] =
          g[r + i][c + j] & ((i && j && i + 1 < h && j + 1 < w) ? 255 : 15);
  return x;
}
Tile flip(Tile g) {
  reverse(g.begin(), g.end());
  return g;
}
Tile transpose(Tile g) {
  for (unsigned i = 0; i < g.size(); i++)
    for (unsigned j = 0; j < i; j++)
      swap(g[i][j], g[j][i]);
  return g;
}
Tile turn(Tile g) { return flip(transpose(g)); } // counterclockwise
vector<Tile> orbit(Tile g) {
  vector<Tile> out;
  for (int i = 0; i < 4; i++, g = turn(g)) {
    out.push_back(g);
    out.push_back(transpose(g));
  }
  return out;
}
vector<Tile> examples() {
  vector<Tile> out;
  for (int t = 0; t < 5; t++) {
    Tile x(10, vector<int>(10));
    for (int i = 0; i < 10; i++)
      for (int j = 0; j < 10; j++) {
        int a = i % 3, b = j % 3;
        int h[] = {0, (i + j) % 2, (a + 2 * b) % 3,
                   (i * i + 3 * j + 5 * i * j + 1) % 11, 5};
        int d[] = {11, 1 + i % 2, 3 * a + b,
                   (i + 5 * j * j + 3 * i * j + 7) % 12,
                   (i * i + j * 7 + i * j) % 12};
        x[i][j] = h[t] + 16 * d[t];
      }
    out.push_back(x);
  }
  return out;
}
void run() {
  auto samples = examples();
  vector<Tile> actual;
  Parts five;
  int compared = 0;
  for (int n = 4; n <= 9; n++) {
    set<Tile> wanted;
    for (const auto &g : samples)
      for (int r = 0; r + n <= 10; r++)
        for (int c = 0; c + n <= 10; c++)
          for (auto t : orbit(crop(g, r, c, n, n)))
            wanted.insert(t);
    if (n == 4) {
      for (const auto &t : wanted) {
        Small x{0, 0, 1};
        for (int i = 0; i < 4; i++)
          for (int j = 0; j < 4; j++) {
            x.digits |= U(t[i][j] & 15) << (4 * (4 * i + j));
            if (t[i][j] >= 16)
              x.dist |= (t[i][j] >> 4) << (4 * (2 * i + j - 3));
          }
        Small rep = x;
        for (int i = 1; i < 8; i++)
          rep = min(rep, x.view(i));
        pool.push_back(rep);
      }
      form();
      for (int j = 0; j < (int)edges.size(); j++) {
        Tile t(4, vector<int>(4));
        Small x{oriented[j], edges[j].dist, 1};
        for (int a = 0; a < 4; a++)
          for (int b = 0; b < 4; b++) {
            t[a][b] = x.label(a, b);
            if (a > 0 && a < 3 && b > 0 && b < 3)
              t[a][b] += 16 * x.radius(a, b);
          }
        actual.push_back(t);
      }
    } else {
      map<Tile, int> id;
      for (int i = 0; i < (int)actual.size(); i++)
        id[actual[i]] = i;
      auto key = [&](Tile x) {
        Quad q;
        for (auto &e : q) {
          e = id.at(crop(x, 0, 0, n - 1, n - 1));
          x = turn(x);
        }
        return q;
      };
      map<Quad, Tile> cases;
      for (auto &x : wanted)
        assert(cases.emplace(key(x), x).second);
      Patterns chosen;
      sweep(false, 0, [&](const Quad &q, int score) {
        assert(score == 4);
        if (cases.count(q))
          chosen.emplace_back(q, 1);
      });
      variables.clear();
      int joins = 0;
      for (auto &x : samples)
        for (auto &g : orbit(x))
          for (int r = 0; r + n <= 10; r++)
            for (int c = 0; c + n < 10; c++) {
              Quad a = key(crop(g, r, c, n, n)),
                   b = key(crop(g, r, c + 1, n, n));
              int u = index(a[1], a[2]), v = index(b[3], b[0]);
              assert((!u && !v) || (u ^ v) == 1);
              joins++;
            }
      cout << "opposing strip pairs " << joins << endl;
      if (n == 6) {
        Scale scale{};
        for (int i = 0; i < 56; ++i)
          scale.shift[i] = i;
        for (const auto &[q, tile] : cases) {
          int d = 11;
          for (int x : {2, 3})
            for (int y : {2, 3})
              d = min(d, tile[x][y] >> 4);
          int m = Scale::kind(tile[2][2] >> 4, tile[2][3] >> 4, tile[3][2] >> 4,
                              tile[3][3] >> 4);
          for (int a : q)
            assert(scale.amount(five, a) == m);
          for (int missing = -1; missing < 4; missing++) {
            Quad input = q;
            if (missing >= 0)
              input[missing] = -1;
            Picture p;
            p.build(input, -1, five);
            int i = (missing == 2 || missing == 3) ? 5 : 0;
            int j = (missing == 1 || missing == 2) ? 5 : 0;
            for (int x = 0; x < 6; x++)
              for (int y = 0; y < 6; y++) {
                bool unseen = missing >= 0 && x == i && y == j;
                assert(p.h[6 * x + y] == (unseen ? -1 : tile[x][y] & 15));
                bool known =
                    x > 0 && y > 0 && x < 5 && y < 5 &&
                    !(missing >= 0 && abs(x - i) == 1 && abs(y - j) == 1);
                assert(p.d[6 * x + y] == (known ? tile[x][y] >> 4 : -1));
              }
            assert(p.minimum() == d && scale.amount(p) == m);
            compared++;
          }
        }
        // When a single endpoint is missing the two signs across
        // the common strip must still oppose each other.
        int w = edges.size();
        edges.push_back({-1, -1, w, w, w, 0, 0});
        Prices toll;
        auto charge = [&](int a, int b) {
          U first = along(a, b), second = along(edges[a].rows, edges[b].cols);
          toll.emplace(min(first, second), int(toll.size()) + 1);
          return price(toll, edges, a, b);
        };
        for (const auto &x : samples)
          for (const auto &g : orbit(x))
            for (int r = 0; r + n <= 10; r++)
              for (int c = 0; c + n < 10; c++) {
                Quad a = key(crop(g, r, c, n, n)),
                     b = key(crop(g, r, c + 1, n, n));
                for (int bit = 1; bit < 4; bit++) {
                  int u = charge(bit & 1 ? w : a[1], bit & 2 ? w : a[2]);
                  int v = charge(bit & 2 ? w : b[3], bit & 1 ? w : b[0]);
                  assert(u == -v);
                }
              }
        edges.pop_back();
      }
      actual.clear();
      lift(
          chosen, [&](Quad q) { actual.push_back(cases.at(q)); },
          n == 5 ? &five : nullptr);
    }
    assert(actual.size() == edges.size() && actual.size() == wanted.size());
    assert(set<Tile>(actual.begin(), actual.end()) == wanted);
    map<int, Tile> direct;
    map<Tile, int> inverse;
    auto check = [&](int i, Tile t) {
      assert(direct.emplace(i, t).first->second == t);
      assert(inverse.emplace(t, i).first->second == i);
    };
    for (int i = 0; i < (int)edges.size(); i++) {
      auto e = edges[i];
      const auto &x = actual[i];
      assert(actual[e.mirror] == transpose(x));
      assert(actual[e.rows] == flip(x));
      assert(actual[e.cols] == transpose(flip(transpose(x))));
      check(e.from, crop(x, 1, 0, n - 1, n));
      check(e.to, crop(turn(x), 0, 0, n - 1, n));
    }
    cout << "checked " << n << " by " << n << endl;
  }
  cout << "decoded pictures " << compared << endl;
}
void obstructions() {
  // Interior sections of the three boards from examples.py. No
  // unrecorded center is ruled out in advance. Try all 8 symmetries.
  const char *raw[] = {"001200000034000025000016100000000000",
                       "000000000000100012000000000000000000",
                       "100000000010000023000020000100000000"};
  for (int i = 0; i < 3; i++) {
    Tile t(6, vector<int>(6));
    for (int j = 0; j < 36; j++)
      t[j / 6][j % 6] = raw[i][j] - '0';
    for (auto &u : orbit(t)) {
      original::Check c;
      int h[36];
      for (int j = 0; j < 36; j++)
        h[j] = u[j / 6][j % 6];
      assert((c.test(h) == 0) == (i == 1));
    }
  }
  // A visible high site and a stated radius cannot disagree.
  Picture s;
  s.h[7] = 10;
  s.d[8] = 2;
  assert(!s.consistent());
  s.d[8] = 1;
  assert(s.consistent());
  s.h[7] = -1;
  s.d[8] = 0;
  assert(s.consistent());
  s.h[8] = 0;
  assert(!s.consistent());
  cout << "checked the three examples and the radius test" << endl;
}
} // namespace test
int main() {
  test::run();
  test::obstructions();
}
