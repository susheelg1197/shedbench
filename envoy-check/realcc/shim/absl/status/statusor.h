#pragma once
#include <cstdlib>
#include <string>
#include <utility>
namespace absl {
struct Status {
  std::string msg;
};
inline Status InvalidArgumentError(const char* m) { return {m}; }
template <class T> class StatusOr {
public:
  StatusOr(T v) : ok_(true), v_(std::move(v)) {}
  StatusOr(Status s) : ok_(false), s_(std::move(s)) {}
  bool ok() const { return ok_; }
  T& value() {
    if (!ok_) std::abort();
    return v_;
  }
private:
  bool ok_;
  T v_{};
  Status s_;
};
} // namespace absl
