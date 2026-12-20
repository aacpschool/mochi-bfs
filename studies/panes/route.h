#pragma once
#include <algorithm>
#include <cassert>
#include <cstdint>

// h has one entry per black site, in row-major order. -1 means unknown.
// The original board may have additional centers at sites not marked here.
// Same necessary conditions as physical.h at the next window size.
namespace seven_path {
using Mask = uint64_t;
constexpr Mask unit(int i) { return Mask(1) << i; }
constexpr int n = 7, sites = n * n, cells = (n - 1) * (n - 1);
constexpr Mask all = unit(sites) - 1;
constexpr Mask square = unit(0) | unit(1) | unit(n) | unit(n + 1);
constexpr bool whole(int i, int j) { return 0 <= i && i < n - 1 && 0 <= j && j < n - 1; }
inline Mask visible(int i, int j) {
  Mask f = 0;
  for (int x = i; x <= i + 1; x++)
    for (int y = j; y <= j + 1; y++)
      if (0 <= x && x < n && 0 <= y && y < n)
        f |= unit(n * x + y);
  return f;
}

struct Faces {
  Mask up[4];
  int count;
  void add(Mask f) {
    for (int i = 0; i < count; i++)
      if (!(up[i] & ~f))
        return;
    for (int i = 0; i < count;)
      if (!(f & ~up[i]))
        up[i] = up[--count];
      else
        i++;
    assert(count < 4);
    up[count++] = f;
  }
};

struct Check {
  // Each actual goal must touch a t=1 site. Each recorded 1 must also
  // reach one. Each required path toward or away from the root must
  // leave some possible t>=4 face free of all these t=1 sites.
  Mask goals, marks[cells + sites], available;
  Faces paths[2 * sites];
  int need, used;
  void require(Mask z) {
    z &= available;
    for (int i = 0; i < need; i++)
      if (!(marks[i] & ~z))
        return;
    for (int i = 0; i < need;)
      if (!(z & ~marks[i]))
        marks[i] = marks[--need];
      else
        i++;
    assert(need < cells + sites);
    marks[need++] = z;
  }
  bool search(int begin, Mask occupied) const {
    for (int j = 0; j < need; j++)
      if (!(marks[j] & ~occupied))
        return false;
    for (int i = begin; i < used; i++) {
      const auto &p = paths[i];
      bool done = false;
      for (int j = 0; j < p.count; j++)
        if (!(p.up[j] & ~occupied)) {
          done = true;
          break;
        }
      if (done)
        continue;
      for (int j = 0; j < p.count; j++)
        if (search(i + 1, occupied | p.up[j]))
          return true;
      return false;
    }
    return true;
  }

  // Return zero unless the visible virtual goals cannot all be real.
  int test(const int *h) {
    need = used = 0;
    goals = 0;
    Mask levels[11] = {}, known = 0;
    for (int i = 0; i < sites; i++) {
      assert(-1 <= h[i] && h[i] <= 10);
      if (h[i] >= 0) {
        levels[h[i]] |= unit(i);
        known |= unit(i);
      }
    }
    const Mask fixed = known & ~levels[0], one = levels[1];
    Mask supply = 0, covered = 0;
    for (int x = 0; x < n - 1; x++)
      for (int y = 0; y < n - 1; y++) {
        Mask f = square << (n * x + y);
        if (!(f & ~known) && (f & one) && !(f & (fixed & ~one)))
          supply |= f;
      }
    for (int x = 0; x < n - 1; x++)
      for (int y = 0; y < n - 1; y++) {
        int a = n * x + y;
        Mask f = square << a;
        if ((supply & f) && !(f & ~levels[0])) {
          goals |= unit(a);
          covered |= f;
        }
      }
    // A hidden original center cannot touch a real target. Outside
    // the picture we always permit hidden sites of the needed kind.
    const Mask hidden = all & ~(fixed | covered);
    Mask canFeed = 0, canReach = 0;
    for (int x = -1; x < n; x++)
      for (int y = -1; y < n; y++) {
        Mask f = visible(x, y);
        if (!(f & fixed))
          canReach |= f;
        if (f & (fixed & ~one))
          continue;
        Mask options = f & (one | hidden);
        if (!whole(x, y) || (options & (options - 1)))
          canFeed |= f;
        else if (options)
          canFeed |= f & ~options;
      }
    available = canReach & canFeed & ~fixed;
    for (Mask z = goals; z; z &= z - 1)
      require(square << __builtin_ctzll(z));

    Mask blocked = 0;
    for (Mask z = fixed; z; z &= z - 1) {
      int i = __builtin_ctzll(z), a = h[i];
      for (int direction : {1, -1}) {
        int b = std::min(a + direction, 10);
        // At a truncated 10 the true next level may also be 10.
        Mask allowed = levels[b];
        if (direction < 0 && a == 10)
          allowed |= levels[10];
        Faces p{};
        Mask target = 0;
        bool exterior = false;
        for (int x = i / n - 1; x <= i / n; x++)
          for (int y = i % n - 1; y <= i % n; y++) {
            Mask f = visible(x, y);
            if (f & fixed & ~(levels[a] | allowed))
              continue;
            if (!b) {
              target |= f;
              exterior |= !whole(x, y);
            } else if (!whole(x, y) || (f & ~unit(i) & (allowed | hidden))) {
              p.add(f & available);
            }
          }
        if (!b) {
          if (!exterior)
            require(target);
        } else {
          if (!p.count)
            return 1;
          if (p.count == 1)
            blocked |= p.up[0];
          else {
            assert(used < 2 * sites);
            paths[used++] = p;
          }
        }
      }
    }
    for (int i = 0; i < need; i++)
      if (!(marks[i] & ~blocked))
        return 2;
    return search(0, blocked) ? 0 : 3;
  }
};
} // namespace seven_path
