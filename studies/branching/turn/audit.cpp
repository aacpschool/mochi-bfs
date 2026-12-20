#ifdef NDEBUG
#error Assertions required
#endif
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <vector>

using namespace std;
using Bits = uint32_t;

int envelope(int m, int b) {
  int v = max(m - b, 0);
  while (b < m) {
    v += m - b;
    b *= 2;
  }
  return v;
}
struct Counts {
  long long boards = 0, layers = 0, cuts = 0, tests = 0;
};
void audit(int h, int w, bool every) {
  // No shape restrictions. Even unused components may be open.
  int n = h * w;
  assert(n + w < 32);
  Bits all = (Bits(1) << n) - 1, left = all / ((Bits(1) << w) - 1);
  auto grow = [&](Bits a) {
    return ((a << w) | (a >> w) | ((a & ~left) >> 1) | ((a << 1) & ~left)) & all;
  };
  auto columns = [&](Bits a) {
    Bits b = 0;
    while (a) {
      b |= a;
      a >>= w;
    }
    return b & ((Bits(1) << w) - 1);
  };
  Counts c;
  for (Bits cells = 1; cells <= all; ++cells)
    for (int r = 0; r < (every ? n : 1); ++r) {
      Bits source = Bits(1) << r;
      if (!(source & cells))
        continue;
      c.boards++;
      Bits layers[32] = {source}, seen = source;
      for (int d = 0; layers[d]; ++d) {
        c.layers++;
        Bits targets = layers[d], road = 0, on = targets;
        for (int s = 0; s <= d; ++s) {
          // For cut s, count exactly the union of all shortest
          // paths to the current target layer above the cut.
          road = 0;
          Bits f = on;
          for (int j = d - s; j >= 0; --j) {
            road |= f;
            if (j)
              f = grow(f) & layers[j - 1];
          }
          c.cuts++;
          int v = __builtin_popcount(road);
          int a = __builtin_popcount(road | (road << w));
          Bits cols = columns(targets);
          for (int b = 0; b < w; ++b) {
            int m = __builtin_popcount(cols), q = envelope(m, 2 * (b + s) + 1);
            assert(2 * v >= 2 + q && a >= 2 + q);
            c.tests++;
            if (m == w)
              break;
            cols = (cols | (cols << 1) | (cols >> 1)) & ((1u << w) - 1);
          }
          if (s < d)
            on = grow(on) & layers[d - s - 1];
        }
        layers[d + 1] = grow(layers[d]) & cells & ~seen;
        seen |= layers[d + 1];
      }
    }
  cout << h << "x" << w << (every ? " all" : " corner") << " boards " << c.boards
       << " layers " << c.layers << " cuts " << c.cuts << " tests " << c.tests << endl;
}
int main() {
  audit(3, 4, true);
  audit(4, 4, true);
  audit(4, 5, false);
}
