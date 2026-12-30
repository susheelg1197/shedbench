import com.netflix.concurrency.limits.Limit;
import com.netflix.concurrency.limits.limit.*;
import java.util.*;

public class DataHubTrace {
    static final Map<String, double[]> TRACE = new TreeMap<>();
    static final double MEAN = 80;
    static final int WORKERS = 200;
    record Ev(double t, double sent, int in, boolean done) {}

    static double draw(String shape, Random r) { double[] v = TRACE.get(shape); return Math.max(0.01, v[r.nextInt(v.length)]); }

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

    public static void main(String[] a) throws Exception {
        for (String f : a) {
            Map<String, List<Double>> m = new HashMap<>();
            for (String l : java.nio.file.Files.readAllLines(java.nio.file.Path.of(f))) {
                String[] p = l.split(","); if (p.length != 4) continue;
                try { double v = Double.parseDouble(p[3]); if (v >= 0) m.computeIfAbsent(p[1] + "/" + p[2], k -> new ArrayList<>()).add(v); } catch (NumberFormatException e) { }
            }
            for (var e : m.entrySet()) {
                double mean = e.getValue().stream().mapToDouble(x -> x).average().orElseThrow();
                TRACE.put(new java.io.File(f).getName().substring(0, 2) + ":" + e.getKey(), e.getValue().stream().mapToDouble(x -> x * MEAN / mean).toArray());
            }
        }
        System.out.println("service, GraphQL pool: rejected % (mean of 3 runs) without the window at 45 and 60 in flight, with it at 45 and 60");
        for (String s : TRACE.keySet()) {
            StringBuilder b = new StringBuilder(String.format("%-34s", s));
            for (boolean w : new boolean[] {false, true}) for (double m : new double[] {45, 60}) {
                double x = 0; for (int seed = 1; seed <= 3; seed++) x += run(limit(true, w), s, m, seed)[0] / 3;
                b.append(String.format("  %5.1f", x));
            }
            System.out.println(b);
        }
    }
}
