#include <unordered_map>

// While scanning the bottom away from the cut, no transition sees R or C.
// Keep the optimum separately for each (C, roles supplied to C, class).
// The 4th score index includes R. Impossible entries are 0.
// For a maximum b, store 128+s-b instead of s. The normalized vector gets
// an exact ID. Its ID and b fit in 32 bits, so scoring a face just adds 1.
using Profile = array<unsigned char, 9 * 4 * 4>;
struct Hash {
  size_t operator()(const Profile &v) const {
    U h = 7;
    for (int i = 0; i < int(v.size()); i += 8) {
      U t = 0;
      for (int j = 0; j < 8; j++)
        t = 256 * t + v[i + j];
      h = (h ^ t) * 0x9e3779b97f4a7c15ULL;
    }
    return h ^ (h >> 32);
  }
};
vector<Profile> profiles(1);
unordered_map<Profile, unsigned, Hash> ids;
Pack intern(const Profile &v, int b) {
  assert(0 < b && b < 128);
  auto [it, fresh] = ids.emplace(v, profiles.size());
  if (fresh) {
    assert(profiles.size() < (1U << 25));
    profiles.push_back(v);
  }
  return (it->second << 7) + b;
}
Pack initial(int group, Pack v) {
  assert(0 <= group && group < 36);
  Profile p{};
  int b = best(v);
  for (int i = 0; i < 4; i++)
    if (int s = lane(v, i))
      p[4 * group + i] = 128 + s - b;
  return intern(p, b);
}
Pack extract(Pack a, int group) {
  const Profile &p = profiles[a >> 7];
  Pack v = 0;
  for (int i = 0; i < 4; i++)
    if (int t = p[4 * group + i]) {
      int s = t + int(a & 127) - 128;
      assert(0 < s && s < 128);
      v |= Pack(s) << (8 * i);
    }
  return v;
}
// The normalized maximum depends only on the two IDs and score gap.
// A cache collision replaces one entry and never identifies distinct keys.
struct Entry {
  U key = 0;
  Pack id = 0;
};
Entry cache[1 << 18];
Pack unite(Pack a, Pack b) {
  if ((a >> 7) == (b >> 7))
    return max(a, b);
  if ((a & 127) < (b & 127))
    swap(a, b);
  int gap = int(a & 127) - int(b & 127);
  U key = (U(a >> 7) << 32) | (b & ~127U) | gap;
  auto &e = cache[((key ^ (key >> 32)) * 0x9e3779b97f4a7c15ULL) >> 46];
  if (key != e.key) {
    Profile p;
    const Profile &l = profiles[a >> 7], &r = profiles[b >> 7];
    for (int i = 0; i < int(p.size()); i++)
      p[i] = max(int(l[i]), r[i] - gap);
    e = {key, intern(p, 1) - 1};
  }
  return e.id + (a & 127);
}
