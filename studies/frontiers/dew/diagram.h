#pragma once
#include "front.h"
#include <cstdio>
#include <iostream>
#include <map>
#include <unordered_map>
#include <vector>

namespace dew {
using Row = std::vector<int>;
using Level = std::vector<Row>;

struct Diagram {
  Frame frame;
  int cap;
  int root = 0;
  std::vector<Level> layers;
  Diagram(Frame f, int k)
      : frame(f), cap(k), layers(f.w * f.h, Level(1, Row(k + 1))) {}
  Small count(bool exact) const {
    std::vector<Small> next = {0, 1};
    for (int z = int(layers.size()) - 1; z >= 0; --z) {
      bool start = z == (frame.b - 1) * frame.w;
      std::vector<Small> cur;
      for (const auto &choices : layers[z]) {
        Small total = 0;
        for (int t = 0; t <= cap; t++)
          if (!exact || t < cap || start) {
            Small q = next.at(choices[t]);
            if (total + q < total)
              throw std::overflow_error("path count");
            total += q;
          }
        cur.push_back(total);
      }
      next.swap(cur);
    }
    return next.at(root);
  }
  // Keep the small diagrams from which exact corner maps can be read off.
  void write(std::ostream &f) const {
    f << frame.w << " " << frame.h << " " << frame.b << " " << cap << " "
      << root << "\n";
    for (const auto &layer : layers) {
      f << layer.size() - 1 << "\n";
      for (size_t a = 1; a < layer.size(); a++) {
        for (int t = 0; t <= cap; t++)
          f << (t ? " " : "") << layer[a][t];
        f << "\n";
      }
    }
    if (!f)
      throw std::runtime_error("writing diagram");
  }
};

struct Hash {
  size_t operator()(Wide x) const {
    Small a = Small(x) * 0x9e3779b97f4a7c15ULL + Small(x >> 64);
    a ^= a >> 31;
    a *= 0xc6a4a7935bd1e995ULL;
    return a ^ (a >> 27);
  }
};

// Intersect the previous diagram with a fresh frontier automaton.
// Its input letter t is mapped to min(t, old.cap) in the old automaton.
struct Lift {
  const Diagram &old;
  Diagram result;
  Long front;
  std::vector<std::unordered_map<Wide, int, Hash>> memo;
  std::vector<std::map<Row, int>> nodes;
  explicit Lift(const Diagram &old)
      : old(old), result(old.frame, old.cap + 1), front(old.frame, result.cap),
        memo(old.layers.size()), nodes(old.layers.size()) {
    result.root = visit(0, front.initial(), old.root);
  }
  int visit(int z, Wide k, int v) {
    if (z == int(old.layers.size()))
      return 1;
    auto [pos, added] = memo[z].emplace(k | (Wide(v) << 96), 0);
    if (!added)
      return pos->second;
    int w = old.frame.w;
    const Row &prev = old.layers[z].at(v);
    Row row(result.cap + 1);
    bool ok = false;
    front.emit<false, false>(k, z / w + 1, z % w + 1, [&](Wide a, int t, int) {
      int child = prev[std::min(t, old.cap)];
      if (child) {
        row[t] = visit(z + 1, a, child);
        ok |= row[t] != 0;
      }
    });
    if (!ok)
      return 0;
    auto &layer = result.layers[z];
    auto [it, fresh] = nodes[z].emplace(row, layer.size());
    if (fresh)
      layer.push_back(std::move(row));
    return pos->second = it->second;
  }
};

// A header stores the best prefix score P, followed by one word per edge.
// The file never stores the actual frontier keys. Only two working levels
// need to fit in memory. Each layer is read once, in reverse order.
struct Trace {
  using Word = std::uint32_t;
  static constexpr Word header = 1u << 31, indexMask = (1u << 28) - 1;
  std::vector<std::pair<long, size_t>> where;
  std::vector<Word> data;
  std::FILE *file;
  Trace() : file(std::tmpfile()) {
    if (!file)
      throw std::runtime_error("cannot open temporary file");
  }
  Trace(const Trace &) = delete;
  ~Trace() { std::fclose(file); }
  void vertex(int p) { data.push_back(header | p); }
  void edge(int dst, int t, int w) {
    if (unsigned(dst) > indexMask || t > 3 || w > 1)
      throw std::overflow_error("edge");
    data.push_back((w << 30) | (t << 28) | dst);
  }
  void flush() {
    long offset = std::ftell(file);
    if (offset < 0 || std::fwrite(data.data(), sizeof(Word), data.size(),
                                  file) != data.size())
      throw std::runtime_error("writing trace");
    where.emplace_back(offset, data.size());
    data.clear();
  }
  // At a vertex, d = P - actual prefix. An edge carries a nonnegative
  // increment P(child) - P(parent) - w. Thus feasible deficits form 0..limit.
  Diagram build(Frame f, int best, int goal) {
    Diagram out(f, 3);
    if (best < goal)
      return out;
    struct Node {
      size_t offset;
      int score, limit;
    };
    std::vector<Node> next = {{0, best, best - goal}}, curr;
    Row pointers(best - goal + 1, 1), ids;
    for (int z = int(where.size()) - 1; z >= 0; --z) {
      auto [base, n] = where[z];
      data.resize(n);
      if (std::fseek(file, base, SEEK_SET) ||
          std::fread(data.data(), sizeof(Word), n, file) != n)
        throw std::runtime_error("reading trace");
      curr.clear();
      ids.clear();
      auto &layer = out.layers[z];
      std::map<std::array<int, 4>, int> intern;
      for (size_t p = 0; p < n;) {
        int score = int(data[p++] ^ header);
        size_t begin = p;
        int limit = -1;
        while (p < n && data[p] < header) {
          Word a = data[p++];
          const Node &dst = next.at(a & indexMask);
          int delta = dst.score - score - int(a >> 30);
          if (delta < 0)
            throw std::logic_error("invalid deficit");
          limit = std::max(limit, dst.limit - delta);
        }
        curr.push_back({ids.size(), score, limit});
        for (int d = 0; d <= limit; d++) {
          std::array<int, 4> line{};
          for (size_t i = begin; i < p; i++) {
            Word a = data[i];
            const Node &dst = next[a & indexMask];
            int r = d + dst.score - score - int(a >> 30);
            if (r <= dst.limit)
              line[(a >> 28) & 3] = pointers.at(dst.offset + r);
          }
          auto [it, fresh] = intern.emplace(line, layer.size());
          if (fresh)
            layer.emplace_back(line.begin(), line.end());
          ids.push_back(it->second);
        }
      }
      next.swap(curr);
      pointers.swap(ids);
    }
    if (next.size() != 1 || next[0].limit < 0)
      throw std::logic_error("missing root");
    out.root = pointers.at(0);
    return out;
  }
};
} // namespace dew
