// Stand-ins so that Envoy's gradient_controller.{h,cc} compile alone. Settings come from the environment.
#pragma once
#include <algorithm>
#include <atomic>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <functional>
#include <memory>
#include <mutex>
#include <string>
#include <vector>
extern "C" {
#include "circllhist.h"
}
#define ABSL_GUARDED_BY(x)
#define ABSL_EXCLUSIVE_LOCKS_REQUIRED(x)
#define ASSERT(x) assert(x)
inline double envv(const char* n, double d) { const char* v = getenv(n); return v ? atof(v) : d; }
namespace absl { struct Mutex { std::recursive_mutex m; }; struct MutexLock { Mutex& m; explicit MutexLock(Mutex& x) : m(x) { m.m.lock(); } ~MutexLock() { m.m.unlock(); } };
struct Status { std::string s; }; inline Status InvalidArgumentError(const char* m) { return {m}; } }
namespace Logger { enum class Id { filter }; template <Id> struct Loggable {}; }
template <class T> struct ConstSingleton { static const T& get() { static T t; return t; } };
namespace Envoy {
using MonotonicTime = std::chrono::time_point<std::chrono::steady_clock>;
struct TimeSource { MonotonicTime now; MonotonicTime monotonicTime() { return now; } };
inline double NOW = 0; // simulated seconds
namespace Event { struct Timer { std::function<void()> cb; double at = 1e18; void enableTimer(std::chrono::milliseconds d) { at = NOW + d.count() / 1000.; } };
using TimerPtr = std::unique_ptr<Timer>; struct Dispatcher { std::vector<Timer*> all; TimerPtr createTimer(std::function<void()> f) { auto t = std::make_unique<Timer>(); t->cb = f; all.push_back(t.get()); return t; } }; }
namespace Stats { struct Scope {}; struct C { uint64_t v = 0; void inc() { ++v; } void set(uint64_t x) { v = x; } }; }
namespace Random { struct RandomGenerator { uint64_t s = 1; uint64_t random() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return s; } }; }
namespace Thread { struct ThreadSynchronizer { void syncPoint(const char*) {} }; }
namespace Runtime { struct Snapshot { uint64_t getInteger(const std::string&, uint64_t d) const { return d; } double getDouble(const std::string&, double d) const { return d; } }; struct Loader { Snapshot s; const Snapshot& snapshot() const { return s; } }; }
struct Dur { double ms; }; struct DurationUtil { static int64_t durationToMilliseconds(Dur d) { return d.ms; } };
namespace Extensions::HttpFilters::AdaptiveConcurrency::Controller { enum class RequestForwardingAction { Forward, Block };
struct ConcurrencyController { virtual ~ConcurrencyController() = default; virtual RequestForwardingAction forwardingDecision() = 0; virtual void recordLatencySample(MonotonicTime) = 0; virtual void cancelLatencySample() = 0; virtual uint32_t concurrencyLimit() const = 0; }; }
}
#define GENERATE_COUNTER_STRUCT(N) Envoy::Stats::C N##_;
#define GENERATE_GAUGE_STRUCT(N, M) Envoy::Stats::C N##_;
#define SC(N) Envoy::Stats::C{},
#define SG(N, M) Envoy::Stats::C{},
#define POOL_COUNTER_PREFIX(A, B) SC
#define POOL_GAUGE_PREFIX(A, B) SG
#define PROTOBUF_GET_WRAPPED_OR_DEFAULT(m, f, d) (uint32_t) envv(#f, d)
#define PROTOBUF_PERCENT_TO_DOUBLE_OR_DEFAULT(m, f, d) envv(#f, std::string(#f) == "jitter" ? 10 : d)
namespace envoy::extensions::filters::http::adaptive_concurrency::v3 { struct P { Envoy::Dur interval() const { return {1000 * envv("INTERVAL", 60)}; } Envoy::Dur fixed_value() const { return {0}; } Envoy::Dur concurrency_update_interval() const { return {100}; } bool has_min_concurrency_limit() const { return getenv("min_concurrency_limit"); } };
struct GradientControllerConfig { P min_rtt_calc_params() const { return {}; } P concurrency_limit_params() const { return {}; } }; }
