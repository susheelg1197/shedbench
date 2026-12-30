import com.netflix.concurrency.limits.Limit;
import com.netflix.concurrency.limits.limit.*;
import java.util.*;

public class DataHub {
    static final double MEAN = 80;
    static final int WORKERS = 200;
    record Ev(double t, double sent, int in, boolean done) {}

    static double draw(String shape, Random r) {
        if (shape.equals("mix")) { double m = r.nextDouble() < 0.9 ? 20 : 620; return m * Math.exp(0.3 * r.nextGaussian() - 0.045); }
        double s = Double.parseDouble(shape);
        return MEAN * Math.exp(s * r.nextGaussian() - s * s / 2);
    }

    /** From minute 10 to 70: rejected %, median ms, mean limit, limit at the end, busy workers %. */
    static double[] run(Limit l, String shape, double m, long seed) {
        Random r = new Random(seed);
        PriorityQueue<Ev> q = new PriorityQueue<>(Comparator.comparingDouble(Ev::t));
        ArrayDeque<Ev> wait = new ArrayDeque<>();
        int out = 0, busy = 0; double n = 0, rej = 0, lim = 0, work = 0, last = 0, from = 600e3, end = 4200e3;
        ArrayList<Double> rt = new ArrayList<>();
        q.add(new Ev(0, 0, 0, false));
        while (true) {
            Ev e = q.poll();
            if (e.t > end) break;
            if (last >= from) { lim += l.getLimit() * (e.t - last); work += busy * (e.t - last); }
            last = e.t;
            if (e.done) {
                out--;
                if (!wait.isEmpty()) { Ev w = wait.poll(); q.add(new Ev(e.t + draw(shape, r), w.sent, w.in, true)); } else busy--;
                if (e.sent >= from) rt.add(e.t - e.sent);
                l.onSample((long) (e.sent * 1e6), Math.max(1, (long) ((e.t - e.sent) * 1e6)), e.in, false);
                continue;
            }
            double rate = (m > 0 ? m : e.t >= from ? 1.5 * WORKERS : 0.3 * WORKERS) / MEAN;
            q.add(new Ev(e.t - Math.log(1 - r.nextDouble()) / rate, 0, 0, false));
            if (e.t >= from) n++;
            if (out >= l.getLimit()) { if (e.t >= from) rej++; continue; }
            out++;
            if (busy < WORKERS) { busy++; q.add(new Ev(e.t + draw(shape, r), e.t, out, true)); } else wait.add(new Ev(0, e.t, out, true));
        }
        Collections.sort(rt);
        return new double[] {100 * rej / n, rt.get(rt.size() / 2), lim / (end - from), l.getLimit(), 100 * work / WORKERS / (end - from)};
    }

    static Limit limit(boolean graphql, boolean window) {
        Gradient2Limit g = Gradient2Limit.newBuilder().initialLimit(graphql ? 100 : 200).minLimit(20).maxConcurrency(graphql ? 2000 : 5000).build();
        return window ? WindowedLimit.newBuilder().maxWindowTime(30, java.util.concurrent.TimeUnit.SECONDS).build(g) : g;
    }

    public static void main(String[] a) {
        System.out.println("pool, in flight on average (0: overload at 150%), shape, window: rejected % (min-max), median ms, mean limit, limit at the end, busy %");
        for (boolean window : new boolean[] {false, true}) for (boolean gql : new boolean[] {true, false}) for (double m : new double[] {30, 45, 60, 100, 140, 0}) for (String s : new String[] {"0.5", "1.0", "mix"}) {
            double[] sum = new double[5]; double lo = 1e9, hi = 0;
            for (int seed = 1; seed <= 5; seed++) { double[] x = run(limit(gql, window), s, m, seed); lo = Math.min(lo, x[0]); hi = Math.max(hi, x[0]); for (int i = 0; i < 5; i++) sum[i] += x[i] / 5; }
            System.out.printf("%-7s %4.0f  %-3s  %-6s  %5.1f (%.1f-%.1f)  %5.0f ms  %5.0f  %5.0f  %5.1f%n", gql ? "graphql" : "default", m, s, window ? "window" : "none", sum[0], lo, hi, sum[1], sum[2], sum[3], sum[4]);
        }
    }
}
