#include "ctl.inc"
#include <cstdio>
#include <deque>
#include <fstream>
#include <queue>
#include <random>
using namespace std; using namespace Envoy; using namespace Envoy::Extensions::HttpFilters::AdaptiveConcurrency::Controller;
struct E { double t, sent; bool operator>(const E& o) const { return t > o.t; } };
static MonotonicTime mt(double s) { return MonotonicTime(chrono::duration_cast<MonotonicTime::duration>(chrono::duration<double>(s + 1000))); }
int main(int, char** v) { // load slowdown trace|const seed seconds
  double load = atof(v[1]), x = atof(v[2]), dur = atof(v[5]), m = 0, over = envv("OVERHEAD", .0007); vector<double> tr; if (string(v[3]) == "const") tr = {1}; else { ifstream f(v[3]); double y; while (f >> y) tr.push_back(y); }
  if (tr.empty()) { fprintf(stderr, "no trace %s\n", v[3]); return 2; }
  for (double y : tr) m += y / tr.size(); int seed = atoi(v[4]); mt19937_64 r(seed); exponential_distribution<> ex(1); size_t pos = r() % tr.size();
  Runtime::Loader rt; absl::Status st; Event::Dispatcher d; Stats::Scope sc; Random::RandomGenerator rg{(uint64_t)seed * 7919 + 1}; TimeSource ts; ts.now = mt(0);
  GradientController k(GradientControllerConfig({}, rt, st), d, rt, "", sc, rg, ts); assert(st.s.empty());
  priority_queue<E, vector<E>, greater<E>> run; deque<double> q; double next = 0, t = 0; long tot = 0, ref = 0, ok = 0; vector<int> R(dur + 2), N(dur + 2); int lim850 = 0;
  auto start = [&](double now, double sent) { run.push({now + .08 * max(tr[pos++ % tr.size()], .05) / m * (now >= 700 ? x : 1), sent}); };
  while (true) { Event::Timer* tm = *min_element(d.all.begin(), d.all.end(), [](auto a, auto b) { return a->at < b->at; }); double a = run.empty() ? 1e18 : run.top().t; t = min({next, a, tm->at}); if (t >= dur) break; NOW = t; ts.now = mt(t);
    if (t >= 730 && !lim850) lim850 = k.concurrencyLimit();
    if (a <= t) { E e = run.top(); run.pop(); ts.now = mt(t + over); k.recordLatencySample(mt(e.sent)); if (t > 330) ok++; if (!q.empty()) { double s = q.front(); q.pop_front(); start(t, s); } continue; }
    if (tm->at <= t) { tm->at = 1e18; tm->cb(); continue; }
    bool b = k.forwardingDecision() == RequestForwardingAction::Block; N[t]++; if (t > 330) { tot++; ref += b; } R[t] += b; if (!b) { if (run.size() < 64) start(t, t); else q.push_back(t); }
    next = t + ex(r) * .08 / (64 * load); }
  int last = 900; for (int s = 701; s + 5 < dur; s++) { int a = 0, n = 0; for (int i = s; i < s + 5; i++) a += R[i], n += N[i]; if (a < .05 * n) { last = s - 700; break; } }
  long lost = 0; for (int s = 700; s < 1000 && s < dur; s++) lost += R[s]; printf("%.2f %.2f %d %d %.1f\n", 100. * ref / tot, 100. * ok / ((dur - 330) * 800), last, lim850, lost / (load * 800)); }
