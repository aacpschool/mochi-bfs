#include "window.h"
#include <iostream>
#include <string>

int main() {
  using namespace shade;
  initialize();
  int size;
  Int real = 0, tested = 0;
  while (std::cin >> size) {
    Int credit = 0;
    for (int i = 0; i < size; ++i) {
      Grid g;
      std::string code;
      int t, r, regular;
      std::cin >> code >> t >> r >> regular;
      assert(std::cin && code.size() == 16);
      for (int j = 0; j < 16; ++j) {
        int v = code[j] - '0';
        assert(v >= 0 && v <= 5);
        g.v[j / 4][j % 4] = v;
      }
      assert(g.counts()[0] == 16 * t && g.counts()[1] == r);
      credit += score(g) - 16 * unit * t + unit / 2 * r;
      if (!regular)
        continue;
      ++tested;
      assert(g.valid());
      for (int x = 0; x < 2; ++x)
        for (int y = 0; y < 2; ++y) {
          Grid h;
          for (int j = 0; j < 3; ++j)
            for (int k = 0; k < 3; ++k)
              h.v[j][k] = g.v[y + j][x + k];
          assert(h.small());
        }
    }
    Int expected;
    std::cin >> expected;
    assert(std::cin && credit == expected);
    real += size;
  }
  assert(std::cin.eof());
  std::cout << "windows " << real << " away from the top " << tested << '\n';
}
