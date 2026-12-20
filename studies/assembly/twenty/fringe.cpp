// Exact row sweep for fringe.py. Compile as C++17 with assertions enabled.
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <unordered_map>

#ifdef NDEBUG
#error "This verification uses assertions"
#endif

using namespace std;
using Key = uint64_t;

struct Score {
    // ways counts minimum-edit maximizers, saturated at three.
    int count = 0, kept = 0, edits = 0, ways = 1;

    // The two secondary optima are independent. patch.py attains both together.
    void merge(Score s) {
        if (count < s.count)
            *this = s;
        else if (count == s.count) {
            kept = max(kept, s.kept);
            if (s.edits < edits)
                ways = s.ways;
            else if (s.edits == edits)
                ways = min(3, ways + s.ways);
            edits = min(edits, s.edits);
        }
    }
    void add(Score s) {
        count += s.count;
        kept += s.kept;
        edits += s.edits;
        ways = min(3, ways * s.ways);
    }
};

// Four bits per corner: 2*k plus a bit for having received a predecessor.
// Empty and fixed corners never require a predecessor from another face.
int get(Key key, int j) { return (key >> (4 * j)) & 15; }
Key put(Key key, int j, int code) { return (key & ~(Key(15) << (4 * j))) | (Key(code) << (4 * j)); }
int border(int n) { return n < 0 ? 1 - 2 * n : 1; }
int domain(int n) { return n < 0 ? 1 << (-n) : n & 255; }

// A corner labelled k can receive a predecessor via this face only if
// the three other domains admit choices in {0,k,k+1} including k+1.
bool can_feed(int k, int p, int q, int r) {
    int high = 1 << (k + 1), allowed = 1 | (1 << k) | high;
    return (p & allowed) && (q & allowed) && (r & allowed) && ((p | q | r) & high);
}

struct Block {
    int w, h, initial, n, old;
    int cell[34][16] = {}, type[34][16] = {};
    Block() {
        cin >> w >> h >> initial >> n >> old;
        assert(cin && w >= 1 && w <= 14 && h >= 1 && h <= 32);
        for (int i = 0; i <= h + 1; ++i)
            for (int j = 0; j <= w + 1; ++j) {
                int &v = cell[i][j];
                cin >> v;
                assert(cin && v >= -7 && v < 512 && domain(v));
                if (!i || !j || i > h || j > w)
                    assert(v < 0 || v == 1);
            }
        for (int i = 1; i <= h + 1; ++i)
            for (int j = 1; j <= w + 1; ++j) {
                cin >> type[i][j];
                assert(cin && type[i][j] >= 0 && type[i][j] <= 3);
            }
    }

    Score solve() const {
        unordered_map<Key, Score> now, next;
        Key root = 0;
        for (int j = 1; j <= w; ++j)
            root = put(root, j - 1, border(cell[0][j]));
        now.emplace(root, Score{});
        for (int i = 1; i <= h + 1; ++i)
            for (int j = 1; j <= w + 1; ++j) {
                // (i,j) is the new southeast corner. Slot w holds the northwest.
                // The other w slots hold the latest corner in each interior column.
                bool end = j > w;
                int kind = type[i][j], raw = cell[i][j];
                next.clear();
                for (auto [key, score] : now) {
                    int a = j == 1 ? border(cell[i - 1][0]) : get(key, w);
                    int b = end ? border(cell[i - 1][w + 1]) : get(key, j - 1);
                    int c = j == 1 ? border(cell[i][0]) : get(key, j - 2);
                    int u = a / 2, v = b / 2, t = c / 2;
                    int east = 0;
                    if (!end && type[i][j + 1]) {
                        int above = j == w ? border(cell[i - 1][w + 1]) : get(key, j);
                        east = 1 << (above / 2);
                    }
                    int south = i <= h && type[i + 1][j] ? domain(cell[i + 1][j - 1]) : 0;

                    for (unsigned options = domain(raw); options; options &= options - 1) {
                        int d = __builtin_ctz(options);
                        int hi = max({u, v, t, d});
                        int lo = min({u ? u : 99, v ? v : 99, t ? t : 99, d ? d : 99});
                        bool legal = kind && hi && hi - lo <= 1;
                        bool target = legal && hi == 1;
                        bool link = legal && hi > lo;
                        bool oldFace = kind >= 2;
                        bool oldCorner = raw >= 256;
                        int change = raw > 0 && (oldCorner != bool(d));
                        // An old legal face is always worth keeping. A new connector
                        // gives two choices: pay for it, or leave this face closed.
                        for (int skip = 0; skip <= int(link && !oldFace); ++skip) {
                            bool use = legal && !skip && (target || oldFace || link);
                            int feed = use && link ? lo : -1;
                            if (!(a & 1) && u != feed)
                                continue;
                            int B = b | (v == feed), C = c | (t == feed);
                            int D = 2 * d + (!d || raw < 0 || d == feed || d == initial);

                            // Look ahead only to discard a corner when no unprocessed
                            // incident face can possibly supply a predecessor.
                            if (!(B & 1) &&
                                !(east && can_feed(v, 1 << d, east, domain(cell[i][j + 1]))))
                                continue;
                            if (!(C & 1)) {
                                bool ok =
                                    south && can_feed(t, 1 << d, south, domain(cell[i + 1][j]));
                                if (!ok && i <= h && j > 1 && type[i + 1][j - 1]) {
                                    int west = j == 2 ? border(cell[i][0]) : get(key, j - 3);
                                    ok = can_feed(t, 1 << (west / 2), domain(cell[i + 1][j - 2]),
                                                  domain(cell[i + 1][j - 1]));
                                }
                                if (!ok)
                                    continue;
                            }
                            if (!(D & 1)) {
                                bool right =
                                    east && can_feed(d, 1 << v, east, domain(cell[i][j + 1]));
                                bool below =
                                    south && can_feed(d, 1 << t, south, domain(cell[i + 1][j]));
                                bool last =
                                    i <= h && !end && type[i + 1][j + 1] &&
                                    can_feed(d, domain(cell[i + 1][j]), domain(cell[i][j + 1]),
                                             domain(cell[i + 1][j + 1]));
                                if (!right && !below && !last)
                                    continue;
                            }

                            Key out = put(key, w, end ? 0 : B);
                            if (j > 1)
                                out = put(out, j - 2, C);
                            if (!end)
                                out = put(out, j - 1, D);
                            Score s = score;
                            s.add({target, target && kind == 3, change + (oldFace != use)});
                            auto [pos, inserted] = next.emplace(out, s);
                            if (!inserted)
                                pos->second.merge(s);
                        }
                    }
                }
                now.swap(next);
            }
        assert(now.size() == 1);
        return now.begin()->second;
    }
};

int main() {
    int steps, m;
    while (cin >> steps >> m) {
        Score total;
        for (int k = 0; k < m; ++k) {
            Block block;
            Score best = block.solve();
            cout << "last " << steps << " block " << k << " " << block.w << "x" << block.h
                 << " free " << block.n << " old " << block.old << " best " << best.count
                 << " kept " << best.kept << " edits " << best.edits << " ways " << best.ways
                 << '\n';
            total.add(best);
        }
        cout << "last " << steps << " best " << total.count << " kept " << total.kept << " edits "
             << total.edits << " ways " << total.ways << '\n';
    }
}
