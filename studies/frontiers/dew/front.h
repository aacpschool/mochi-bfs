#pragma once
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <stdexcept>

namespace dew {
using Wide = __uint128_t;
using Small = std::uint64_t;

struct Frame {
  int w, h, b;
};

// Cells are scanned one face at a time. The four slots in the next face are
// A P   with A about to disappear and T the new letter.
// Q T   Slots 1..w-1 follow the staircase, slot 0 holds the extra corner.
template <class Key, int bits> struct Frontier {
  static constexpr int fresh = (1 << (bits - 2)) - 1;
  static constexpr Key closed = Key(1) << (sizeof(Key) == 8 ? 63 : 95);
  static constexpr int gateShift = 70;
  Frame frame;
  int cap;
  Frontier(Frame frame, int cap) : frame(frame), cap(cap) {
    if (frame.w + cap > fresh || bits * frame.w > (sizeof(Key) == 8 ? 63 : 95))
      throw std::runtime_error("frontier is too wide");
  }
  static int get(Key k, int i) { return (k >> (bits * i)) & ((1 << bits) - 1); }
  static Key put(Key k, int i, int v) {
    return k ^ (Key(v ^ get(k, i)) << (bits * i));
  }
  Key initial() const {
    Key k = 0;
    for (int i = 1; i < frame.w; i++)
      k = put(k, i, 3);
    return k;
  }
  // Two low bits certify a predecessor (+1) and a private successor (+2).
  // Empty and high corners carry both bits. High components use ids >= cap.
  int label(int v) const { return std::min(cap, v >> 2); }
  int tag(int v) const { return (v >> 2) >= cap ? v >> 2 : 0; }
  static int positive(int t) { return t ? t : 100; }
  static bool up(int x, int y) { return !y || y == x || y == x + 1; }
  static bool down(int x, int y) { return !y || y == x - 1; }
  static bool twoLeft(int v, int a, int b) {
    int t = v >> 2;
    switch (v & 3) {
    case 3:
      return true;
    case 1:
      return down(t, a) || down(t, b);
    case 2:
      return up(t, a) || up(t, b);
    default:
      return (up(t, a) && down(t, b)) || (up(t, b) && down(t, a));
    }
  }
  static bool oneLeft(int v, int a, int b) {
    int t = v >> 2;
    switch (v & 3) {
    case 3:
      return true;
    case 1:
      return down(t, a) && down(t, b);
    case 2:
      return up(t, a) && up(t, b);
    default:
      return false;
    }
  }
  // Merge high components on a pure high face. Canonically number the survivors
  // from cap upwards. 1 is reserved as a marker, distinct from every id.
  Key merge(Key k, int a, int p, int q, int t, bool pure, bool past) const {
    int old = tag(a), north = tag(p), west = tag(q),
        added = t == cap ? fresh : 0;
    if (added && (k & closed))
      return 0;
    if (!(old | north | west | added))
      return k;
    int id[fresh + 1] = {};
    if (pure)
      for (int i : {old, north, west, added})
        if (i)
          id[i] = 1;
    int next = cap, joint = 0;
    bool remains = !old;
    for (int i = 0; i < frame.w; i++) {
      int v = tag(get(k, i));
      if (!v)
        continue;
      if (id[v] == 1) {
        if (!joint)
          joint = next++;
        if (id[old] == 1)
          remains = true;
        k = put(k, i, 4 * joint + 3);
      } else {
        if (v == old)
          remains = true;
        if (!id[v])
          id[v] = next++;
        k = put(k, i, 4 * id[v] + 3);
      }
    }
    if (!remains) {
      if (!past || next > cap)
        return 0;
      k |= closed;
    }
    return k;
  }
  // R reverses both axes. E exchanges the roles of even and odd cells.
  // For E the three phases are: before root, root column, beyond root.
  template <bool R, bool E, class Visit>
  void emit(Key k, int i, int j, Visit &&visit) const {
    static_assert(!E || (!R && sizeof(Key) > 8));
    const auto [w, h, b] = frame;
    const bool last = i == h, bottom = j == w;
    const int col = R ? h - i : i;
    const bool side = R ? j == w - 1 : j == 1;
    bool ban = R ? (bottom && col <= b) : (j == 1 && col <= b + 1);
    bool past = R ? col < b : col > b;
    int from = 0, to = last || bottom ? 0 : cap;
    int gate = 0;
    if constexpr (E) {
      gate = (k >> gateShift) & 3;
      ban = bottom || last || i == 1 || j == 1 || (j == 2 && gate != 2);
      past = gate == 2;
      if (j == 1 && !gate && i == h - 2)
        from = cap;
      if (j == 1 && gate == 1)
        to = 0;
    } else if (side && col <= b + 1) {
      from = to = col == b ? cap : 0;
    }
    int A = j == 1 ? 3 : get(k, 0), P = bottom ? 3 : get(k, j),
        Q = j == 1 ? 3 : get(k, j - 1);
    int f = label(A), g = label(P), r = label(Q);
    if (!oneLeft(A, g, r))
      return;
    int next = j + 1 < w ? label(get(k, j + 1)) : 0,
        prev = j <= 2 ? 0 : label(get(k, j - 2));
    int hi0 = std::max({f, g, r}),
        lo0 = std::min({positive(f), positive(g), positive(r)});
    for (int t = from; t <= to; t++) {
      if constexpr (E)
        if (j == 1 && !gate && t && t != cap)
          continue;
      int hi = std::max(hi0, t), lo = std::min(lo0, positive(t));
      bool step = !ban && lo + 1 == hi;
      bool point = !ban && hi == 1;
      bool only = (point || step) &&
                  ((f == hi) + (g == hi) + (r == hi) + (t == hi) == 1);
      auto flags = [&](int y) {
        return int(step && y == lo) + 2 * int(only && y == hi);
      };
      if (((A | flags(f)) & 3) != 3)
        continue;
      int x = P | flags(g), y = Q | flags(r),
          z = (t == cap ? 4 * fresh + 3
               : t      ? 4 * t
                        : 3) |
              flags(t);
      if (!bottom && !oneLeft(x, next, t))
        continue;
      if (j != 1 && (last ? (y & 3) != 3 : !twoLeft(y, prev, t)))
        continue;
      Key v = put(k, 0, bottom ? 0 : x);
      if (!bottom)
        v = put(v, j, z);
      if (j > 1)
        v = put(v, j - 1, last ? 0 : y);
      if constexpr (E)
        if (j == 1 && ((!gate && t) || gate == 1))
          v += Key(1) << gateShift;
      v = merge(v, A, P, Q, t, !ban && lo == cap, past);
      if (v)
        visit(v, t, int(point));
    }
  }
};
using Short = Frontier<Small, 6>;
using Even = Frontier<Wide, 6>;
using Long = Frontier<Wide, 8>;
} // namespace dew
