#include "grid.h"
int main(int argc, char **argv) {
  assert(argc == 6);
  Board g;
  g.read();
  // kind of face: 0 new, 1 old, 2 unavailable in this early path.
  int kind[16][11] = {}, n;
  bool noArms;
  cin >> noArms >> n;
  assert(cin && !noArms && n >= 0 && n <= 150);
  for (int i = 0; i < n; i++) {
    int x, y, t;
    cin >> x >> y >> t;
    assert(cin && 1 <= x && x <= 15 && 1 <= y && y <= 10 && (t == 1 || t == 2));
    kind[x][y] = t;
  }
  const int r = g.r;
  bool bottom = g.part;
  int l = atoi(argv[3]), mod = atoi(argv[4]), res = atoi(argv[5]);
  assert(l >= 6 && l <= 3500 && mod >= 1 && res >= 0 && res < mod);
  Table A(l << 16), B(l << 16);
  // If (r,4) is 8, reserve bit 1 until we see the second of its
  // two possible predecessor faces. The high bit records a legal L19 face.
  // For r=7 below the cut we already split on the L17 obligation,
  // so we can reuse bit 0 to carry the L19 answer.
  bool core = g.site[r][4].fixed == 8;
  int before = bottom && r == 7 ? 2 : 3;
  int space = before, peak = 0;
  bool branched = false;
  long long total = 0;
  auto live = g.start;
  int coarse = g.site[r][4].bits ? 14 : core ? 12 : 18;
  // The small leftover in case 1 uses just the two flags and a salt.
  if (bottom && r == 7 && coarse == 18 && mod % 36 != 0) {
    assert(!(mod & (mod - 1)));
    coarse = 1;
  }
  if (bottom && r == 7) {
    assert(mod % (2 * coarse) == 0);
    if ((res / coarse) & 1)
      for (int j : {1, 2}) {
        auto &t = g.site[r + 1][j];
        assert(t.bits && (t.mask & 1));
        t.mask = 1;
      }
  }
  // In these buckets no upper L19 face is possible. Require one below.
  if (r == 7 && mod % (4 * coarse) == 0 && !(res / (2 * coarse) & 1)) {
    for (int j : {2, 3}) {
      auto &t = g.site[8][j];
      assert(t.bits && (t.mask & 1));
      t.mask &= 513;
    }
  }
  for (auto t : live) {
    t->seen = true;
    t->shift = space;
    space += t->bits;
  }
  if (bottom) {
    ifstream f(argv[1], ios::binary);
    assert(f);
    U z;
    Pack v;
    while (readRow(f, z, v)) {
      // Partition only on the incoming boundary. All subsequent paths
      // from a particular boundary stay in this part.
      U h = ((z & 4095) * 0x9e3779b97f4a7c15ULL) >> 32;
      // Late right turn. The low six bits give k=1..7 with one
      // upper role. Bin 13 is k=7 with the upper successor.
      if (r == 7 && g.site[r][4].bits) {
        int v = z & 63;
        assert(mod % 14 == 0 && 1 <= v / 4 && v / 4 <= 7 && 1 <= v % 4 &&
               v % 4 <= 2);
        h = 14 * h + (v / 4 - 1) * 2 + (v % 4 - 1);
      }
      if (r == 7) {
        U salt = ((z ^ (z >> 32)) * 0x9e3779b97f4a7c15ULL) >> 40;
        U stage = ((z >> 60) & 1) + 2 * (((z >> 62) & 1) + 2 * salt);
        h = (h % coarse) + coarse * stage;
      }
      if (int(h % mod) != res)
        continue;
      U key = (z >> 60) & 7;
      assert(core || !(key & 2));
      if (r == 7) {
        assert(int((res / coarse) & 1) == int(key & 1));
        if (mod % (4 * coarse) == 0)
          assert(int((res / (2 * coarse)) & 1) == int((key >> 2) & 1));
        key = (key & 2) | ((key >> 2) & 1);
      }
      bool valid = true;
      for (auto t : live) {
        U d = z & 63;
        z >>= 6;
        assert(t->bits);
        if (!((t->mask >> (d >> 2)) & 1))
          valid = false;
        key |= d << t->shift;
      }
      if (valid)
        A.add(key, v);
    }

  } else
    A.add(0, 1);
  for (int z = 0; z < int(g.centers.size()); z++) {
    auto f = g.centers[z];
    int x = g.coord[z].first, y = g.coord[z].second;
    int active[4], v[4] = {}, seenIndex[4], addedIndex[4], ac = 0, oc = 0,
                   fc = 0;
    U drop = 0;
    Check test[4];
    for (int a = 0; a < 4; a++) {
      Corner &t = *f[a];
      if (!t.bits) {
        v[a] = t.fixed;
        continue;
      }
      active[ac++] = a;
      if (t.seen)
        seenIndex[oc++] = a;
      else {
        addedIndex[fc++] = a;
        t.seen = true;
        t.shift = space;
        space += t.bits;
        live.push_back(&t);
        assert(space <= 64);
      }
      assert(!t.todo.empty() && t.todo.front() == z);
      t.todo.erase(t.todo.begin());
      if (!t.keep && t.todo.empty())
        drop |= U(t.lim) << t.shift;
    }
    for (int j = 0; j < ac; j++) {
      int a = active[j];
      auto t = f[a];
      auto &h = test[a];
      h.s = t->shift;
      h.m = t->lim;
      for (int e : t->todo) {
        h.add(g.centers[e], t);
        h.options[h.n - 1].terminal = true;
      }
      if (t->keep && bottom)
        for (int i = r + 2; i <= 15; i++) {
          auto q = g.face(i, 1);
          if (find(q.begin(), q.end(), t) != q.end()) {
            // No middle-line value exceeds 7. Ignore compatibility
            // between its different occurrences until the final join.
            h.add(q, t);
            h.options[h.n - 1].any |= 255;
            h.options[h.n - 1].terminal = true;
          }
        }
    }
    // Optional inner and outer arms appear together. If either has
    // label 9, its only predecessor disallows any label 1..8 on the other.
    bool gate = y == 3 && x == (bottom ? r + 2 : r - 1);

    U keep = ~drop;
    auto rec = [&](auto &&self, U key, Pack score, int ct) -> void {
      if (ct) {
        int a = addedIndex[ct - 1];
        auto t = f[a];
        for (unsigned u = t->mask; u; u &= u - 1) {
          int k = v[a] = __builtin_ctz(u);
          self(self, key | (U(4 * k) << t->shift), score, ct - 1);
        }
        return;
      }
      if (gate) {
        int a = bottom ? 0 : 2;
        if ((v[a] == 9 || v[a + 1] == 9) && (v[a] % 9 || v[a + 1] % 9))
          return;
        // A mandatory 9 also needs an entrance when no optional arm is used.
        bool route = !(v[a] % 9 || v[a + 1] % 9);
        if (!bottom) {
          if (route)
            key |= 4;
        } else {
          int bit = r == 7 ? 1 : 4;
          if (!route && !(key & bit))
            return;
          key &= ~U(bit);
        }
      }
      // Bit 0 means the lower half must supply the L17 face.
      if (!bottom && x == r - 1 && y == 2) {
        if (v[2] || v[3])
          key |= 1;
      }
      if (bottom && r != 7 && x == r + 2 && y == 2) {
        if ((key & 1) && (v[0] || v[1]))
          return;
        key &= ~U(1);
      }

      Face p = match(v[0], v[1], v[2], v[3]);
      if (kind[x][y] == 2)
        p = {};
      // Only the faces touching the fixed 9 at (r,3) can supply 8
      // at (r,4). Without this check some high scores are spurious.
      if (core && x == r + int(bottom) && y == 4) {
        if (p.up == 8)
          key |= 2;
        if (bottom) {
          if (!(key & 2))
            return;
          key ^= 2;
        }
      }
      for (int j = 0; j < ac; j++) {
        int a = active[j], k = v[a];
        if (!k || k == 9)
          continue;
        auto &h = test[a];
        key |= U(p.flags(k)) << h.s;
        int done = (key >> h.s) & 3;
        if (done != 3 && (bottom || !f[a]->keep) && !h.ok(k, done, key))
          return;
      }
      if (drop)
        key = packbits(key, keep);
      B.add(key, p.score ? increase(score, !kind[x][y]) : score);
    };
    total += A.count;
    A.each([&](U key, Pack score) {
      for (int i = 0; i < oc; i++) {
        int a = seenIndex[i];
        v[a] = int((key >> test[a].s & test[a].m) >> 2);
      }
      rec(rec, key, score, fc);
    });
    if (bottom && gate)
      branched = true;
    vector<Corner *> next;
    space = before;
    for (auto t : live)
      if (!t->todo.empty() || t->keep) {
        next.push_back(t);
        t->shift = space;
        space += t->bits;
      }
    live.swap(next);
    swap(A, B);
    peak = max(peak, A.count);
  }
  assert(live.size() == g.finish.size() && branched == bottom);
  ofstream out(argv[2], ios::binary);
  assert(out);
  int top = 0, num = 0;
  A.each([&](U key, Pack score) {
    U z = bottom ? U(0) : ((key & 7) << 60);
    int shift = 0;
    for (auto t : g.finish) {
      assert(t->seen && t->todo.empty());
      U d = (key >> t->shift) & t->lim;
      // An 8 cannot get its 9 from a face on the middle line.
      if (bottom && d >= 32 && !(d & 1))
        return;
      z |= d << shift;
      shift += 6;
    }
    // For a late (r,4), exactly one of the two requirements is
    // supplied by the top. Its one remaining face is on the bottom.
    if (!bottom && g.site[r][4].bits && (z % 4 == 0 || z % 4 == 3))
      return;
    num++;
    top = max(top, best(score) - 1);
    dump(out, z, score);
  });
  out.close();
  assert(out);
  cout << argv[2] << " size " << num << " best " << top << " peak " << peak
       << " curves " << curves.size() << " visits " << total << endl;
}
