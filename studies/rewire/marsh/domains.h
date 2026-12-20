// Bit 0 = wall, bit r = distance r. Only remove values by necessary conditions.
#ifdef NDEBUG
#error Enable assertions
#endif
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
using namespace std;
using Word = uint64_t;
constexpr int N = 546;
using State = array<Word, N>;
struct List {
  int n = 0, a[4];
  int *begin() { return a; }
  int *end() { return a + n; }
};
List nb[N];
// Work list for the predecessor and unit distance constraints of ember.
struct Work {
  int stack[N], top = 0;
  bool seen[N]{};
  void push(int p) {
    if (!seen[p]) {
      stack[top++] = p;
      seen[p] = true;
    }
  }
  void add(int p) {
    push(p);
    for (int u : nb[p])
      push(u);
  }
  bool run(State &d) {
    while (top) {
      int p = stack[--top];
      seen[p] = false;
      Word v = d[p];
      if (v < 3)
        continue;
      Word any = 0, both = 0;
      for (int u : nb[p]) {
        Word r = d[u];
        if (!(r & 1))
          v &= (r << 1) | (r >> 1) | 1;
        both |= any & r;
        any |= r;
      }
      v &= (any << 1) | 3;
      if (!v)
        return false;
      if (v != d[p]) {
        d[p] = v;
        for (int u : nb[p])
          push(u);
      }
      if (v & 1)
        continue;
      for (int u : nb[p]) {
        // Union of all neighbour masks except u.
        Word outside = both | (any & ~d[u]);
        Word free = v & ((outside << 1) | 3);
        Word accept = (v >> 1) | (free << 1) | Word(free != 0);
        Word a = d[u] & accept;
        if (!a)
          return false;
        if (a != d[u]) {
          d[u] = a;
          add(u);
          push(p);
        }
      }
    }
    return true;
  }
};
// Test individual values without committing to any of the trials.
bool reduce(State &d) {
  Work init;
  for (int p = N - 1; p >= 0; p--)
    init.push(p);
  if (!init.run(d))
    return false;
  bool changed;
  do {
    changed = false;
    for (int p = 0; p < N; p++) {
      Word val = d[p];
      if (!(val & (val - 1)))
        continue;
      Word keep = 0;
      for (Word m = val; m; m &= m - 1) {
        Word one = m & -m;
        State u = d;
        u[p] = one;
        Work w;
        w.add(p);
        if (w.run(u))
          keep |= one;
      }
      if (!keep)
        return false;
      if (val != keep) {
        d[p] = keep;
        Work w;
        w.add(p);
        if (!w.run(d))
          return false;
        changed = true;
      }
    }
  } while (changed);
  return true;
}
