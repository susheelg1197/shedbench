#pragma once
#include <mutex>
#define ABSL_GUARDED_BY(x)
namespace absl {
class Mutex {
public:
  void Lock() { m_.lock(); }
  void Unlock() { m_.unlock(); }
private:
  std::mutex m_;
};
class MutexLock {
public:
  explicit MutexLock(Mutex& m) : m_(m) { m_.Lock(); }
  explicit MutexLock(Mutex* m) : m_(*m) { m_.Lock(); }
  ~MutexLock() { m_.Unlock(); }
private:
  Mutex& m_;
};
} // namespace absl
