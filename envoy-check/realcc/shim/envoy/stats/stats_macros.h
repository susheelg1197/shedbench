#pragma once
#include <cstdint>
namespace Envoy {
namespace Stats {
struct Scope {};
struct StubCounter {
  uint64_t v = 0;
  void inc() { ++v; }
};
struct StubGauge {
  uint64_t v = 0;
  void set(uint64_t x) { v = x; }
};
} // namespace Stats
} // namespace Envoy
#define GENERATE_COUNTER_STRUCT(NAME) Envoy::Stats::StubCounter NAME##_;
#define GENERATE_GAUGE_STRUCT(NAME, MODE) Envoy::Stats::StubGauge NAME##_;
#define STUB_COUNTER_INIT(NAME) Envoy::Stats::StubCounter{},
#define STUB_GAUGE_INIT(NAME, MODE) Envoy::Stats::StubGauge{},
#define POOL_COUNTER_PREFIX(POOL, PREFIX) STUB_COUNTER_INIT
#define POOL_GAUGE_PREFIX(POOL, PREFIX) STUB_GAUGE_INIT
