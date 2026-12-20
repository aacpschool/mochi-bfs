#include "rows.h"

// A more restrictive cut G may retain states that R discarded as
// dominated in a different bin. Carry any uncovered G profile separately.
int main(int argc, char **argv) {
  assert(argc >= 4);
  auto g = readAll(argv[1]), r = readAll(argv[2]);
  auto bin = [](U k) {
    U v = ((k & 4095) * 0x9e3779b97f4a7c15ULL) >> 32;
    return int(v % 18 + 18 * ((k >> 60) & 1));
  };
  auto id = [](U k) { return k & ((U(1) << 60) | fixedLabels()); };
  vector<char> refined(36);
  for (int i = 4; i < argc; i++)
    refined.at(atoi(argv[i])) = 1;
  unordered_map<U, vector<Row>> heap;
  for (auto z : r)
    if (!refined[bin(z.k)])
      heap[id(z.k)].push_back(z);
  int uncovered = 0, remain = 0;
  ofstream file(argv[3], ios::binary);
  assert(file);
  for (auto z : g)
    if (!refined[bin(z.k)]) {
      Cap caps{};
      remain++;
      for (auto &d : heap[id(z.k)])
        if ((d.k & z.k) == z.k)
          enlarge(caps, d.a);
      Cap gain = caps;
      enlarge(gain, z.a);
      if (gain != caps) {
        save(file, z);
        uncovered++;
      }
    }
  file.close();
  assert(file);
  cout << "residual " << uncovered << " / " << remain << endl;
}
