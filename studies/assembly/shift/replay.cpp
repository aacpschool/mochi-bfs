// Materialize each of the eight roots, then run BFS on the resulting grid.
// There is no need to trust distance annotations on intermediate nodes.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdlib>
#include <iostream>
#include <numeric>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

#ifdef NDEBUG
#error The verification needs assertions.
#endif

using namespace std;
using Point = pair<int, int>;

struct Tile {
    int w, b, c;
    int left = -1, right = -1;
    int s = 0, t = 0;
    vector<Point> cells; // Leaf or local stem, without the origin or its two entry cells.
};

vector<Tile> tiles;

void read_tile() {
    string line, token;
    getline(cin, line);
    assert(!line.empty());
    istringstream row(line);
    Tile p;
    auto add = [&](int i, int j) {
        if (Point{i, j} != Point{1, -1} && Point{i, j} != Point{2, 0})
            p.cells.emplace_back(i, j);
    };
    if (line.back() != '+') {
        row >> p.w >> p.b >> p.c >> token;
        assert(row && p.w >= 8 && p.b >= 8 && p.c >= 8);
        assert(p.w % 2 == 0 && p.b % 2 == 0 && p.c % 2 == 0);
        int bit = 0;
        for (int i = p.w - 1; i > 0; --i)
            for (int j = p.c - 1; j > -p.b; --j)
                if ((i + j) % 2 == 0) {
                    char ch = token.at(token.size() - 1 - bit / 4);
                    int d = (ch <= '9') ? ch - '0' : ch - 'a' + 10;
                    assert(0 <= d && d < 16);
                    if ((d >> (bit % 4)) & 1)
                        add(i, j);
                    ++bit;
                }
        assert((bit + 3) / 4 == int(token.size()));
    } else {
        int l, r, z;
        row >> p.left >> p.right >> l >> r >> z >> token;
        assert(row && token == "+");
        auto legal = [](int e) { return e == 0 || e == -2 || e == -4; };
        assert(legal(l) && legal(r) && (z == 0 || abs(z) == 2));
        auto &a = tiles.at(p.left);
        auto &b = tiles.at(p.right);
        p.s = a.b + 2;
        p.t = b.b - z;
        p.w = p.s + a.c;
        p.b = a.w;
        p.c = b.w;
        assert(p.w == p.t + b.c);
        int u = p.s + l, v = p.t + r;
        int h = p.s - (l == -4 ? 2 : 0);
        int k = p.t - (r == -4 ? 2 : 0);
        assert(min(u, v) >= 4 && u % 2 == 0 && v % 2 == 0);
        add(u + 1, -1);
        add(v + 1, 1);
        add(h, -2);
        add(k, 2);
        for (int i = 2; i <= max(u, v); i += 2) {
            add(i, 0);
            // At an odd step use an existing arm, or start on the negative side.
            // Change side if the second point of that arm would shorten a path.
            int j = i - 1;
            if (j != u + 1 && j != v + 1) {
                bool conflict = abs(j - h) == 1 && abs(j - (u + 2)) != 1;
                add(j, conflict ? 1 : -1);
            }
        }
    }
    assert(row && !(row >> token));
    tiles.push_back(std::move(p));
}

// The two columns of a signed permutation matrix give the local axes.
struct Axes {
    int x, y, xi, yi, xj, yj;
    Axes child(int u, int sign) const {
        return {x + u * xi, y + u * yi, sign * xj, sign * yj, xi, yi};
    }
};

struct Board {
    int w, b, c, stride, used = 0;
    vector<unsigned char> grid;
    Board(int w, int b, int c) : w(w), b(b), c(c), stride(b + c + 1), grid((w + 2) * stride) {}
    void put(int i, int j) {
        assert((i + j) % 2 == 0);
        assert((i == 0 && j == 0) || (0 < i && i < w && -b < j && j < c));
        assert(i > 2 || j > 2 || (i == 0 && j == 0) || (i == 1 && j == -1) ||
               (i == 2 && j == 0));
        int at = (i + 1) * stride + j + b;
        assert(!grid[at]);
        grid[at] = 1;
        ++used;
    }
    void draw(int id, Axes a) {
        const auto &p = tiles[id];
        for (auto [i, j] : p.cells)
            put(a.x + i * a.xi + j * a.xj, a.y + i * a.yi + j * a.yj);
        if (p.left >= 0) {
            draw(p.left, a.child(p.s, -1));
            draw(p.right, a.child(p.t, 1));
        }
    }
    pair<int, int> bfs() {
        int start = stride + b, depth = -1, count = 0;
        vector<int> layer{start}, next;
        grid[start] = 0;
        int seen = 0;
        while (!layer.empty()) {
            ++depth;
            count = int(layer.size());
            seen += count;
            next.clear();
            for (int i : layer)
                for (int j : {i + stride + 1, i + stride - 1, i - stride + 1, i - stride - 1})
                    if (grid[j]) {
                        grid[j] = 0;
                        next.push_back(j);
                    }
            layer.swap(next);
        }
        assert(seen == used);
        return {depth, count};
    }
};

int main() {
    int W, B, n;
    array<int, 8> roots;
    cin >> W >> B >> n;
    for (int &r : roots)
        cin >> r;
    assert(cin && W >= 12 && B >= 12 && W % 2 == 0 && B % 2 == 0);
    string end;
    getline(cin, end);
    for (int j = 0; j < n; ++j)
        read_tile();
    assert(!(cin >> end));
    long long total = 0, area = 8LL * W * B;
    int D = -1;
    cout << "W " << W << " B " << B << " nodes " << n << '\n';
    for (int m = 0; m < 8; ++m) {
        const auto &p = tiles.at(roots[m]);
        assert(p.w == W - 2 * (m & 1) && p.b == B - (m & 2) && p.c == B - 2 * (m >> 2));
        Board board(p.w, p.b, p.c);
        board.put(0, 0);
        board.put(1, -1);
        board.put(2, 0);
        board.draw(roots[m], {0, 0, 1, 0, 0, 1});
        auto [d, f] = board.bfs();
        if (!m)
            D = d;
        assert(D == d && d % 2 == 1);
        cout << m << " w " << p.w << " b " << p.b << " c " << p.c << " cells " << board.used
             << " D " << d << " F " << f << '\n';
        total += f;
    }
    auto g = gcd(total, area);
    cout << "total " << total << " area " << area << "\nlower " << total / g << "/" << area / g
         << "\n";
    assert(2500 * total > 507 * area);
}
