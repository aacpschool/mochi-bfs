#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <utility>
#include <vector>
using namespace std;
using U = uint64_t;
struct Face {
    int up = 0, down = 0, score = 0;
    int flags(int x) const {
        if (!x)
            return 3;
        return (x == up) + 2 * (x == down);
    }
};
inline Face match(int a, int b, int c, int d) {
    int h = max(max(a, b), max(c, d));
    if (!h)
        return {};
    int count = (a == h) + (b == h) + (c == h) + (d == h);
    if (h == 1)
        return {0, count == 1, 1};
    int lo = min(min(a ? a : 100000, b ? b : 100000), min(c ? c : 100000, d ? d : 100000));
    if (lo + 1 != h)
        return {};
    return {lo, count == 1 ? h : 0, 0};
}
#ifdef NDEBUG
#error use asserts
#endif

#ifdef __BMI2__
U packbits(U x, U bits) { return __builtin_ia32_pext_di(x, bits); }
#else
U packbits(U x, U bits) {
    U y = 0;
    int w = 0;
    while (bits) {
        int b = __builtin_ctzll(bits);
        U a = bits >> b;
        int n = (~a) ? __builtin_ctzll(~a) : 64;
        U mask = n == 64 ? ~0ULL : (1ULL << n) - 1;
        y |= ((x >> b) & mask) << w;
        bits &= ~(mask << b);
        w += n;
    }
    return y;
}
#endif

constexpr U M = (1ULL << 56) - 1;
struct Entry {
    U key, meta;
};
// A slot stores the entire frontier key and all loss and seam data.
// The high byte holds 1 + the largest M. Equal hashes alone never merge states.
struct Table {
    int H;
    explicit Table(int capacity) : H(capacity) {}

    vector<Entry> a = vector<Entry>(H);
    vector<U> b = vector<U>(H / 64);

    int size = 0;
    void add(U k, U state, U val) {
        assert(!(state >> 56));
        U v = k + 0x9e3779b97f4a7c15ULL * (state + 777);
        v = (v ^ (v >> 30)) * 0xbf58476d1ce4e5b9ULL;
        v = (v ^ (v >> 27)) * 0x94d049bb133111ebULL;
        v ^= v >> 31;
        int h = ((v >> 32) * H) >> 32;
        while (a[h].meta && (a[h].key != k || (a[h].meta & M) != state))
            if (++h == H)
                h = 0;
        if (!a[h].meta) {
            if (++size > H * 3 / 4) {
                cerr << "overflow\n";
                exit(2);
            }
            b[h >> 6] |= 1ULL << (h & 63);
            a[h].key = k;
            a[h].meta = state;
        }
        assert(val > 0 && val < 256);
        a[h].meta = max(a[h].meta, state | (val << 56));
    }
    template <class F> void each(F go) {
        for (int i = 0; i < H / 64; i++)
            if (b[i]) {
                for (U u = b[i]; u; u &= u - 1) {
                    int h = i * 64 + __builtin_ctzll(u);
                    go(a[h].key, a[h].meta & M, a[h].meta >> 56);
                    a[h].meta = 0;
                }
                b[i] = 0;
            }
        size = 0;
    }
};

using Wide = __uint128_t;
// The same sweep and minimal-support relaxation as 086 (plume).
// A free corner enters on its first incident face and leaves on its last.
struct V {
    int mask = 1, bits = 0, lim = 0, slot = -1, seam = -1;
    bool seen = false;
    vector<int> future;
    bool free() const { return mask & (mask - 1); }
};
int main() {
    int s, a, budget;
    cin >> s >> a >> budget;
    assert(s == 0 || s == 1);
    assert(0 <= a && a < 12 && budget == 4);
    int cap = s ? (1 << 24) : (1 << 21);
    Table A(cap), B(cap);
    V g[16][12]; // Column t stores |j|/2 + 1.
    for (int x = 1; x <= 14; x++)
        for (int y = 1; y <= 10; y++) {
            V &t = g[x][y];
            cin >> t.mask;
            assert(cin && t.mask > 0 && (t.mask == 512 || (t.mask & 1 && t.mask < 512)));
            if (y == 1 && x >= 9) {
                t.seam = 6 * (x - 9) + 16;
                assert(t.mask != 512);
            }
            if (t.free()) {
                int top = 31 - __builtin_clz(t.mask);
                t.bits = 2 + (32 - __builtin_clz(top));
                t.lim = (1 << t.bits) - 1;
            }
        }
    vector<array<V *, 4>> faces;
    vector<int> kind;
    int L;
    cin >> L;
    for (int z = 0; z < L; z++) {
        int x, y, c;
        cin >> x >> y >> c;
        assert(cin && x > 0 && x <= 15 && y >= 1 && y <= 10 && c >= 0 && c <= 4);
        kind.push_back(c);
        faces.push_back({&g[x - 1][y], &g[x - 1][y + 1], &g[x][y], &g[x][y + 1]});
        for (V *t : faces.back())
            if (t->free())
                t->future.push_back(z);
    }
    vector<V *> live;
    int space = 0, peak = 0;
    long long visits = 0;
    // Bits 0..15: three local losses and losses outside those patches.
    // Bits 16..51: six (label, role mask) pairs on the centre line.
    auto cost = [](U state) {
        return max(0, int(state & 15) - 3) + max(0, int(state >> 4 & 15) - 4) +
               max(0, int(state >> 8 & 15) - 2) + int(state >> 12 & 15);
    };
    auto fee = [](int c) { return c ? 1 << ((c - 1) * 4) : 0; };
    auto highmask = [](V *t) { return Wide(t->lim & ~7) << t->slot; };
    A.add(0, 0, 1);
    for (int z = 0; z < L; z++) {
        auto &f = faces[z];
        int shift[4], v[4] = {}, fresh[4], fn = 0;
        int old[4] = {};
        Wide drop = 0;
        struct Mask {
            int init, n;
            int s[3], m[3]; // read already assigned sites
            int possible(int k, Wide key) const {
                unsigned p = 1u << k, lo = 1 | (p >> 1), hi = 1 | p | (p << 1);
                int any = init;
                bool below = init & lo, above = init & hi;
                for (int a = 0; a < n; a++) {
                    int u = 1 << ((key >> s[a] & m[a]) >> 2);
                    any |= u;
                    below &= bool(u & lo);
                    above &= bool(u & hi);
                }
                return int(above && ((p << 1) & any)) + 2 * int(below && ((p >> 1) & any));
            }
        };
        Mask prom[4][3] = {};
        int fc[4] = {};
        for (int a = 0; a < 4; a++) {
            V &t = *f[a];
            if (!t.free()) {
                shift[a] = -1;
                v[a] = __builtin_ctz(t.mask);
                continue;
            }
            if (!t.seen) {
                fresh[fn++] = a;
                t.seen = true;
                t.slot = space;
                space += t.bits;
                live.push_back(&t);
                assert(space <= 118);
            } else
                old[a] = 1;
            shift[a] = t.slot;
            assert(t.future.front() == z);
            t.future.erase(t.future.begin());
            if (t.future.empty())
                drop |= Wide(t.lim) << shift[a];
        }
        for (int a = 0; a < 4; a++) {
            if (shift[a] < 0)
                continue;
            for (int id : f[a]->future) {
                Mask &h = prom[a][fc[a]++];
                for (V *t : faces[id])
                    if (t != f[a]) {
                        if (t->free() && t->seen) {
                            h.m[h.n] = t->lim;
                            h.s[h.n++] = t->slot;
                        } else
                            h.init |= t->mask;
                    }
                h.init |= 1; // omitting incompatibility with unassigned/fixed sites is safe
            }
            assert(fc[a] <= 3);
        }
        Wide keepbits = ~drop;
        struct Due {
            Wide now, past;
            int charge;
        } due[16];
        int ndue = 0;
        for (int i = z; i < L; i++)
            if (kind[i]) {
                Wide now = 0, past = 0;
                for (auto t : faces[i])
                    if (t->free() && t->seen) {
                        bool isNew = false;
                        for (int a = 0; a < fn; a++)
                            if (f[fresh[a]] == t)
                                isNew = true;
                        if (isNew)
                            now |= highmask(t);
                        else
                            past |= highmask(t);
                    }
                if (now) {
                    assert(ndue < 16);
                    due[ndue++] = {now, past, fee(kind[i])};
                }
            }

        // A centre contributes once, at the first adjacent label >=2,
        // or on completion if all four corners are empty.
        // Before this step each counter is <= 4. Check that no four-bit field
        // could carry into the next, even before the budget check.
        for (int i = 1; i <= 4; i++) {
            int bound = (kind[z] == i);
            for (int t = 0; t < ndue; t++)
                bound += due[t].charge == fee(i);
            assert(bound <= 8);
        }
        int charge = fee(kind[z]);
        auto walk = [&](auto &&self, Wide key, U state, U val, int ct) -> void {
            if (ct) {
                int a = fresh[ct - 1];
                for (unsigned u = f[a]->mask; u; u &= u - 1) {
                    int k = __builtin_ctz(u);
                    v[a] = k;
                    self(self, key | (Wide(4 * k) << shift[a]), state, val, ct - 1);
                }
                return;
            }
            Face p = match(v[0], v[1], v[2], v[3]);
            if (!(v[0] | v[1] | v[2] | v[3]))
                state += charge;
            for (int a = 0; a < ndue; a++)
                if ((key & due[a].now) && !(key & due[a].past))
                    state += due[a].charge;
            int extra = cost(state);
            if (extra > budget)
                return;
            // Once a patch has used its free losses, later ones may all
            // share the last counter. Preserve the exact sum at the join.
            if (extra) {
                state = (state & ~U(65535)) | min<U>(state & 15, 3) |
                        (min<U>(state >> 4 & 15, 4) << 4) |
                        (min<U>(state >> 8 & 15, 2) << 8) | (U(extra) << 12);
            }
            for (int a = 0; a < 4; a++)
                if (shift[a] >= 0 && v[a]) {
                    int b = shift[a], k = v[a], q = p.flags(k);
                    key |= Wide(q) << b;
                    int done = (key >> b) & 3;
                    if (f[a]->seam >= 0) {
                        if (f[a]->future.empty())
                            state |= U(k * 4 + done) << f[a]->seam;
                        continue;
                    }
                    if (done != 3) {
                        if (!fc[a] || (!done && fc[a] == 1))
                            return;
                        int opt = done, cnt = 0;
                        for (int e = 0; e < fc[a]; e++) {
                            auto &h = prom[a][e];
                            int ok = h.possible(k, key);
                            opt |= ok;
                            cnt += ok != 0;
                        }
                        if (opt != 3 || (!done && cnt < 2))
                            return;
                    }
                }
            if (drop) {
                Wide moved = packbits(U(key), U(keepbits));
                if (key >> 64)
                    moved |= Wide(packbits(U(key >> 64), U(keepbits >> 64)))
                             << __builtin_popcountll(U(keepbits));
                key = moved;
            }
            assert(!(key >> 64));
            // kind zero includes the compulsory losses, next to a fixed 9.
            // Those faces cannot score, so the increment counts only new sites.
            B.add(key, state, val + (!charge && p.score));
        };
        visits += A.size;
        A.each([&](U key, U state, U val) {
            for (int e = 0; e < 4; e++)
                if (old[e])
                    v[e] = int((key >> shift[e] & f[e]->lim) >> 2);
            walk(walk, key, state, val, fn);
        });
        vector<V *> next;
        space = 0;
        for (auto t : live)
            if (!t->future.empty()) {
                next.push_back(t);
                t->slot = space;
                space += t->bits;
            }
        assert(space <= 64);
        live.swap(next);
        swap(A, B);
        peak = max(peak, A.size);
    }
    assert(live.empty());
    cout << s << ' ' << a << ' ' << A.size << ' ' << peak << ' ' << visits << '\n';
    A.each([&](U k, U state, U val) {
        assert(!k);
        cout << state << ' ' << val - 1 << '\n';
    });
}
