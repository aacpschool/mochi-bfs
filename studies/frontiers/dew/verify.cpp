#include "bound.h"
#include "diagram.h"
#include <fstream>
#include <string>
#include <type_traits>

namespace dew {
using namespace std;

template <class Key> struct Table {
  struct Record {
    Key key;
    int score;
  };
  vector<Record> a, b;
  vector<int> index;
  int logSize;
  long long visits = 0;
  size_t peak = 0;
  explicit Table(int power) : index(1u << power), logSize(power) {}
  unsigned hash(Key k) const {
    Small t = Small(k);
    if constexpr (sizeof(Key) > 8)
      t += Small(k >> 64) * 0xd3597e3da9ae1599ULL;
    return (t * 0x9e3779b97f4a7c15ULL) >> (64 - logSize);
  }
  int insert(Key k, int score) {
    unsigned j = hash(k);
    while (index[j]) {
      auto &r = b[index[j] - 1];
      if (r.key == k) {
        r.score = max(r.score, score);
        return index[j] - 1;
      }
      j = (j + 1) & (index.size() - 1);
    }
    b.push_back({k, score});
    if (b.size() > index.size() / 2)
      throw overflow_error("increase table size");
    index[j] = int(b.size());
    return index[j] - 1;
  }
  void advance() {
    if (b.size() * 32 > index.size())
      fill(index.begin(), index.end(), 0);
    else
      for (int z = int(b.size()) - 1; z >= 0; z--) {
        unsigned j = hash(b[z].key);
        while (index[j] != z + 1)
          j = (j + 1) & (index.size() - 1);
        index[j] = 0;
      }
    visits += a.size();
    peak = max(peak, b.size());
    a.swap(b);
    b.clear();
  }
};

template <bool reverse, bool even>
int pass(Frame f, int goal, Bound *filter, Trace *trace) {
  using Key = conditional_t<even, Wide, Small>;
  Frontier<Key, 6> front(f, even || reverse ? 2 : 3);
  Table<Key> tab(f.w <= 6 ? 18 : reverse ? 22 : even ? 24 : 25);
  tab.a.push_back({front.initial(), 0});
  for (int i = 1; i <= f.h; i++)
    for (int j = 1; j <= f.w; j++) {
      for (const auto &r : tab.a) {
        if (trace)
          trace->vertex(r.score);
        front.template emit<reverse, even>(
            r.key, i, j, [&](Key v, int t, int d) {
              int score = r.score + d;
              if constexpr (!even && !reverse) {
                if (!filter->keep(v, i, j, goal - score))
                  return;
              }
              int id = tab.insert(v, score);
              if (trace)
                trace->edge(id, t, d);
            });
      }
      tab.advance();
      if (trace)
        trace->flush();
      if constexpr (reverse)
        filter->save(i, j, tab.a);
    }
  if (tab.a.size() > 1 || (!tab.a.empty() && !(tab.a[0].key & front.closed)))
    throw logic_error("bad final state");
  int best = tab.a.empty() ? -1 : tab.a[0].score;
  cout << (even      ? "even"
           : reverse ? "reverse"
                     : "forward")
       << " " << best << " " << tab.visits << " " << tab.peak << "\n"
       << flush;
  return best;
}
Diagram start(Frame f, int goal) {
  Bound filter(f);
  pass<true, false>(f, goal, &filter, nullptr);
  Trace trace;
  int best = pass<false, false>(f, goal, &filter, &trace);
  return trace.build(f, best, goal);
}
void odd(Frame f, int goal, const string &path) {
  ofstream file(path);
  if (!file)
    throw runtime_error("cannot open output file");
  Diagram g = start(f, goal);
  for (;;) {
    auto n = g.count(false), exact = g.count(true);
    cout << "cap " << g.cap << " " << n << " " << exact << "\n" << flush;
    if (!n)
      break;
    if (exact)
      g.write(file);
    g = std::move(Lift(g).result);
  }
  file.close();
  if (!file)
    throw runtime_error("writing results");
}
} // namespace dew

int main(int argc, char **argv) {
  using namespace dew;
  if (argc != 6)
    throw std::invalid_argument("verify w h b goal output (b=0 for even)");
  Frame f = {stoi(argv[1]), stoi(argv[2]), stoi(argv[3])};
  int goal = stoi(argv[4]);
  if (f.w < 3 || f.h < 3 || f.w > 10 || f.h > 14 || f.b < 0 || f.b >= f.h ||
      goal < 1)
    throw std::invalid_argument("invalid frame");
  cout << "frame " << f.w << " " << f.h << " " << f.b << " " << goal << "\n";
  if (!f.b)
    pass<false, true>({f.w + 1, f.h + 1, 0}, goal, nullptr, nullptr);
  else
    odd(f, goal, argv[5]);
}
