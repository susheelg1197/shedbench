#pragma once
#include <chrono>
namespace Envoy {
using MonotonicTime = std::chrono::time_point<std::chrono::steady_clock>;
class TimeSource {
public:
  virtual ~TimeSource() = default;
  virtual MonotonicTime monotonicTime() = 0;
};
} // namespace Envoy
