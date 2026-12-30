"""python3 judge.py RAW_FOLDER (one folder per machine-group-run with results-*.txt and scrape-*.raw)"""
import collections, pathlib, re, statistics as st, sys
R = pathlib.Path(sys.argv[1]); X = {"c15": 1.5, "c18": 1.8, "c25": 2.5, "t18": 1.8, "t25": 2.5, "rc18": 1.8, "rt18": 1.8, "rc25": 2.5}
step, healthy, void = collections.defaultdict(list), collections.defaultdict(list), []
for d in sorted(R.iterdir()):
    txt = next(d.glob("results-*.txt")).read_text(); lags = [float(x) for x in re.findall(r"lag (\d+) ms", txt)]
    if not lags or max(lags) > 300: void.append(d.name); continue
    if "healthy" in d.name:
        # two lines per setting: 330 s of warm-up, left out as the plan says, then 40 minutes. Told apart by the number of requests.
        # (Corrected Dec 29, 21:00, after a first look: the first version counted the warm-up as well, and I2 then looked held.)
        for n, r, k in re.findall(r"^(\S+)\s+load 0\.7\s+503\s+([\d.]+)%.*?\bn (\d+)\b", txt, re.M):
            if int(k) > 1_000_000: healthy[n].append((d.name, float(r)))
        continue
    S = collections.defaultdict(list)
    for l in next(d.glob("scrape-*.raw")).read_text().splitlines():
        p = l.split(" ")
        if len(p) == 6 and all(p): S[p[1]].append((float(p[0]), int(p[2]), int(p[3]), int(p[4]), int(p[5])))
    for n, v in S.items():
        # the load starts about 5 s after the scrape; the slowdown is found from the first learned baseline only as a check, the clock is used
        t0 = v[0][0] + 5; at = t0 + 700; B = lambda t: max((x for x in v if x[0] <= t), key=lambda x: x[0], default=v[0])[1]
        rate = .35 * 64 / .080; share = [100 * (B(at + s + 1) - B(at + s)) / rate for s in range(0, 860)]
        nxt = next((x[0] - at for x, y in zip(v[1:], v) if x[0] > at + 1 and x[2] == 1 and y[2] == 0), None)          # first probe after the change
        learned = next((x[0] - at for x in v if x[0] > at + 1 and x[4] > 1.3 * [y for y in v if y[0] <= at][-1][4]), None)   # baseline follows
        end = max([s + 1 for s in range(860) if st.mean(share[s:s + 5]) >= 5 and s < (learned or 860) + 5], default=0)
        step[n].append((d.name, nxt, learned, st.mean(share[3:max(4, int((nxt or 860) - 2))]), sum(share[:300]) / 100, end, [y for y in v if y[0] <= (at + (nxt or 860) - 2)][-1][3]))
print("void:", void or "none", "\n\nSlowdown at 35% load: limit before the next probe, share refused until it, when it came, when the new baseline was learned, last second with 5% refused, seconds of traffic lost in 300 s")
for n in sorted(step):
    for r in step[n]: print(f"{n:9s} {r[0]:26s} limit {r[6]:4d}  refused {r[3]:5.1f}%  probe {r[1] or -1:6.1f} s  learned {r[2] or -1:6.1f} s  over by {r[5]:4d} s  lost {r[4]:6.1f} s")
print("\nHealthy, 70% load, 40 minutes: share refused")
for n in sorted(healthy): print(f"{n:9s} mean {st.mean(r for _, r in healthy[n]):6.2f}%   " + "  ".join(f"{r:.2f}" for _, r in healthy[n]))
g = lambda n: [r for _, r in healthy[n]]; ok = lambda c: "HELD" if c else "MISSED"; mean = st.mean
print()
print("I1", ok(all(.3 <= mean(g(n)) <= .7 for n in ("snP_300", "VMy_300"))), "| I2", ok(all(mean(g(n)) >= 3 for n in ("T01_300", "T10_300"))),
      "| I3", ok(all(78 <= r[3] <= 88 for n in ("c18_60", "c18_300") for r in step[n] if r[1] > 8)), "| I4", ok(all(195 <= r[2] <= 310 for r in step["c18_300"])),
      "| I5", ok(all(r[5] <= 15 for n in ("c25_60", "c25_300") for r in step[n])), "| I6", ok(all(12 <= r[3] <= 27 for r in step["c15_300"])),
      "| I7", ok(all(r[3] >= 50 for r in step["t18_300"])), "| I8", ok(all(r[4] <= 15 for n in ("rc18_300", "rt18_300") for r in step[n])), "| I9", ok(all(r <= .3 for n in ("rT01_300", "rVMy_300") for r in g(n))))
