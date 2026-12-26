# Predictions and kill rules

Round 1. Written Sat Dec 26 02:54:05 EST 2026, before any simulator code existed. Later rounds are appended, never edited in.

## Model
- Backend: 64 workers, FIFO queue, mean service 80 ms (lognormal, cv 1). Drops a queued request once its client has timed out (1 s).
- A response later than 1 s is lost, and so is any signal on it.
- Proxies tick once a second. Load is 0.5x capacity until t=100 s, then steps. 400 s per run, measured over 150-400 s, 10 seeds.
- Goodput = answered OK within 1 s / offered. No retries.

## Designs
No backend signal: `none`; `fixed` (per-proxy limit, 1.25x the fair share of workers); `ewma` (PR 47989) and `gradient` (shipped); `ac` (admission control filter, defaults, which already counts the proxy's own 504s as failures).
Backend rejects with 503 once a request waited over 100 ms, at a cost of c x service time (c = 0.02): `503` (backend only); `503+ac` (plus admission control, defaults).
Backend reports, does not reject:
- `flag+ac`: binary overloaded flag (queue delay over 20 ms); admission control counts a flagged 200 as a failure.
- `flag+aimd`: same flag; admitted share x0.9 on a mostly flagged second, else +0.02.
- `qdelay`: reports queue delay; reject share moves 0.05 x clip((d-20)/20, -1, 2) a second.
- `util`: reports busy workers; reject share moves 0.5 x (u-0.9) a second.
- `loss`: backend computes the reject share itself by the qdelay rule, proxies apply it (RFC 7339 style).
- `credit`: backend reports a concurrency limit, (68 - uncontrolled in flight) / active proxies.
All: reject share capped at 0.8. Reports go stale after 10 s, then the share decays to 0. Own timeouts count as overloaded only while reports are fresh.

## Predictions
P1. other (0.3 ours + 0.8 others): none, ewma about 0% for us. Every signal design over 60%.
P2. `503` alone beats every signal design for our traffic in `other` (about 90%), because it sheds other clients too and we do not have to give way alone.
P3. `ac` with no backend signal at all escapes the 0% collapse in `other`, but oscillates: 30-60%.
P4. `503+ac` within 5 points of the best signal design in own2x and many at c = 0.02.
P5. `503` alone loses badly when rejecting is dear (c = 0.5, 2x load: under 20% of capacity); `503+ac` recovers most of it (over 60%).
P6. `flag+ac` oscillates on the 30 s window and lands below `503+ac` by over 10 points.
P7. `util` sheds healthy traffic at 95% load (over 3%); queue-delay based designs do not (under 1%).
P8. slow (2.5x slower, 35% load): queue-delay designs and 503 refuse under 1%; ewma refuses over 50% early on.
P9. Fairness in many and late: `loss` best (Jain over 0.99); per-proxy integrators (`qdelay`, `util`) worst in late; `credit` starves the big proxies in many.
P10. 5 s report delay makes `qdelay` and `loss` oscillate and lose over 10 points.
P11. Stuck-overloaded on a healthy backend: signal designs refuse up to the 80% cap. One liar in four hosts: `flag+ac` refuses about 20%.
P12. Never reports: every signal design equals `none`.

## Kill rules
K1. If a no-new-code baseline (`fixed`, `ac`, `503`, `503+ac`) is within 5 points of the best signal design in every overload scenario, and refuses under 1% in the healthy ones, the claim "Envoy needs a new signal" is dead.
K2. A signal design is out if it refuses over 5% in healthy70, healthy95 or slow, or gets under 80% of the best design's goodput in any overload scenario without faults.
K3. The minimum signal is the one with the least information that survives K2.
K4. If no signal design survives K2, or absent reports are not equal to `none`, no proposal.

# Round 2

Written Sat Dec 26 02:59:35 EST 2026, after seeing a 2-seed run of the main set (not the fault, cost or sensitivity sets), before the code for this round existed.

What the 2-seed look showed: `503` and `503+ac` match or beat every signal design in the overload rows. `ewma` got 66% in `other`, not the 0% we published. Our published runs were 2 h long and measured the last hour; these are 400 s.

New designs, all without a new signal. "sidecar" = an Envoy next to the backend that sees all traffic, which is where the adaptive concurrency docs say that filter belongs:
- `sidecar`: fixed limit of 80 requests in flight, immediate 503 above it (an ordinary `max_requests` circuit breaker). `sidecar+ac`: plus admission control at the clients.
- `sidecar-ewma`, `sidecar-gradient`: adaptive concurrency there.
New set `long`: 7500 s, load step at 100 s, measured over the last 3600 s.
`503+flag+ac` joins the cost set: does a flag add anything to a backend that already rejects?

R1. ewma at the client in `other`, 2 h: under 10%, matching what we published.
R2. sidecar-ewma in own2x and other, 2 h: also decays (under 60% of capacity), since moving it does not remove the runaway.
R3. sidecar-gradient, 2 h: over 85% of capacity in both.
R4. `sidecar` at least 85% for us in `other`, within 3 points of `503`, and within 3 points of the best design in many.
R5. `503+flag+ac` beats `503+ac` by over 5 points only when rejecting costs 0.2 or more at 4x.
R6. `sidecar` refuses under 1% in slow and healthy70, and over 1% in healthy95.

# Round 3

Written Sat Dec 26 03:06:22 EST 2026, after reading rounds 1 (all sets), before reading any round 2 output.

The weak point of `sidecar` is that somebody must pick the number, and stale numbers are why adaptive concurrency exists (#7789). New set `limit`: the sidecar limit set to 32, 48, 80, 160, 320, 640 and 1280 for a backend with 64 workers, in healthy70, slow, own2x and other.

T1. 32 and 48 refuse over 10% in slow and lose over 20% of capacity in own2x (32 only half the workers).
T2. 80 to 640 stay within 5 points of the best in own2x and other.
T3. 1280 collapses like `none` (the queue outlasts the 1 s timeout).
