import sys
d = sys.argv[1]
def r(f, a, b):
    t = open(d + "/" + f).read(); assert t.count(a) == 1, (f, a, t.count(a)); open(d + "/" + f, "w").write(t.replace(a, b))
r("gradient_controller.h", "  MonotonicTime min_rtt_epoch_;", "  uint32_t consecutive_low_gradient_ = 0;\n  bool early_recalc_used_ = false;\n  bool unscheduled_recalc_ = false;\n\n  MonotonicTime min_rtt_epoch_;")
r("gradient_controller.cc", "  updateConcurrencyLimit(calculateNewLimit());\n", """  updateConcurrencyLimit(calculateNewLimit());

  // The limit can settle above the minimum after a moderate latency increase. Recalculate the minRTT
  // early then too, at most once between two periodic recalculations.
  const bool low_gradient = min_rtt_.count() * (1 + config_.minRTTBufferPercent()) < sample_rtt_.count();
  consecutive_low_gradient_ = low_gradient ? consecutive_low_gradient_ + 1 : 0;
  if (consecutive_low_gradient_ >= 5 && !early_recalc_used_ && isMinRTTSamplingEnabled()) {
    early_recalc_used_ = true;
    unscheduled_recalc_ = true;
    min_rtt_calc_timer_->enableTimer(std::chrono::milliseconds(0));
  }
""")
r("gradient_controller.cc", "  deferred_limit_value_.store(0);\n", "  deferred_limit_value_.store(0);\n  consecutive_low_gradient_ = 0;\n  if (!unscheduled_recalc_) {\n    early_recalc_used_ = false;\n  }\n  unscheduled_recalc_ = false;\n")
# The existing early start at the minimum does not renew the allowance either: only a periodic one does.
r("gradient_controller.cc", "  if (consecutive_min_concurrency_set_ >= 5 && isMinRTTSamplingEnabled()) {\n", "  if (consecutive_min_concurrency_set_ >= 5 && isMinRTTSamplingEnabled()) {\n    unscheduled_recalc_ = true;\n")
