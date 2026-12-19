#include "../../ford/grid.h"
#include <bitset>
#include <unordered_map>
constexpr int K = 48;
using B = unsigned char;
using Cap = array<B, K>;
struct Row {
  U k;
  Cap a;
};
constexpr U fixedLabels() {
  U m = 0;
  for (int i = 0; i < 7; i++)
    m |= 60ULL << (6 * i);
  return m;
}
// cap[i] = 1 + best old for >=i new. Zero is impossible.
bool next(ifstream &f, U &k, Cap &c) {
  if (!f.read((char *)&k, 8)) {
    assert(!f.gcount() && f.eof());
    return false;
  }
  unsigned z;
  f.read((char *)&z, 4);
  int n = z >> 16;
  assert(f && n > 0 && n <= 128 && !(n & 1));
  B d[128];
  f.read((char *)d, n);
  assert(f);
  int o = z & 255, m = (z >> 8) & 255, start = 0;
  assert(m < K && d[0] == 0 && d[n - 1] == 0);
  for (int i = 0; i < n; i += 2) {
    int finish = m - d[i + 1];
    assert(finish >= start && o > d[i]);
    fill(c.begin() + start, c.begin() + finish + 1, o - d[i]);
    start = finish + 1;
  }
  fill(c.begin() + start, c.end(), 0);
  return true;
}
void save(ofstream &f, const Row &a) {
  int last = 0;
  for (int i = 0; i < K; i++)
    if (a.a[i])
      last = i;
  B d[128];
  int n = 0;
  for (int i = 0; i <= last; i++)
    if (i == last || a.a[i] != a.a[i + 1]) {
      d[n++] = a.a[0] - a.a[i];
      d[n++] = last - i;
    }
  unsigned z = a.a[0] + (last << 8) + (n << 16);
  f.write((char *)&a.k, 8);
  f.write((char *)&z, 4);
  f.write((char *)d, n);
}
void enlarge(Cap &out, const Cap &a, int gain = 0) {
  for (int i = 0; i < K; i++)
    out[i] = max(out[i], B(a[i] ? a[i] + gain : 0));
}
vector<Row> readAll(const char *path) {
  ifstream f(path, ios::binary);
  assert(f);
  vector<Row> rows;
  Row r;
  while (next(f, r.k, r.a))
    rows.push_back(r);
  return rows;
}
