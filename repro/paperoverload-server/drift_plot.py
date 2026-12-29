"""Draws climb.pdf: the limit gained since the fifth minute of the overload, measured (drift.txt) and calculated (the rule of drift_judge.py). Needs matplotlib."""
import math
import matplotlib
matplotlib.use("pdf")
import matplotlib.pyplot as plt
from drift_judge import Phi, phi

def path(sigma, k, q, window, start, s=.2, minutes=15, cap=1000):
    """drift_judge.gain, but returning the gain after 0, 1, ... minutes."""
    T = (window - 1) / 2
    e = math.sqrt(math.exp(sigma**2) - 1) / math.sqrt(64 / .08)
    l = .6 * start
    b = s + 1 / T
    r = (math.sqrt(b * b + 4 * s * (k - 1) / T) - b) / 2
    L = (r * (l + q / (k - 1)) / s + l - q) / k if k > 1 else l - q * T / window
    out, seen = [], None
    for t in range(40000):
        d, u = l - k * L, l * e
        l = min(cap, l + s * (q - d * Phi(d / u) - u * phi(d / u)))
        L += (l - L) / (T + .5)
        if seen is None and l >= start:
            seen, base = t, l
        if seen is not None and (t - seen) % 60 == 0:
            out.append(l - base)
            if len(out) > minutes:
                return out

rows = {}
for line in open("drift.txt").read().split("\n")[1:]:
    f = line.split(",")
    if len(f) > 9:
        rows.setdefault((float(f[0][2:]), float(f[2]), int(f[4]), int(f[5])), []).append([float(x) for x in f[9:]])

plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
fig, axes = plt.subplots(1, 2, figsize=(5.3, 2.4), constrained_layout=True)
left = [((.5, 1, 4, 150), "o", "black"), ((1, 1, 4, 150), "s", "white"), ((.5, 1, 8, 600), "^", "black"), ((.5, 1, 4, 300), "v", "white"), ((1, 1, 8, 600), "D", "0.6"), ((.25, 1, 4, 600), "o", "white")]
right = [((.25, 1.5, 4, 600), "o", "black"), ((.5, 1.2, 4, 600), "s", "white")]
for ax, sets in ((axes[0], left), (axes[1], right)):
    for key, mark, fill in sets:
        runs = rows[key]
        got = [sum(m[9 + i] - m[9] for m in runs) / len(runs) for i in range(16)]
        start = sum(m[9] for m in runs) / len(runs)
        x = [5 + i for i in range(16)]
        ax.plot(x, path(*key, start), color="0.35", lw=.9, zorder=1)
        tau = f"$\\tau={key[1]:g}$, " if ax is axes[1] else ""
        ax.plot(x, got, mark, ms=3.4, mfc=fill, mec="black", mew=.6, zorder=2, label=f"{tau}$\\sigma={key[0]:g}$, $q={key[2]}$, $W={key[3]}$")
        print(key, "measured", round(got[-1], 1), "calculated from the measured start", round(path(*key, start)[-1], 1))
    ax.set_xlabel("Minutes of overload")
    ax.set_xlim(4.5, 20.8)
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=6.3, loc="upper left", handletextpad=.2, borderaxespad=0, labelspacing=.25)
axes[0].set_ylim(0, 62)
axes[0].set_ylabel("Places gained since minute 5")
axes[0].set_title("(a) $\\tau=1$", fontsize=8)
axes[1].set_title("(b) $\\tau>1$", fontsize=8)
fig.savefig("climb.pdf", metadata={"CreationDate": None})
