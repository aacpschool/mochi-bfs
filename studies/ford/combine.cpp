#include "rows.h"
int main(int argc, char **argv) {
  assert(argc >= 4);
  bool top = string(argv[1]) == "top";
  assert(top || string(argv[1]) == "bottom");
  vector<Row> v;
  v.reserve(1 << 20);
  unordered_map<U, unsigned> where;
  where.reserve(1301069);
  long long in = 0;
  for (int j = 3; j < argc; j++) {
    ifstream f(argv[j], ios::binary);
    assert(f);
    Row t;
    while (next(f, t.k, t.a)) {
      in++;
      auto [it, fresh] = where.emplace(t.k, v.size());
      if (fresh)
        v.push_back(t);
      else
        enlarge(v[it->second].a, t.a);
    }
  }
  where.clear();
  // Preserve labels and the L17 requirement. For the same labels an
  // earlier row can dominate a later row only by supplying a superset
  // of the required roles (including bit 61 on the upper cut).
  auto m = fixedLabels() | (top ? (1ULL << 60) : 0);
  sort(v.begin(), v.end(), [&](auto &a, auto &b) {
    auto x = a.k & m, y = b.k & m;
    return x == y ? a.k > b.k : x < y;
  });
  long long kept = 0, within = 0;
  ofstream out(argv[2], ios::binary);
  assert(out);

  for (int j = 0; j < (int)v.size(); j++) {
    auto &q = v[j];
    Cap w{};
    for (int i = j - 1; i >= 0 && ((q.k ^ v[i].k) & m) == 0; i--) {
      within++;
      if ((v[i].k & q.k) == q.k)
        enlarge(w, v[i].a);
    }
    Cap t = w;
    enlarge(t, q.a);
    if (t == w)
      continue;
    kept++;
    save(out, q);
  }
  out.close();
  assert(out);
  cout << argv[2] << " input " << in << " distinct " << v.size() << " kept "
       << kept << " pairs " << within << endl;
}
