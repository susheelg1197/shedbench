// Netflix's unmodified Gradient2Limit on the 19 slow Alibaba interfaces of ../papertrace, in virtual time.
// 45 requests in flight on average, response times never depend on load, so each rejection is a false one.
// Library defaults: tolerance 1.5, limit from 20 up to 200. See run-trace.sh.
import com.netflix.concurrency.limits.Limit;
import com.netflix.concurrency.limits.limit.*;
import java.nio.file.*;
import java.util.*;
import java.util.function.Supplier;

public class Trace {
    static final double MEAN = 80, LOAD = 45, WARM = 300e3, END = 3900e3;
    record Ev(double t, double sent, int in, boolean done) {}

    /** Share of requests rejected in the hour after five minutes of warm-up. */
    static double run(Limit l, double[] rt, double mean, long seed) {
        Random r = new Random(seed);
        PriorityQueue<Ev> q = new PriorityQueue<>(Comparator.comparingDouble(Ev::t));
        double rate = LOAD / MEAN, n = 0, rejected = 0;
        int out = 0;
        q.add(new Ev(-Math.log(1 - r.nextDouble()) / rate, 0, 0, false));
        while (true) {
            Ev e = q.poll();
            if (e.t > END) return rejected / n;
            if (e.done) {
                out--;
                l.onSample((long) (e.sent * 1e6), Math.max(1, (long) ((e.t - e.sent) * 1e6)), e.in, false);
                continue;
            }
            q.add(new Ev(e.t - Math.log(1 - r.nextDouble()) / rate, 0, 0, false));
            boolean ok = out < l.getLimit();
            if (e.t > WARM) { n++; if (!ok) rejected++; }
            if (!ok) continue;
            out++;
            // The trace has whole milliseconds: spread each reading over its millisecond, then scale to a mean of 80 ms.
            double ms = MEAN * Math.max(rt[r.nextInt(rt.length)] + r.nextDouble() - 0.5, 0.05) / mean;
            q.add(new Ev(e.t + ms, e.t, out, true));
        }
    }

    public static void main(String[] a) throws Exception {
        TreeMap<String, List<Double>> m = new TreeMap<>();
        for (String l : Files.readAllLines(Path.of(a[0]))) {
            String[] p = l.split(",");
            m.computeIfAbsent(p[1] + "/" + p[2], k -> new ArrayList<>()).add(Double.parseDouble(p[3]));
        }
        List<Supplier<Limit>> f = List.of(Gradient2Limit::newDefault, () -> WindowedLimit.newBuilder().build(Gradient2Limit.newDefault()));
        int[] over = new int[2];
        System.out.println("rejected %, mean of 5 seeds: every request | one-second window");
        for (var e : m.entrySet()) {
            double[] rt = e.getValue().stream().mapToDouble(x -> x).toArray();
            double mean = Arrays.stream(rt).average().orElseThrow();
            StringBuilder b = new StringBuilder(String.format("%-26s", e.getKey()));
            for (int j = 0; j < 2; j++) {
                double x = 0;
                for (int s = 1; s <= 5; s++) x += run(f.get(j).get(), rt, mean, s) / 5;
                if (x > 0.01) over[j]++;
                b.append(String.format(" %6.2f", 100 * x));
            }
            System.out.println(b);
        }
        System.out.println("interfaces with more than 1% rejected, of " + m.size() + ": " + over[0] + " | " + over[1]);
    }
}
