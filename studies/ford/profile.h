// Each non-empty profile has two maxima (old + 1, fresh), followed by
// the id of its shape. For its Pareto points sorted by decreasing old,
// set bits of x list the losses in old in increasing order and set bits
// of y list the losses in fresh in decreasing order. A singleton has id 0.
// Equal shapes can be interned irrespective of the two translations.
static_assert(sizeof(unsigned) == 4 && sizeof(U) == 8);
using Pack = U;

int old(Pack v) { return v & 255; }
int fresh(Pack v) { return (v >> 8) & 255; }
int id(Pack v) { return v >> 16; }
Pack increase(Pack v, bool m) {
  assert(old(v) < 255 && fresh(v) < 255);
  return v + (m ? 256 : 1);
}
struct Curve {
  U x, y;
  bool operator==(const Curve &c) const { return x == c.x && y == c.y; }
  U hash() const {
    U v = (x * 0x9e3779b97f4a7c15ULL) ^ y;
    v ^= v >> 30;
    v *= 0xbf58476d1ce4e5b9ULL;
    return v ^ (v >> 31);
  }
};
vector<Curve> curves{{1, 1}};
vector<int> bucket(1 << 15);
int slot(Curve c) {
  unsigned n = bucket.size(), h = c.hash() & (n - 1);
  while (bucket[h] && !(curves[bucket[h]] == c))
    h = (h + 1) & (n - 1);
  return h;
}
int number(Curve c) {
  if (c == Curve{1, 1})
    return 0;
  int j = slot(c);
  if (bucket[j])
    return bucket[j];
  int k = curves.size();
  assert(0 < k && k < (1 << 27));
  curves.push_back(c);
  bucket[j] = k;
  if (10 * k > int(bucket.size()) * 7) {
    bucket.assign(2 * bucket.size(), 0);
    for (int i = 1; i <= k; i++)
      bucket[slot(curves[i])] = i;
  }
  return k;
}
struct Cache {
  U key = 0;
  int value = 0;
};
Cache memo[1 << 20];
int most(U v) { return 63 - __builtin_clzll(v); }
template <class F> void eachPoint(Pack p, F f) {
  if (!p)
    return;
  assert(old(p));
  Curve c = curves[id(p)];
  while (c.x) {
    int a = __builtin_ctzll(c.x), b = most(c.y);
    assert(old(p) > a && fresh(p) >= b);
    f(old(p) - 1 - a, fresh(p) - b);
    c.x &= c.x - 1;
    c.y ^= 1ULL << b;
  }
}
int best(Pack v) {
  int m = 0;
  eachPoint(v, [&](int o, int n) { m = max(m, o + n + 1); });
  return m;
}
// Merge in order of increasing loss in old. Keep only strict
// improvements in fresh. Every loss fits here or the check fails.
int zip(Pack a, Pack b) {
  Curve s = curves[id(a)], t = curves[id(b)], out{};
  int dx = old(a) - old(b), y = max(fresh(a), fresh(b));
  int ds = y - fresh(a), dt = y - fresh(b), prev = 256;
  while (s.x || t.x) {
    int u = s.x ? __builtin_ctzll(s.x) : 256;
    int v = t.x ? __builtin_ctzll(t.x) + dx : 256;
    int w = 256;
    if (u <= v) {
      int m = most(s.y);
      w = m + ds;
      s.x &= s.x - 1;
      s.y ^= 1ULL << m;
    }
    if (u >= v) {
      int m = most(t.y);
      w = min(w, m + dt);
      t.x &= t.x - 1;
      t.y ^= 1ULL << m;
    }
    if (w < prev) {
      assert(min(u, v) < 64 && w < 64);
      out.x |= 1ULL << min(u, v);
      out.y |= 1ULL << w;
      prev = w;
      if (!w)
        break;
    }
  }
  assert(out.x & out.y & 1);
  return number(out);
}
Pack pointwise(Pack a, Pack b) {
  if (a == b || !b)
    return a;
  if (!a)
    return b;
  if (old(a) < old(b))
    swap(a, b);
  if (fresh(a) >= fresh(b) &&
      (id(a) == id(b) || fresh(a) - most(curves[id(a)].y) >= fresh(b)))
    return a;
  int z;
  assert(abs(fresh(a) - fresh(b)) < 128);
  if (id(a) >= (1 << 24) || id(b) >= (1 << 24))
    z = zip(a, b);
  else {
    // Exact cache key: both shape ids and both relative offsets.
    U key = (a & ~65535ULL) << 24 | (b & ~65535ULL) | ((old(a) - old(b)) << 8) |
            (fresh(a) - fresh(b) + 128);
    auto &e = memo[((key ^ (key >> 32)) * 0x9e3779b97f4a7c15ULL) >> 44];
    if (key != e.key)
      e = {key, zip(a, b)};
    z = e.value;
  }
  return old(a) + 256 * max(fresh(a), fresh(b)) + (U(z) << 16);
}
void dump(ofstream &f, U k, Pack v) {
  unsigned char tmp[128];
  int n = 0;
  eachPoint(v, [&](int o, int m) {
    tmp[n++] = old(v) - 1 - o;
    tmp[n++] = fresh(v) - m;
  });
  uint32_t z = (v & 65535) | (n << 16);
  f.write((char *)&k, 8);
  f.write((char *)&z, 4);
  f.write((char *)tmp, n);
}
bool readRow(ifstream &f, U &k, Pack &v) {
  if (!f.read((char *)&k, 8)) {
    assert(!f.gcount() && f.eof());
    return false;
  }
  uint32_t z = 0;
  f.read((char *)&z, 4);
  int n = z >> 16;
  assert(f && n && n <= 128 && !(n & 1));
  unsigned char tmp[128];
  f.read((char *)tmp, n);
  assert(f);
  Curve c{};
  for (int i = 0; i < n; i += 2) {
    assert(tmp[i] < 64 && tmp[i + 1] < 64);
    c.x |= 1ULL << tmp[i];
    c.y |= 1ULL << tmp[i + 1];
  }
  assert((c.x & 1) && (c.y & 1) && __builtin_popcountll(c.x) == n / 2 &&
         __builtin_popcountll(c.y) == n / 2);
  v = (U(number(c)) << 16) | (z & 65535);
  return true;
}
