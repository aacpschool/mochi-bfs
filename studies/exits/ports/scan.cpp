// Face scan for optional or fixed sources. Adapted from private.
// Maximize (targets, failed markers, -number of positive corners) lexicographically.
#ifdef NDEBUG
#error Keep the validation checks enabled
#endif
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <numeric>
#include <string>
#include <utility>
#include <vector>

using namespace std;
using U = __uint128_t;
const int SZ = 50, MAXN = SZ * SZ, UNIT = 1024, PREC = 32 * UNIT;
// States use 6 bits per live corner. Two bits keep the witnesses, four keep the label.
// The high two bits of the 128-bit word are always zero.
int bits;
constexpr U maskmake() {
    U a = 0;
    for (int i = 0; i < 21; i++)
        a |= U(3) << (i * 6);
    return a;
}
constexpr U LabelMask = ~maskmake();
constexpr U Priv = maskmake() / 3 * 2;
// In --plain mode we can only merge identical states.
bool plain = false;
long long rejects = 0, erases = 0;
struct Store {
    vector<int> table, score, link, occupied;
    vector<U> state;
    int mask, garbage = 0;
    void init() {
        table.resize(1u << bits);
        mask = table.size() - 1;
    }
    inline int idx(U key) {
        return (uint64_t(key) * 0x9e3779b97f4a7c15ull +
                uint64_t(key >> 64) * 0x6eed0e9da4d94a4full) >>
               (64 - bits);
    }
    inline void put(U key, int val) {
        assert(val >= 0);
        U label = key & LabelMask;
        unsigned p = idx(label);
        while (table[p] && (state[table[p] - 1] & LabelMask) != label)
            p = (p + 1) & mask;
        int *root = &table[p];
        int old = -1;
        if (*root) {
            int *ptr = root;
            // Reuse the first dominated record. If we later return on
            // a better record, the pre-existing chain would not have been
            // an antichain (dominance is transitive).
            while (*ptr) {
                int u = *ptr - 1;
                U x = state[u];
                if (plain && x != key) {
                    ptr = &link[u];
                    continue;
                }
                // Keep an antichain for equal labels. Only a missing parent
                // can spoil ordinary feasibility after replacing a prefix.
                // Ignore private flags here, but still check them at retirement.
                U b = (x & key) | Priv;
                if (b == (key | Priv) && score[u] >= val) {
                    ++rejects;
                    return;
                }
                if (b == (x | Priv) && score[u] <= val) {
                    if (old < 0) {
                        old = u;
                        ptr = &link[u];
                    } else {
                        *ptr = link[u];
                        score[u] = -1;
                        ++garbage;
                    }
                    ++erases;
                } else
                    ptr = &link[u];
            }
            if (old >= 0) {
                state[old] = key;
                score[old] = val;
                return;
            }
        } else {
            assert(occupied.size() * 10 < table.size() * 9);
            occupied.push_back(p);
        }
        link.push_back(*root);
        *root = state.size() + 1;
        state.push_back(key);
        score.push_back(val);
        assert(state.size() < size_t(1) << 27);
    }
    // Once the step is complete, the hash table and chains are
    // no longer needed. Compact only now to keep link indices stable.
    void seal() {
        if (garbage) {
            int j = 0;
            for (int i = 0; i < int(state.size()); i++)
                if (score[i] >= 0) {
                    state[j] = state[i];
                    score[j++] = score[i];
                }
            assert(j + garbage == int(state.size()));
            state.resize(j);
            score.resize(j);
            garbage = 0;
        }
        if (occupied.size() * 14 > table.size())
            fill(table.begin(), table.end(), 0);
        else
            for (auto k : occupied)
                table[k] = 0;
        occupied.clear();
        link.clear();
    }
    void clear() {
        state.clear();
        score.clear();
    }
} A, B;

struct Var {
    int dom = 1, start = -1, end = -1, slot = -1, watch = 0;
    bool active = false;
    vector<int> seen;
};
Var v[MAXN];
struct Face {
    int type, cell[4];
};
Face f[MAXN];
int n, w, h, source, expected;
int loc(int x, int y) {
    return x * SZ + y;
}

// need checks the outgoing slots. plus fills new slots and adds newly earned bits.
struct Action {
    U need, plus;
    int inc;
};
// Can the remaining incident faces supply both missing witnesses?
struct Check {
    int shift, m;
    struct Try {
        // Use the full domain for an unseen (or fixed) corner and the label for a live one.
        int high[3], s[3];
        int get(U key, int k) const {
            int a = high[0] ? high[0] : 1 << ((key >> s[0]) & 15);
            int b = high[1] ? high[1] : 1 << ((key >> s[1]) & 15);
            int c = high[2] ? high[2] : 1 << ((key >> s[2]) & 15);
            int all = a | b | c;
            int u = (1 << (k + 1)), l = (1 << (k - 1));
            // X is for a predecessor, Y is for being the only fastest neighbor.
            // For k=1, Y consists only of the closed label 0.
            int X = 1 | u | (u >> 1), Y = 1 | l;
            return int((a & X) && (b & X) && (c & X) && (all & u)) +
                   2 * int((a & Y) && (b & Y) && (c & Y) && (all & l));
        }
    } test[3];
    bool ok(U key) const {
        int z = key >> shift & 63;
        int flags = z & 3;
        if (flags == 3)
            return true;
        // Without either witness, two distinct incident faces are needed.
        if (!flags && m == 1)
            return false;
        int a = test[0].get(key, z >> 2);
        if (m == 1)
            return (flags | a) == 3;
        int b = test[1].get(key, z >> 2);
        if ((flags | a | b) == 3 && (flags || (a && b)))
            return true;
        if (m == 2)
            return false;
        int c = test[2].get(key, z >> 2);
        return (flags | a | b | c) == 3 && (flags || (c && (a || b)));
    }
};
void load(string order) {
    int free_count;
    cin >> w >> h >> source >> free_count;
    assert(cin && w > 0 && h > 0 && w < SZ - 2 && h < SZ - 2);
    assert(source >= 1 && source <= 14 && free_count >= 0 && free_count < UNIT);
    for (int y = 0; y <= h + 1; y++)
        for (int x = 0; x <= w + 1; x++) {
            int d;
            cin >> d;
            // A negative entry is a fixed source. Other domains include 0.
            assert(cin && (d == -source || (d > 0 && d < (1 << (source + 1)) && (d & 1))));
            auto &a = v[loc(x, y)];
            a.dom = d < 0 ? 1 << source : d;
            a.active = (d > 1);
            if (a.active)
                free_count--;
        }
    int kind[MAXN] = {};
    int count = 0, markers = 0;
    for (int y = 1; y <= h + 1; y++)
        for (int x = 1; x <= w + 1; x++) {
            int d;
            cin >> d;
            assert(cin && d >= 0 && d <= 3);
            markers += d >= 2;
            kind[loc(x, y)] = d;
            count += d > 0;
        }
    // Optional final list of vertex tests. +k expects k, -k forbids k.
    // Precharge the former and remove that charge if k is chosen.
    int extra;
    if (cin >> extra) {
        assert(extra >= 0 && extra < PREC / UNIT);
        markers += extra;
        for (int j = 0; j < extra; j++) {
            int x, y, k;
            cin >> x >> y >> k;
            assert(cin && x >= 0 && x <= w + 1 && y >= 0 && y <= h + 1);
            auto &a = v[loc(x, y)];
            assert(a.active && !a.watch && k != 0 && k >= -source && k <= source);
            a.watch = k;
            expected += k > 0;
        }
    }
    assert(!free_count && markers < PREC / UNIT);
    ifstream in(order);
    assert(in);
    int x, y;
    while (in >> x >> y) {
        assert(x >= 1 && x <= w + 1 && y >= 1 && y <= h + 1);
        int p = loc(x, y);
        Face &a = f[n];
        assert(kind[p]);
        a.type = kind[p];
        kind[p] = 0;
        for (int j = 0; j < 4; j++) {
            int u = a.cell[j] = loc(x - (j % 2), y - (j >> 1));
            auto &q = v[u];
            if (q.active) {
                if (q.start < 0)
                    q.start = n;
                q.end = n;
                q.seen.push_back(n);
            }
        }
        n++;
    }
    assert(n == count && in.eof());
    for (const auto &a : v)
        if (a.active)
            assert(a.start >= 0);
    // Retiring slots can be reused at the same face.
    int active = 0, peak = 0;
    for (int i = 0; i < n; i++) {
        for (int id : f[i].cell)
            if (v[id].end == i && v[id].start < i)
                active ^= 1 << v[id].slot;
        for (int id : f[i].cell)
            if (v[id].start == i && v[id].end > i) {
                assert(__builtin_popcount(unsigned(active)) < 20);
                v[id].slot = __builtin_ctz(~active);
                active |= 1 << v[id].slot;
            }
        peak = max(peak, __builtin_popcount(active));
    }
    cout << "faces " << n << " width " << peak << endl;
    assert(peak <= 20);
}
vector<Action> ops[65536];
int pos[4];
U clear_mask;
vector<Check> tests;
void build(int i) {
    auto &q = f[i];
    tests.clear();
    clear_mask = 0;
    for (auto &a : ops)
        a.clear();
    for (int j = 0; j < 4; j++) {
        Var &y = v[q.cell[j]];
        pos[j] = y.active && y.start < i ? y.slot * 6 + 2 : 126;
        if (y.end == i && y.start < i)
            clear_mask |= U(63) << (6 * y.slot);
    }
    // Only the four corners and neighbors of newly assigned corners can lose options.
    bool dirty[MAXN] = {};
    for (auto id : q.cell) {
        dirty[id] = true;
        if (v[id].start == i)
            for (int a : v[id].seen)
                if (a > i)
                    for (int pp : f[a].cell)
                        dirty[pp] = true;
    }
    for (int id = 0; id < MAXN; id++) {
        auto &y = v[id];
        if (y.start <= i && dirty[id] && y.active && y.end > i) {
            Check c{};
            c.shift = y.slot * 6;
            for (int s : y.seen)
                if (s > i) {
                    assert(c.m < 3);
                    auto &g = c.test[c.m++];
                    int L = 0;
                    for (int p : f[s].cell)
                        if (p != id) {
                            auto &z = v[p];
                            if (!z.active || z.start > i)
                                g.high[L] = z.dom;
                            else
                                g.s[L] = z.slot * 6 + 2;
                            L++;
                        }
                }
            tests.push_back(c);
        }
    }
    // Enumerate incident labels once per face, indexed by those already present.
    int a[4]{};
    auto go = [&](auto &&self, int j) -> void {
        if (j < 4) {
            for (unsigned mask = v[q.cell[j]].dom; mask; mask &= mask - 1) {
                a[j] = __builtin_ctz(mask);
                self(self, j + 1);
            }
            return;
        }
        int hi = 0, lo = 20, num = 0;
        for (int x : a) {
            hi = max(hi, x);
            if (x)
                lo = min(lo, x);
        }
        for (int x : a)
            num += x == hi;
        // The face may supply a unique-predecessor witness to its highest label,
        // a predecessor to every lower label, or both.
        int priv = num == 1 && (hi == 1 || hi == lo + 1) ? hi : -1;
        int parent = hi == lo + 1 ? lo : -1;
        // Type 2 claims the face must score. Type 3 claims it must be
        // next to an earlier positive corner. Reward a counterexample.
        bool fail = (q.type == 2 && hi != 1) || (q.type == 3 && hi < 2);
        Action t{0, 0, PREC * (hi == 1) + UNIT * fail};
        int p = 0;
        for (int k = 0; k < 4; k++) {
            auto &e = v[q.cell[k]];
            if (!e.active)
                continue;
            // Charge an open corner exactly once, including a source.
            int x = a[k];
            if (e.start == i && x) {
                --t.inc;
                t.inc += UNIT * (int(e.watch == -x) - int(e.watch == x));
            }
            // A forbidden value is worth keeping as a counterexample
            // even if no subsequent face needs it.
            int g =
                x == 0 ? 3 : int(x == parent || x == source) + 2 * int(x == priv || e.watch == -x);
            if (e.start < i)
                p |= x << (4 * k);
            if (e.end == i) {
                if (e.start == i) {
                    if (g != 3)
                        return;
                } else
                    t.need |= U(3 - g) << (6 * e.slot);
            } else {
                int set = g | (e.start == i ? 4 * x : 0);
                t.plus |= U(set) << (6 * e.slot);
            }
        }
        ops[p].push_back(t);
    };
    go(go, 0);
    sort(tests.begin(), tests.end(), [](auto &a, auto &b) { return a.m < b.m; });
}

long long work = 0;

long long visits[MAXN] = {};
void run(int i) {
    build(i);
    work += A.state.size();
    for (size_t j = 0; j < A.state.size(); j++) {
        U z = A.state[j];
        int p = (z >> pos[0] & 15) | (z >> pos[1] & 15) << 4 | (z >> pos[2] & 15) << 8 |
                (z >> pos[3] & 15) << 12;
        for (auto &op : ops[p]) {
            if ((z & op.need) != op.need)
                continue;
            U t = (z & ~clear_mask) | op.plus;
            bool ok = true;
            for (auto &c : tests)
                if (!c.ok(t)) {
                    ok = false;
                    break;
                }
            if (ok)
                B.put(t, A.score[j] + op.inc);
        }
    }
    A.clear();
    B.seal();
    swap(A, B);
    visits[i] += A.state.size();
}
// The labels of the selected corners do not change in [l,r].
// Process one label tuple at a time and concatenate disjoint output frontiers.
void group(int l, int r, int nslots) {
    vector<pair<int, int>> stay;
    for (auto &y : v)
        if (y.start >= 0 && y.start < l && y.end > r)
            stay.emplace_back(y.end, y.slot * 6 + 2);
    sort(stay.rbegin(), stay.rend());
    assert(nslots >= 1 && nslots <= 3 && int(stay.size()) >= nslots);
    int n = 1 << (4 * nslots);
    auto which = [&](U k) {
        int a = 0;
        for (int i = 0; i < nslots; i++)
            a = a * 16 + ((k >> stay[i].second) & 15);
        return a;
    };
    vector<int> ptr(n + 1);
    for (auto k : A.state)
        ptr[which(k) + 1]++;
    partial_sum(ptr.begin(), ptr.end(), ptr.begin());
    vector<U> keys(A.state.size());
    vector<int> scores(keys.size());
    for (size_t i = 0; i < keys.size(); i++) {
        int pos = ptr[which(A.state[i])]++;
        keys[pos] = A.state[i];
        scores[pos] = A.score[i];
    }
    A.clear();
    vector<U> out;
    vector<int> val;
    for (int g = 0, t = 0; g < n; g++) {
        if (t == ptr[g])
            continue;
        for (; t < ptr[g]; t++) {
            A.state.push_back(keys[t]);
            A.score.push_back(scores[t]);
        }
        // A is already deduplicated and its hash table is empty.
        for (int i = l; i <= r; i++)
            run(i);
        for (U k : A.state)
            assert(which(k) == g);
        out.insert(out.end(), A.state.begin(), A.state.end());
        val.insert(val.end(), A.score.begin(), A.score.end());
        A.clear();
    }
    for (size_t i = 0; i < out.size(); i++)
        A.put(out[i], val[i]);
    A.seal();
    assert(out.size() == A.state.size());
}

int main(int argc, char **argv) {
    assert(argc >= 3);
    if (string(argv[argc - 1]) == "--plain") {
        plain = true;
        argc--;
    }
    assert(argc >= 3 && argc % 3 == 0);
    bits = atoi(argv[2]);
    assert(bits >= 8 && bits <= 28);
    load(argv[1]);
    for (int i = 3; i < argc; i += 3) {
        int l = atoi(argv[i]), r = atoi(argv[i + 1]), m = atoi(argv[i + 2]), available = 0;
        for (const auto &y : v)
            if (y.active && y.start < l && y.end > r)
                available++;
        assert((i == 3 || atoi(argv[i - 2]) < l) && l <= r && r < n && m >= 1 && m <= 3 &&
               available >= m);
    }
    A.init();
    B.init();
    A.put(0, (expected + 1) * UNIT - 1);
    A.seal();
    int arg = 3;
    for (int i = 0; i < n; i++) {
        if (arg < argc && i == atoi(argv[arg])) {
            int r = atoi(argv[arg + 1]), k = atoi(argv[arg + 2]);
            arg += 3;
            assert(i <= r && r < n);
            group(i, r, k);
            i = r;
        } else
            run(i);
    }
    assert(arg == argc && A.state.size() == 1 && A.state[0] == 0);
    cout << "best " << A.score[0] / PREC << " corners " << UNIT - 1 - A.score[0] % UNIT
         << " failures " << A.score[0] % PREC / UNIT << " work " << work << " peak "
         << *max_element(visits, visits + n) << " rejected " << rejects << " erased " << erases
         << endl;
    for (int i = 0; i < n; i++)
        cout << visits[i] << "\n";
}
