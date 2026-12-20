#pragma once
#include "route.h"

// Called on the actual reduced boards of sample.cpp. A real
// T must always survive. These checks are independent of every price.
long long trials, partial, actual, excluded;
void trial7(const Board &a, const Cells &goals, P f, int root) {
  if (root <= 10)
    return;
  int label[49];
  for (int i = 0; i < 49; i++) {
    int r = read(a, {f.first + i / 7 - 2, f.second + i % 7 - 2});
    if (r == root)
      return;
    label[i] = min(10, r);
  }
  for (int mask : {0, 1, 3, 5, 9, 10, 15}) {
    int h[49];
    for (int i = 0; i < 49; i++) {
      int r = i / 7, c = i % 7;
      int opaque = (r < 2 ? 1 : r > 4 ? 4 : 0) << (c > 4);
      h[i] = ((c < 2 || c > 4) && (mask & opaque)) ? -1 : label[i];
    }
    seven_path::Check solver;
    bool error = solver.test(h) != 0;
    bool all = true;
    for (int i = 0; i < 49; i++)
      if (solver.goals & seven_path::unit(i)) {
        P z{f.first + i / 7 - 2, f.second + i % 7 - 2};
        assert(target(a, z));
        if (!goals.count(z))
          all = false;
      }
    assert(!error || !all);
    if (mask)
      partial++;
    else
      trials++;
    actual += all;
    excluded += error;
  }
}
