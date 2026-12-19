// Check real boards for all layers, then pack disjoint sets of conflicts.
#include "domains.h"
#include <map>
#include <queue>
long long nodes = 0, stop;
int strategy;
bool solve(State &d) {
  if (++nodes > stop)
    return false;
  int v = -1, weight = 100000000;
  for (int j = 0; j < N; j++) {
    Word a = d[j];
    if (a & (a - 1)) {
      int c = 0;
      if (strategy == 0)
        c = int(a & 1) * 1000000 + __builtin_popcountll(a) * 1000 + j;
      else if (strategy == 1)
        c = int(a & 1) * 1000000 + __builtin_popcountll(a) * 1000 - j;
      else if (strategy == 2)
        c = __builtin_popcountll(a) * 1000 + j;
      else if (strategy == 3)
        c = __builtin_popcountll(a) * 1000 - j;
      else if (strategy == 4)
        c = j;
      else
        c = -j;
      if (c < weight) {
        weight = c;
        v = j;
      }
    }
  }
  if (v < 0)
    return true;
  for (Word m = d[v]; m; m &= m - 1) {
    State t = d;
    t[v] = m & -m;
    Work w;
    w.add(v);
    if (w.run(t) && solve(t)) {
      d = t;
      return true;
    }
  }
  return false;
}
bool find(State &d) {
  for (strategy = 0; strategy < 6; strategy++) {
    stop = nodes + 500;
    if (solve(d))
      return true;
    if (nodes <= stop)
      return false;
  }
  throw runtime_error("no witness within search budget");
}
bool check(State d, const State &allow, int size) {
  int n = 0, f = 0;
  int first = 0;
  int dist[N] = {};
  for (int i = 0; i < N; i++) {
    assert(allow[i] & d[i]);
    if (d[i] == 2)
      first = i;
    assert(!(d[i] & (d[i] - 1)));
    n += d[i] > 1;
  }
  queue<int> work;
  work.push(first);
  dist[first] = 1;
  while (!work.empty()) {
    int i = work.front();
    work.pop();
    n--;
    assert(dist[i] <= 37 && d[i] == (Word(1) << dist[i]));
    f += dist[i] == 37;
    for (int u : nb[i])
      if (!dist[u] && d[u] > 1) {
        dist[u] = dist[i] + 1;
        work.push(u);
      }
  }
  return !n && f == size;
}

struct Pair {
  State a, b;
};
using ListV = vector<int>;
bool push(Pair &p, const ListV &same) {
  for (;;) {
    Work x, y;
    for (int i : same) {
      auto a = p.a[i], b = p.b[i];
      if (a == 1 && b != 1) {
        if (!(b & 1))
          return false;
        p.b[i] = 1;
        y.add(i);
      }
      if (b == 1 && a != 1) {
        if (!(a & 1))
          return false;
        p.a[i] = 1;
        x.add(i);
      }
      if (!(a & 1) && (b & 1)) {
        if (b == 1)
          return false;
        p.b[i] &= ~Word(1);
        y.add(i);
      }
      if (!(b & 1) && (a & 1)) {
        if (a == 1)
          return false;
        p.a[i] &= ~Word(1);
        x.add(i);
      }
    }
    if (!x.top && !y.top)
      return true;
    if (!x.run(p.a) || !y.run(p.b))
      return false;
  }
}

// A failure proves that some position in 'same' has to change.
bool conflict(const Pair &p, const ListV &same) {
  Pair q = p;
  return !push(q, same);
}
int bound(const Pair &p, int limit, int h) {
  ListV both;
  int spent = 0;
  for (int i = 0; i < N; i++) {
    auto a = p.a[i], b = p.b[i];
    if (a == 1 && b == 1)
      continue;
    if (!(a & 1) && !(b & 1))
      continue;
    if ((a == 1 && !(b & 1)) || (b == 1 && !(a & 1)))
      spent++;
    else
      both.push_back(i);
  }
  assert(spent == h);
  while (conflict(p, both)) {
    if (++spent > limit)
      break;
    ListV removed;
    // Shrink the conflict. Return only the removed coordinates to the pool.
    for (int n = int(both.size()); n > 0; --n) {
      int x = both.back();
      both.pop_back();
      if (conflict(p, both))
        removed.push_back(x);
      else
        both.insert(both.begin(), x);
    }
    assert(!both.empty() && conflict(p, both));
    both.swap(removed);
  }
  return spent;
}
constexpr int K = (N + 63) / 64;
struct Row {
  Word a[K]{}, b[K]{};
  int i;
};
int diff(const Row &x, const Row &y) {
  int d = 0;
  for (int h = 0; h < K; h++)
    d += __builtin_popcountll((x.a[h] & ~y.b[h]) | (y.a[h] & ~x.b[h]));
  return d;
}
vector<Row> p[7];

vector<State> saved(1);
void compare(int t, int u, int limit) {
  int best = N, near = 0, remain = 0;
  for (const auto &x : p[t])
    for (const auto &y : p[u]) {
      int h = diff(x, y);
      best = min(h, best);
      if (h > limit)
        continue;
      near++;
      int lower = bound({saved[x.i], saved[y.i]}, limit, h);
      assert(lower >= limit);
      if (lower == limit) {
        cout << t << u << " " << h << " " << x.i << " " << y.i << "\n";
        remain++;
      }
    }
  cerr << "pair " << t << u << " " << p[t].size() * p[u].size() << " " << best
       << " " << near << " " << remain << endl;
}
int main() {
  ios::sync_with_stdio(false);
  cin.tie(nullptr);
  int n, point, t, count;
  cin >> n >> point;
  assert(n == N);
  State init;
  for (int i = 0; i < N; i++) {
    cin >> init[i] >> nb[i].n;
    assert(nb[i].n <= 4);
    for (int &u : nb[i]) {
      cin >> u;
      assert(u >= 0 && u < N);
    }
  }
  cin >> count;
  saved.reserve(count + 1);
  map<int, int> bad;
  for (int id = 1; id <= count; id++) {
    string s;
    cin >> t >> s;
    assert(cin && s.size() == (N + 3) / 4);
    State d = init;
    int size = 0;
    for (int i = 0; i < N; i++) {
      char ch = s[s.size() - 1 - i / 4];
      int k = ch <= '9' ? ch - '0' : ch - 'a' + 10;
      if (k >> (i % 4) & 1) {
        d[i] = Word(1) << 37;
        size++;
      }
    }
    if (!reduce(d)) {
      bad[t]++;
      saved.emplace_back();
      continue;
    }
    saved.push_back(d);
    assert(d[point] == (t ? (Word(1) << (38 - 2 * t)) : 65537));
    for (Word m = d[point]; m; m &= m - 1) {
      State x = d;
      x[point] = m & -m;
      Work w;
      w.add(point);
      assert(w.run(x) && find(x) && check(x, d, size));
    }
    Row r;
    r.i = id;
    for (int i = 0; i < N; i++) {
      if (!(d[i] & 1))
        r.a[i / 64] |= Word(1) << (i % 64);
      if (d[i] > 1)
        r.b[i / 64] |= Word(1) << (i % 64);
    }
    p[t].push_back(r);
    if (id % 10000 == 0)
      cerr << "layers " << id << endl;
  }
  assert(count == 109966 && bad.size() == 2 && bad[0] == 12 && bad[2] == 12);
  assert(p[0].size() == 24 && p[2].size() == 96742 && p[4].size() == 13020 &&
         p[6].size() == 156);
  cerr << "real " << count - 24 << endl;
  int a, b, k;
  while (cin >> a >> b >> k)
    compare(a, b, k);
}
