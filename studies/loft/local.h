#pragma once
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
using namespace std;
using U = uint64_t;
using S = int64_t;
#include "depth.h"
constexpr int dx[4] = {0, 0, 1, 1};
constexpr int dy[4] = {0, 1, 0, 1};

// On a 3x3 block, -1 stands for unseen. Every retained point
// needs an upward face and a distinct, private downward face.
struct Block {
  int g[4][4];
  int get(int i, int j, int n = 4) const {
    if (i < 0 || j < 0 || i >= n || j >= n)
      return -1;
    return g[i][j];
  }
  bool incident(int i, int j, int n = 3, int K = 7) const {
    int k = g[i][j];
    if (k == 0)
      return true;
    int up = 0, down = 0;
    for (int d = 0; d < 4; d++) {
      bool unseen = false;
      int low = 100, high = 0;
      for (int b = 0; b < 4; b++)
        if (d != b) {
          int z = get(i - dx[d] + dx[b], j - dy[d] + dy[b], n);
          if (z < 0)
            unseen = true;
          if (z > 0)
            low = min(low, z), high = max(high, z);
        }
      int h = min(K, k + 1);
      if (low >= k && high <= h && (unseen || high == h))
        up |= 1 << d;
      if (high == 0 ? k == 1 || unseen
                    : low == high && (high == k - 1 || (k == K && high == K)))
        down |= 1 << d;
    }
    for (int a = 0; a < 4; a++)
      if (up >> a & 1)
        for (int b = 0; b < 4; b++)
          if ((down >> b & 1) && a != b) {
            if (dx[a] == dx[b] && get(i + 1 - 2 * dx[a], j, n) > 0)
              continue;
            if (dy[a] == dy[b] && get(i, j + 1 - 2 * dy[a], n) > 0)
              continue;
            return true;
          }
    return false;
  }
  bool admissible() const {
    if (!incident(1, 1))
      return false;
    for (int i = 0; i < 3; i++)
      for (int j = 0; j < 3; j++)
        if ((i != 1 || j != 1) && !incident(i, j))
          return false;
    return true;
  }
  // Is there an alternative k for this child in a fully visible face?
  bool alternative(int x, int y, int i, int j, int k) const {
    for (int d = 0; d < 4; d++) {
      int u = x - dx[d], v = y - dy[d];
      if (u < 0 || u > 2 || v < 0 || v > 2)
        continue;
      bool other = false, valid = true;
      for (int b = 0; b < 4; b++) {
        int s = u + dx[b], t = v + dy[b], z = g[s][t];
        if (z != 0 && z != k && z != k - 1)
          valid = false;
        if (z == k && (s != i || t != j))
          other = true;
      }
      if (valid && other)
        return true;
    }
    return false;
  }
  bool lower(int i, int j, int k) const {
    for (int d = 0; d < 4; d++) {
      bool valid = true, available = false;
      for (int b = 0; b < 4; b++)
        if (d != b) {
          int x = i - dx[d] + dx[b], y = j - dy[d] + dy[b], z = get(x, y);
          if (z > 0 && z != k - 1)
            valid = false;
          if (z < 0 || (z == k - 1 && !alternative(x, y, i, j, k)))
            available = true;
        }
      if (valid && available)
        return true;
    }
    return false;
  }
  bool exclusive(int i, int j) const {
    // Only called at one of the four interior sites with label 1.
    for (int d = 0; d < 4; d++) {
      int x = i - dx[d], y = j - dy[d];
      if (g[x][y] + g[x + 1][y] + g[x][y + 1] + g[x + 1][y + 1] != 1)
        continue;
      for (int u = x - 1; u <= x + 1; u++)
        for (int v = y - 1; v <= y + 1; v++) {
          bool ok = true;
          for (int b = 0; b < 4; b++) {
            int p = u + dx[b], q = v + dy[b];
            if (get(p, q) > 0 || alternative(p, q, i, j, 1)) {
              ok = false;
              break;
            }
          }
          if (ok)
            return true;
        }
    }
    return false;
  }
  bool possible(int K = 7) const {
    for (int i = 0; i < 4; i++)
      for (int j = 0; j < 4; j++) {
        int k = g[i][j];
        if (k > 1 && k < K && !lower(i, j, k))
          return false;
        if (k == 1 && i >= 1 && i <= 2 && j >= 1 && j <= 2 && !exclusive(i, j))
          return false;
      }
    return true;
  }
  bool escapes(int high, int occupied) const {
    int a = high & 0xf99f;
    if (a == high)
      return true;
    while (true) {
      int old = a;
      for (int i = 0; i < 3; i++)
        for (int j = 0; j < 3; j++) {
          int face = 0x33 << (4 * i + j);
          if ((face & a) && !(face & (occupied ^ high)))
            a |= face & high;
        }
      if (a == high)
        return true;
      if (a == old)
        return false;
    }
  }
  bool target() const {
    if (g[1][1] || g[1][2] || g[2][1] || g[2][2])
      return false;
    for (int x = 1; x <= 2; x++)
      for (int y = 1; y <= 2; y++)
        if (alternative(x, y, -1, -1, 1))
          return true;
    return false;
  }
};
