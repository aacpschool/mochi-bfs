// Count local 3-column configurations, including ones which cannot extend to a
// board. One extra row at the top and bottom handles markers next to the frame.
#include <cstdint>
#include <iostream>
#include <stdexcept>

static int bits(int x) { return __builtin_popcount(static_cast<unsigned>(x)); }

int main() {
  std::cout
      << "height accepted tight shared-shortfall fails-without-extension\n";
  for (int h = 1; h <= 9; ++h) {
    const int rows = ((1 << h) - 1) << 1;
    int64_t valid = 0, tight = 0, forced = 0, impossible = 0;
    for (int marks = 2; marks <= rows; marks += 2) {
      if (marks & (marks << 1))
        continue;
      // Each mark has a horizontal edge to the right. R cannot touch either
      // end.
      const int near = (marks << 1) | (marks >> 1);
      const int both = (marks << 1) & (marks >> 1);
      const int free = rows & ~(marks | near);
      for (int left = rows ^ marks;; left = (left - 1) & (rows ^ marks)) {
        for (int mid = free;; mid = (mid - 1) & free) {
          for (int right = free;; right = (right - 1) & free) {
            const int contacts = bits(near & left) + bits(near & right) +
                                 bits(near & (mid << 1)) +
                                 bits(near & (mid >> 1));
            const int balance =
                4 * (bits(marks) + bits(near)) - contacts - 8 * bits(marks);
            // The other neighbor on the same crossing path must avoid R and
            // the other marks. Outside columns are left unconstrained.
            const int back = rows & ~(left | (left << 1) | (left >> 1) | mid);
            const int turn =
                rows & ~(left | right | mid | (mid << 1) | (mid >> 1) | both);
            if (marks & ~(back | (turn << 1) | (turn >> 1))) {
              impossible += balance < 0;
            } else {
              ++valid;
              tight += balance == 0;
              forced += (both & left) != 0;
              if (balance < 0)
                throw std::logic_error("missing credit");
            }
            if (!right)
              break;
          }
          if (!mid)
            break;
        }
        if (!left)
          break;
      }
    }
    std::cout << h << " " << valid << " " << tight << " " << forced << " "
              << impossible << "\n";
  }
}
