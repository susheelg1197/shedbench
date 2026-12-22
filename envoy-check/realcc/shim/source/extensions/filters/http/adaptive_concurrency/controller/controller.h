#pragma once
#include <cstdint>
#include "envoy/common/time.h"
namespace Envoy {
namespace Extensions {
namespace HttpFilters {
namespace AdaptiveConcurrency {
namespace Controller {
enum class RequestForwardingAction { Forward, Block };
class ConcurrencyController {
public:
  virtual ~ConcurrencyController() = default;
  virtual RequestForwardingAction forwardingDecision() = 0;
  virtual void recordLatencySample(MonotonicTime rq_send_time) = 0;
  virtual void cancelLatencySample() = 0;
  virtual uint32_t concurrencyLimit() const = 0;
};
} // namespace Controller
} // namespace AdaptiveConcurrency
} // namespace HttpFilters
} // namespace Extensions
} // namespace Envoy
