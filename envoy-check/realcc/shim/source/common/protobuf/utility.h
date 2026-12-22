#pragma once
#include <cstdint>
#define PROTOBUF_GET_WRAPPED_OR_DEFAULT(message, field_name, default_value) (default_value)
#define PROTOBUF_GET_MS_OR_DEFAULT(message, field_name, default_value) (default_value)
#define PROTOBUF_PERCENT_TO_DOUBLE_OR_DEFAULT(message, field_name, default_value) (default_value)
namespace Envoy {
namespace Protobuf {
namespace util {
struct TimeUtil {
  template <class D> static int64_t DurationToMicroseconds(const D&) { return 0; }
};
} // namespace util
} // namespace Protobuf
} // namespace Envoy
