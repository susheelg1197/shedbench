// Drives Envoy's real EwmaController (ewma_controller.cc, compiled unchanged or with the
// limit-move patch) with the same model as ../ewma2/main.go: one proxy, a backend of 64
// workers with a FIFO queue, Poisson arrivals, 1 s controller windows.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <deque>
#include <fstream>
#include <functional>
#include <queue>
#include <random>
#include <string>
#include <vector>

#include "source/extensions/filters/http/adaptive_concurrency/controller/ewma_controller.h"

using namespace Envoy;
using Envoy::Extensions::HttpFilters::AdaptiveConcurrency::Controller::EwmaController;
using Envoy::Extensions::HttpFilters::AdaptiveConcurrency::Controller::RequestForwardingAction;

struct Clock : TimeSource {
  double now = 0;
  MonotonicTime monotonicTime() override {
    return MonotonicTime(std::chrono::duration_cast<MonotonicTime::duration>(
        std::chrono::duration<double>(now + 1000.0)));
  }
};

struct Res {
  std::vector<int> ref, tot, lim;
  std::vector<double> rtt;
  long good = 0, offered = 0;
};

using Fn = std::function<double(double)>;
struct Job {
  std::string name;
  const std::vector<double>* tr;
  double mean;
  Fn load, slow, ext;
  double dur, timeout;
  std::function<std::string(Res&)> report;
};

struct Ev {
  double t, start;
  bool ext;
  bool operator>(const Ev& o) const { return t > o.t; }
};

Res run(const Job& j, unsigned seed) {
  std::mt19937_64 r(seed);
  std::exponential_distribution<double> expo(1.0);
  const auto& tr = *j.tr;
  std::uniform_int_distribution<size_t> pick(0, tr.size() - 1);
  double tm = 0;
  for (double v : tr) tm += v / tr.size();
  Clock clock;
  Event::Dispatcher dispatcher;
  Stats::Scope scope;
  EwmaController::Config config;
  auto c = EwmaController::create(config, dispatcher, "", scope, clock).value();
  Event::Timer* timer = dispatcher.last_;
  const int workers = 64;
  const int n = static_cast<int>(j.dur);
  Res o;
  o.ref.assign(n + 1, 0);
  o.tot.assign(n + 1, 0);
  o.lim.assign(n + 1, 0);
  std::priority_queue<Ev, std::vector<Ev>, std::greater<Ev>> running;
  std::deque<Ev> q;
  auto start = [&](double now, double arr, bool ext) {
    running.push({now + tr[pick(r)] / tm * j.mean * j.slow(now), arr, ext});
  };
  double next = 0, tick = 1, nextExt = INFINITY;
  if (j.ext && (j.ext(0) > 0 || j.ext(j.dur / 2) > 0)) nextExt = 0;
  while (true) {
    const double t = std::min({next, tick, nextExt});
    if (!running.empty() && running.top().t <= t) {
      Ev e = running.top();
      running.pop();
      if (!e.ext) {
        clock.now = e.t;
        c->recordLatencySample(MonotonicTime(std::chrono::duration_cast<MonotonicTime::duration>(
            std::chrono::duration<double>(e.start + 1000.0))));
        if (e.t >= j.dur - 600) o.rtt.push_back(e.t - e.start);
        if (e.start >= j.dur - 3600 && e.t - e.start <= j.timeout) o.good++;
      }
      while (!q.empty()) {
        Ev a = q.front();
        q.pop_front();
        if (e.t - a.start > j.timeout) {
          // The backend drops requests that waited too long in its queue.
          if (!a.ext) c->cancelLatencySample();
          continue;
        }
        start(e.t, a.start, a.ext);
        break;
      }
      continue;
    }
    if (nextExt <= t && nextExt < j.dur) {
      if (static_cast<int>(running.size()) < workers) start(t, t, true);
      else q.push_back({0, t, true});
      const double l = j.ext(t);
      nextExt += l > 0 ? expo(r) * j.mean / (l * workers) : 1;
      continue;
    }
    if (t >= j.dur) return o;
    if (tick <= next) {
      clock.now = tick;
      timer->fire();
      o.lim[static_cast<int>(tick + .5)] = c->concurrencyLimit();
      tick++;
      continue;
    }
    o.tot[static_cast<int>(t)]++;
    if (t >= j.dur - 3600) o.offered++;
    clock.now = t;
    if (c->forwardingDecision() == RequestForwardingAction::Block) {
      o.ref[static_cast<int>(t)]++;
    } else if (static_cast<int>(running.size()) < workers) {
      start(t, t, false);
    } else {
      q.push_back({0, t, false});
    }
    next += expo(r) * j.mean / (j.load(t) * workers);
  }
}

double pct(const Res& o, int a, int b) {
  long x = 0, y = 0;
  for (int i = a; i < b && i < static_cast<int>(o.tot.size()); i++) {
    x += o.ref[i];
    y += o.tot[i];
  }
  return y ? 100.0 * x / y : 0;
}
double settle(const Res& o, int from, int to) {
  int last = from;
  for (int i = from; i + 10 <= to; i += 10)
    if (pct(o, i, i + 10) >= 1) last = i + 10;
  return last - from;
}
double med(std::vector<double> a) {
  if (a.empty()) return NAN;
  std::sort(a.begin(), a.end());
  return a[(a.size() - 1) / 2];
}
std::vector<double> loadTrace(const char* path) {
  std::ifstream f(path);
  std::vector<double> v;
  double x;
  while (f >> x) v.push_back(x);
  return v;
}

int main(int argc, char** argv) {
  const std::string tag = argc > 1 ? argv[1] : "?";
  static const std::vector<double> constant{1}, t0 = loadTrace("trace0.txt"),
                                    t2 = loadTrace("trace2.txt");
  const Fn one = [](double) { return 1.0; };
  const Fn over = [](double t) { return t >= 300 ? 2.0 : 0.5; };
  const Fn none = [](double) { return 0.0; };
  const double inf = INFINITY;
  char buf[256];
  auto stepRep = [&](Res& o) {
    snprintf(buf, sizeof buf,
             "limit@590 %4d @660 %4d @1790 %4d; refused 600-900s %5.1f%%; settle %4.0fs",
             o.lim[590], o.lim[660], o.lim[1790], pct(o, 600, 900), settle(o, 600, 1800));
    return std::string(buf);
  };
  auto ovRep = [&](Res& o) {
    const int d = static_cast<int>(o.tot.size()) - 1;
    snprintf(buf, sizeof buf,
             "limit@1790 %4d end %4d; admitted median last 10 min %6.0f ms; refused last 10 min "
             "%4.1f%%",
             o.lim[1790], o.lim[d - 10], 1000 * med(o.rtt), pct(o, d - 600, d));
    return std::string(buf);
  };
  auto shRep = [&](Res& o) {
    const int d = static_cast<int>(o.tot.size()) - 1;
    snprintf(buf, sizeof buf,
             "limit end %4d; our goodput last hour %5.1f%%; our admitted median last 10 min %6.0f ms",
             o.lim[d - 10], 100.0 * o.good / std::max(1L, o.offered), 1000 * med(o.rtt));
    return std::string(buf);
  };
  const Fn step25 = [](double t) { return t >= 600 ? 2.5 : 1.0; };
  auto shared = [&](double ours, double ext) {
    return std::pair<Fn, Fn>{[=](double t) { return t >= 300 ? ours : ours / 4; },
                             [=](double t) { return t >= 300 ? ext : ext / 4; }};
  };
  auto [s4l, s4e] = shared(1.0, 0.5);
  auto [s6l, s6e] = shared(0.3, 0.8);
  std::vector<Job> js = {
      {"step x2.5 at 600s, 35% load, constant", &constant, .08, [](double) { return .35; }, step25,
       none, 1800, inf, stepRep},
      {"step x2.5 at 600s, 35% load, trace", &t0, .08, [](double) { return .35; }, step25, none,
       1800, inf, stepRep},
      {"2x load from 300s for 2h, 80ms", &constant, .08, over, one, none, 7500, inf, ovRep},
      {"A3 overload, Alibaba trace", &t2, .08, over, one, none, 7500, inf, ovRep},
      {"A4 overload, 1 s constant", &constant, 1, over, one, none, 7500, inf, ovRep},
      {"S4 ours 1.0 + ext 0.5 (1 s timeout)", &constant, .08, s4l, one, s4e, 7500, 1.0, shRep},
      {"S6 ours 0.3 + ext 0.8 (1 s timeout)", &constant, .08, s6l, one, s6e, 7500, 1.0, shRep},
  };
  if (getenv("SWEEP")) {
    js.clear();
    static const std::vector<std::pair<double, double>> cases{
        {.20, 1.5}, {.20, 2.5}, {.20, 4.0}, {.35, 1.5}, {.60, 1.5}};
    for (const auto& [load, step] : cases) {
      char name[64];
      snprintf(name, sizeof name, "sweep step x%.1f at 600s, %.0f%% load", step, 100 * load);
      js.push_back({name, &constant, .08, [load](double) { return load; },
                    [step](double t) { return t >= 600 ? step : 1.0; }, none, 1800, inf, stepRep});
    }
  }
  const unsigned seeds = argc > 2 ? std::stoul(argv[2]) : 3;
  const std::string only = argc > 3 ? argv[3] : "";
  for (const auto& j : js) {
    if (!only.empty() && j.name.find(only) == std::string::npos) continue;
    for (unsigned s = 1; s <= seeds; s++) {
      Res o = run(j, s);
      printf("%-40s %s seed %u: %s\n", j.name.c_str(), tag.c_str(), s, j.report(o).c_str());
      fflush(stdout);
    }
  }
}
