#include "grid.h"

// Class 0 keeps R=9 with C=8 and no branches. Class 1 omits R, has
// C=8, upper outer (with or without upper inner) and no lower branch.
// Classes 2,3 are all other cases with R=9 and R=0, respectively.
// We can even allow inner branches in both groups for this bound.
Pack classify(Pack arms, int missing, int c) {
  Pack out = 0;
  for (int u = 0; u < 4; u++) {
    bool standard = c == 8 && (missing ? (u & 1) : u == 0);
    int slot = missing + 2 * !standard;
    out = maximum(out, Pack(lane(arms, u)) << (8 * slot));
  }
  return out;
}

int main(int argc, char **argv) {
  assert(argc == 6);
  Board g;
  g.read();
  const int r = g.r;
  bool bottom = g.part;
  int l = atoi(argv[3]), mod = atoi(argv[4]), res = atoi(argv[5]);
  assert(l >= 6 && l <= 27 && mod >= 1 && res >= 0 && res < mod);
  Table A(1 << l), B(1 << l);
  assert(g.site[r][3].mask == 1 && !g.site[r][4].bits);
  g.site[r][3].mask = 0;
  if (bottom)
    g.site[r][4].mask = 0;
  auto live = g.start;
  int reserve = bottom ? 0 : 2, space = reserve, peak = 0;
  long long total = 0;
  for (auto t : live) {
    t->seen = true;
    t->shift = space;
    space += t->bits;
  }
  bool profile = bottom;
  if (bottom) {
    ifstream f(argv[1], ios::binary);
    assert(f);
    U z;
    Pack v;
    while (readRow(f, z, v)) {
      // Partition the input, never the extensions of an input.
      U h = ((z & 4095) * 0x9e3779b97f4a7c15ULL) >> 32;
      if (int(h % mod) != res)
        continue;
      U key = 0;
      int group = z >> 56;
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
        A.add(key, initial(group, v), true);
    }
  } else
    A.add(0, 1);
  bool active = false, gateSeen = false, rootSeen = false, farSeen = false;
  for (int z = 0; z < int(g.centers.size()); z++) {
    auto f = g.centers[z];
    int x = g.coord[z].first, y = g.coord[z].second;
    bool gate = y == 3 && x == (bottom ? r + 2 : r - 1);
    bool root = x == r + int(bottom) && y == 4;
    bool far = x == r + int(bottom) && y == 5;
    bool unfold = bottom && far, close = bottom && root;
    if (gate) {
      assert(!gateSeen && rootSeen == bottom);
      gateSeen = true;
    }
    if (root) {
      assert(!rootSeen && farSeen == bottom && gateSeen != bottom);
      rootSeen = true;
    }
    if (far) {
      assert(!farSeen && rootSeen != bottom);
      farSeen = true;
    }
    if (unfold)
      profile = false;
    int v[4] = {}, old[4], fresh[4], oc = 0, fc = 0;
    U keep = ~U(0);
    Check test[4];
    for (int a = 0; a < 4; a++) {
      auto &t = *f[a];
      if (!t.bits) {
        v[a] = t.fixed;
        continue;
      }
      if (t.seen)
        old[oc++] = a;
      else {
        fresh[fc++] = a;
        t.seen = true;
        t.shift = space;
        space += t.bits;
        live.push_back(&t);
        assert(space <= 64);
      }
      assert(t.todo.front() == z);
      t.todo.erase(t.todo.begin());
      if (!t.keep && t.todo.empty())
        keep &= ~(U(t.lim) << t.shift);
    }
    if (active || unfold)
      assert(space <= 56);
    for (int a = 0; a < 4; a++)
      if (auto t = f[a]; t->bits) {
        auto &h = test[a];
        h.s = t->shift;
        h.m = t->lim;
        for (int e : t->todo)
          h.add(g.centers[e], t);
        if (t->keep && bottom)
          for (int i = r + 2; i <= 15; i++) {
            auto q = g.face(i, 1);
            if (find(q.begin(), q.end(), t) != q.end()) {
              h.add(q, t);
              h.options[h.n - 1].any |= 255;
            }
          }
      }
    auto emit = [&](U key, Pack score) {
      Face p = match(v[0], v[1], v[2], v[3]);
      if (!bottom && (far || root))
        key |= p.flags(g.site[r][4].fixed);
      if (unfold) {
        int c = v[0], done = (key >> 56) & 3;
        done |= p.flags(c);
        // Only one remaining face at C. It must be able to supply
        // the missing role, even considering just its shared corner.
        int w = v[2];
        if (!done || (done == 1 && w && w != c - 1) ||
            (done == 2 && w && w != c && w != c + 1))
          return;
        key |= U(done) << 56;
      }
      if (close) {
        if ((((key >> 56) & 3) | p.flags(v[1])) != 3)
          return;
        key &= (U(1) << 56) - 1;
      }
      for (int a = 0; a < 4; a++) {
        int k = v[a];
        if (!f[a]->bits || !k || k == 9)
          continue;
        auto &h = test[a];
        key |= U(p.flags(k)) << h.s;
        int done = (key >> h.s) & 3;
        if (done != 3 && (bottom || !f[a]->keep) && !h.ok(k, done, key))
          return;
      }
      if (keep != ~U(0)) {
        if ((active || unfold) && !close) {
          U mask = (U(1) << 56) - 1;
          key = packbits(key & mask, keep & mask) | (key & ~mask);
        } else
          key = packbits(key, keep);
      }
      if (p.score)
        score = profile ? score + 1 : increment(score);
      B.add(key, score, profile);
    };
    auto rec = [&](auto &&self, U key, Pack score, int ct) -> void {
      if (ct) {
        int a = fresh[ct - 1];
        auto t = f[a];
        for (unsigned u = t->mask; u; u &= u - 1) {
          int k = v[a] = __builtin_ctz(u);
          self(self, key | (U(4 * k) << t->shift), score, ct - 1);
        }
        return;
      }
      if (gate) {
        int a = bottom ? 0 : 2;
        if (v[a] == 9 || v[a + 1] == 9) {
          if (v[a] % 9 || v[a + 1] % 9)
            return;
          if (bottom)
            score = maximum(score & 0xffff0000u, score << 16);
          else {
            int u = (v[a + 1] == 9) + 2 * (v[a] == 9);
            assert(score < 128);
            score <<= 8 * u;
          }
        }
      }
      if (unfold)
        v[0] = key >> 58;
      if (root) {
        if (bottom)
          v[1] = key >> 58;
        for (int missing = 0; missing <= 1; missing++) {
          v[bottom ? 0 : 2] = missing ? 0 : 9;
          Pack t = bottom ? score & (0x00ff00ffu << (8 * missing))
                          : classify(score, missing, v[3]);
          if (t)
            emit(key, t);
        }
      } else
        emit(key, score);
    };
    total += A.count;
    A.each([&](U key, Pack score) {
      for (int i = 0; i < oc; i++) {
        int a = old[i];
        v[a] = (key >> test[a].s & test[a].m) >> 2;
      }
      if (unfold) {
        for (int group = 0; group < 36; group++)
          if (Pack t = extract(score, group))
            rec(rec, key | (U(group) << 56), t, fc);
      } else
        rec(rec, key, score, fc);
    });
    if (unfold)
      active = true;
    if (close)
      active = false;
    vector<Corner *> next;
    space = reserve;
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
  assert(gateSeen && rootSeen && farSeen && !active && !profile);
  assert(live.size() == g.finish.size());
  ofstream out(argv[2], ios::binary);
  assert(out);
  int top = 0, num = 0;
  A.each([&](U key, Pack score) {
    U z = bottom ? 0 : ((4 * g.site[r][4].fixed + (key & 3)) << 56);
    int shift = 0;
    for (auto t : g.finish) {
      assert(t->seen && t->todo.empty());
      U d = (key >> t->shift) & t->lim;
      if (bottom && d >= 32 && !(d & 1))
        return;
      z |= d << shift;
      shift += 6;
    }
    num++;
    top = max(top, best(score) - 1);
    dump(out, z, score);
  });
  out.close();
  assert(out);
  cout << argv[2] << " size " << num << " best " << top << " peak " << peak
       << " visits " << total << " vectors " << profiles.size() - 1 << endl;
}
