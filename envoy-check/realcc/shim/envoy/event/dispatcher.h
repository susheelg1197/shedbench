#pragma once
#include <chrono>
#include <functional>
#include <memory>
namespace Envoy {
namespace Event {
// Stand-in: the simulation fires the timer callback itself once per interval.
class Timer {
public:
  explicit Timer(std::function<void()> cb) : cb_(std::move(cb)) {}
  void enableTimer(std::chrono::milliseconds) {}
  void fire() { cb_(); }
private:
  std::function<void()> cb_;
};
using TimerPtr = std::unique_ptr<Timer>;
class Dispatcher {
public:
  TimerPtr createTimer(std::function<void()> cb) {
    auto t = std::make_unique<Timer>(std::move(cb));
    last_ = t.get();
    return t;
  }
  Timer* last_ = nullptr;
};
} // namespace Event
} // namespace Envoy
