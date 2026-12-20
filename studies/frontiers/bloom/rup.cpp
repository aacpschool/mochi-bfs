// Validate a reverse-unit-propagation refutation. A proof deletion is only
// a hint. Only derived clauses are removed. Permanent units stay true.
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>
using namespace std;
#ifdef NDEBUG
#error Enable assertions
#endif

struct Check {
  // Internal literals are 2*v for positive and 2*v+1 for negative.
  int n;
  vector<signed char> value;
  vector<int> trail;
  vector<vector<int>> clauses;
  struct Match {
    int id, other;
  };
  vector<vector<Match>> watch;
  struct Index {
    size_t operator()(const vector<int> &c) const {
      size_t k = c.size();
      for (int v : c)
        k = k * 1000003U + v;
      return k;
    }
  };
  unordered_map<vector<int>, int, Index> active;
  void drop(vector<int> c) {
    sort(c.begin(), c.end());
    auto it = active.find(c);
    if (it == active.end())
      return;
    clauses[it->second].clear();
    active.erase(it);
  }
  bool unsat = false;
  explicit Check(int n) : n(n), value(2 * n + 2), watch(2 * n + 2) {}
  bool force(int v) {
    if (value[v])
      return value[v] == 1;
    value[v] = 1;
    value[v ^ 1] = -1;
    trail.push_back(v);
    return true;
  }

  bool propagate(size_t i) {
    while (i < trail.size()) {
      int p = trail[i++] ^ 1;
      auto &ws = watch[p];
      for (size_t j = 0; j < ws.size();) {
        if (value[ws[j].other] == 1) {
          ++j;
          continue;
        }
        int id = ws[j].id;
        auto &c = clauses[id];
        if (c.empty()) {
          ws[j] = ws.back();
          ws.pop_back();
          continue;
        }
        if (c[1] == p)
          swap(c[0], c[1]);
        assert(c[0] == p);
        ws[j].other = c[1];
        if (value[c[1]] == 1) {
          ++j;
          continue;
        }
        size_t k = 2;
        while (k < c.size() && value[c[k]] == -1)
          ++k;
        if (k < c.size()) {
          swap(c[k], c[0]);
          watch[c[0]].push_back({id, c[1]});
          ws[j] = ws.back();
          ws.pop_back();
        } else {
          if (!force(c[1]))
            return false;
          ++j;
        }
      }
    }
    return true;
  }

  bool proved(const vector<int> &c) {
    size_t permanent = trail.size();
    bool ok = true;
    for (int v : c)
      if (!force(v ^ 1)) {
        ok = false;
        break;
      }
    if (ok)
      ok = propagate(permanent);
    while (trail.size() > permanent) {
      int v = trail.back();
      trail.pop_back();
      value[v] = value[v ^ 1] = 0;
    }
    return !ok;
  }

  void add(vector<int> c, bool derived) {
    if (unsat)
      return;
    sort(c.begin(), c.end());
    c.erase(unique(c.begin(), c.end()), c.end());
    for (size_t i = 0; i < c.size(); i++) {
      if (value[c[i]] == 1 || (i && c[i] == (c[i - 1] ^ 1)))
        return;
    }
    auto original = derived ? c : vector<int>{};
    c.erase(remove_if(c.begin(), c.end(), [&](int v) { return value[v] < 0; }),
            c.end());
    if (derived && !proved(c)) {
      cerr << "Invalid RUP step\n";
      exit(1);
    }
    if (c.empty()) {
      unsat = true;
      return;
    }
    if (c.size() == 1) {
      size_t i = trail.size();
      unsat = !force(c[0]) || !propagate(i);
      return;
    }
    if (derived)
      active[std::move(original)] = int(clauses.size());
    for (int j : {0, 1})
      watch[c[j]].push_back({int(clauses.size()), c[1 - j]});
    clauses.push_back(std::move(c));
  }

  // Binary proof records use 'a' or 'd' followed by unsigned base-128
  // literals in the checker's own encoding. Zero terminates the clause.
  void binary(istream &proof) {
    int op = proof.get();
    assert(op == 'a' || op == 'd');
    vector<int> c;
    while (true) {
      uint64_t v = 0;
      for (int b = 0;; b += 7) {
        int ch = proof.get();
        assert(ch >= 0 && b <= 28);
        v |= uint64_t(ch & 127) << b;
        if (ch < 128)
          break;
      }
      if (!v)
        break;
      assert(v >= 2 && v <= uint64_t(2 * n + 1));
      c.push_back(int(v));
    }
    if (op == 'a')
      add(std::move(c), true);
    else
      drop(std::move(c));
  }

  vector<int> read(istream &f) {
    vector<int> c;
    int x;
    while (true) {
      f >> x;
      assert(f && -n <= x && x <= n);
      if (!x)
        return c;
      c.push_back(2 * abs(x) + (x < 0));
    }
  }
};

int main(int argc, char **argv) {
  assert(argc == 3);
  ios::sync_with_stdio(false);
  cin.tie(nullptr);
  bool binary = string(argv[2]) == "--binary";
  ifstream input(argv[1]), proof;
  if (!binary)
    proof.open(argv[2]);
  int n, m;
  input >> n >> m;
  assert(input && (binary || proof) && 0 < n && n <= 1000000 && m >= 0);
  Check check(n);
  while (m--)
    check.add(check.read(input), false);
  input >> ws;
  assert(input.eof());
  while (!check.unsat) {
    if (binary) {
      check.binary(cin);
      continue;
    }
    proof >> ws;
    if (proof.peek() == 'd') {
      proof.get();
      check.drop(check.read(proof));
    } else
      check.add(check.read(proof), true);
  }
  cout << "verified\n";
}
