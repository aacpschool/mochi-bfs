#include "grid.h"
struct Record {
  U key;
  Pack v;
};
int main(int argc, char **argv) {
  assert(argc >= 4);
  bool top = string(argv[1]) == "top";
  auto mask = U(0);
  for (int i = 0; i < 7; i++)
    mask |= U(60) << (6 * i);
  if (top)
    mask |= U(15) << 58; // Same C. Its role flags may differ.
  Table merged(1 << 23);
  long long input = 0;
  for (int i = 3; i < argc; i++) {
    ifstream f(argv[i], ios::binary);
    assert(f);
    U z;
    Pack v;
    while (readRow(f, z, v)) {
      merged.add(z, v);
      input++;
    }
  }
  vector<Record> all;
  all.reserve(merged.count);
  merged.each([&](U z, Pack v) { all.push_back({z, v}); });
  sort(all.begin(), all.end(), [&](auto a, auto b) {
    U x = a.key & mask, y = b.key & mask;
    return x == y ? a.key > b.key : x < y;
  });
  ofstream out(argv[2], ios::binary);
  assert(out);
  // Within fixed labels, descending order puts
  // supersets of role flags before their subsets. Keep a row if at
  // least one class is not dominated by an earlier row.
  int kept = 0;
  for (int j = 0; j < (int)all.size(); j++) {
    U z = all[j].key;
    Pack v = all[j].v, w = 0;
    for (int i = j - 1; i >= 0 && ((all[i].key ^ z) & mask) == 0; i--)
      if ((all[i].key & z) == z)
        w = maximum(w, all[i].v);
    if (maximum(v, w) == w)
      continue;
    dump(out, z, v);
    kept++;
  }
  out.close();
  assert(out);
  cout << argv[2] << " input " << input << " distinct " << all.size()
       << " kept " << kept << endl;
}
