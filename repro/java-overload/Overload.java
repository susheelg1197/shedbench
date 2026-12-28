// A real overload for Netflix's unmodified Gradient2Limit, in virtual time: 30 minutes at 70% load, 60 minutes at 150%,
// 30 minutes at 70%. 64 workers, first come first served, lognormal service times with a mean of 80 ms.
// The Java counterpart of ../paperoverload. See run.sh.
import com.netflix.concurrency.limits.Limit;
import com.netflix.concurrency.limits.limit.*;
import java.util.*;
import java.util.function.Supplier;

public class Overload {
    static final double MEAN = 80, START = 1800e3, STOP = 5400e3, END = 7200e3;
    static final int WORKERS = 64, SEEDS = 5;
    static final double[] EDGE = {600e3, START, START + 30e3, START + 120e3, START + 600e3, STOP, STOP + 120e3, END};
    static final String[] NAME = {"before", "0-30 s", "30 s-2 min", "2-10 min", "10-60 min", "after 0-2 min", "after 2-30 min"};
    record Ev(double t, double sent, int in, boolean done) {}

    static int phase(double t) { for (int i = NAME.length - 1; i >= 0; i--) if (t >= EDGE[i]) return i; return -1; }

    /** Per phase: rejected %, busy workers %, median ms, mean limit. */
    static double[][] run(Limit l, double sigma, long seed) {
        Random r = new Random(seed);
        PriorityQueue<Ev> q = new PriorityQueue<>(Comparator.comparingDouble(Ev::t));
        ArrayDeque<Ev> wait = new ArrayDeque<>();
        int k = NAME.length, out = 0, busy = 0;
        double[] n = new double[k], rej = new double[k], work = new double[k], lim = new double[k];
        List<List<Double>> rt = new ArrayList<>();
        for (int i = 0; i < k; i++) rt.add(new ArrayList<>());
        double last = 0;
        q.add(new Ev(0, 0, 0, false));
        while (true) {
            Ev e = q.poll();
            if (e.t > END) break;
            int p = phase(last);
            if (p >= 0) { work[p] += busy * (e.t - last); lim[p] += l.getLimit() * (e.t - last); }
            last = e.t;
            if (e.done) {
                out--;
                if (!wait.isEmpty()) { Ev w = wait.poll(); q.add(new Ev(e.t + draw(sigma, r), w.sent, w.in, true)); } else busy--;
                int s = phase(e.sent);
                if (s >= 0) rt.get(s).add(e.t - e.sent);
                l.onSample((long) (e.sent * 1e6), Math.max(1, (long) ((e.t - e.sent) * 1e6)), e.in, false);
                continue;
            }
            double load = e.t >= START && e.t < STOP ? 1.5 : 0.7;
            q.add(new Ev(e.t - Math.log(1 - r.nextDouble()) * MEAN / (load * WORKERS), 0, 0, false));
            p = phase(e.t);
            if (p >= 0) n[p]++;
            if (out >= l.getLimit()) { if (p >= 0) rej[p]++; continue; }
            out++;
            if (busy < WORKERS) { busy++; q.add(new Ev(e.t + draw(sigma, r), e.t, out, true)); } else wait.add(new Ev(0, e.t, out, true));
        }
        double[][] o = new double[k][];
        for (int i = 0; i < k; i++) {
            double d = EDGE[i + 1] - EDGE[i];
            Collections.sort(rt.get(i));
            o[i] = new double[] {100 * rej[i] / n[i], 100 * work[i] / WORKERS / d, rt.get(i).get(rt.get(i).size() / 2), lim[i] / d};
        }
        return o;
    }

    static double draw(double sigma, Random r) { return MEAN * Math.exp(sigma * r.nextGaussian() - sigma * sigma / 2); }

    static Limit windowed(int cap) { return WindowedLimit.newBuilder().build(Gradient2Limit.newBuilder().maxConcurrency(cap).build()); }

    public static void main(String[] a) {
        LinkedHashMap<String, Supplier<Limit>> f = new LinkedHashMap<>();
        f.put("one-second window, maxConcurrency 200 (default)", () -> windowed(200));
        f.put("one-second window, maxConcurrency 1000", () -> windowed(1000));
        f.put("one-second window, maxConcurrency 80", () -> windowed(80));
        f.put("no window, maxConcurrency 200 (default)", Gradient2Limit::newDefault);
        for (double sigma : new double[] {0.25, 0.5, 1}) {
            System.out.printf("lognormal sigma %.2f, unloaded median %.0f ms%n", sigma, MEAN * Math.exp(-sigma * sigma / 2));
            for (var c : f.entrySet()) {
                System.out.println("  " + c.getKey());
                double[][] m = new double[NAME.length][4];
                for (int s = 1; s <= SEEDS; s++) {
                    double[][] x = run(c.getValue().get(), sigma, s);
                    for (int i = 0; i < m.length; i++) for (int j = 0; j < 4; j++) m[i][j] += x[i][j] / SEEDS;
                }
                for (int i = 0; i < m.length; i++)
                    System.out.printf("    %-15s rejected %5.1f%%  work %5.1f%%  median %5.0f ms  limit %4.0f%n", NAME[i], m[i][0], m[i][1], m[i][2], m[i][3]);
            }
        }
    }
}
