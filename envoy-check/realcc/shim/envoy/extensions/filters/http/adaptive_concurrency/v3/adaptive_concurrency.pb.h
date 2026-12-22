#pragma once
namespace envoy::extensions::filters::http::adaptive_concurrency::v3 {
// Stand-in config: every field unset, so the controller uses its defaults.
struct Duration {};
struct EwmaControllerConfig {
  bool has_half_life() const { return false; }
  Duration half_life() const { return {}; }
};
} // namespace envoy::extensions::filters::http::adaptive_concurrency::v3
