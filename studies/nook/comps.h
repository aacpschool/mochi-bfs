#include <algorithm>
using namespace std;
int hole_value(int mask, int a, int b) {
  int n = 5 - a, m = 5 - b;
  bool x[4][4] = {};
  for (int i = 0; i < n; i++)
    for (int j = 0; j < m; j++) {
      x[i][j] = true;
      for (int s = i; s < i + a; s++)
        for (int t = j; t < j + b; t++)
          if ((mask >> (4 * s + t)) & 1)
            x[i][j] = false;
    }
  if (n == 2 && m == 2)
    return 0;
  if (m == 2) {
    int score = 0;
    for (int i = 1; i < n - 1; i++)
      for (int j = 0; j < 2; j++)
        if (x[i][j] && !x[i + 1][j] && !x[i - 1][j])
          score += x[i][1 - j] ? -1 : 1;
    return score * 2 / (n - 2);
  }
  if (n == 2) {
    int score = 0;
    for (int j = 1; j < m - 1; j++)
      for (int i = 0; i < 2; i++)
        if (x[i][j] && !x[i][j + 1] && !x[i][j - 1])
          score += x[1 - i][j] ? -1 : 1;
    return score * 2 / (m - 2);
  }
  int val = 0;
  for (int u = 1; u < n - 1; u++)
    for (int v = 1; v < m - 1; v++)
      if (x[u][v]) {
        int xx[16] = {u}, yy[16] = {v}, z = 1;
        x[u][v] = false;
        int x0 = u, x1 = u, y0 = v, y1 = v;
        bool edge = false;
        for (int t = 0; t < z; t++) {
          int p = xx[t], q = yy[t];
          x0 = min(x0, p);
          x1 = max(x1, p);
          y0 = min(y0, q);
          y1 = max(y1, q);
          if (!p || !q || p == n - 1 || q == m - 1)
            edge = true;
          for (int d = 0; d < 4; d++) {
            int i = p + (d == 0) - (d == 1), j = q + (d == 2) - (d == 3);
            if (i >= 0 && i < n && j >= 0 && j < m && x[i][j]) {
              xx[z] = i;
              yy[z++] = j;
              x[i][j] = false;
            }
          }
        }
        if (!edge)
          val += 4 / ((n - 2 - x1 + x0) * (m - 2 - y1 + y0));
      }
  return val;
}
