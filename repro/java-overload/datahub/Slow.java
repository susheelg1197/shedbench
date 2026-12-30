import com.netflix.concurrency.limits.Limit;
import com.netflix.concurrency.limits.limit.*;
import java.util.*;
import java.util.concurrent.TimeUnit;

/** The review's two cases: slow requests with a small start limit, and the first minute after a start. Unlimited workers. */
public class Slow {
    record Ev(double t, double sent, int in, boolean done) {}
    static String run(Limit l, double mean, double sigma, double m) {
        double[] edge = {0, 60e3, 600e3, 4200e3}, n = new double[3], rej = new double[3];
        for (int seed = 1; seed <= 3; seed++) {
            Limit x = l == null ? null : l; Random r = new Random(seed);
            PriorityQueue<Ev> q = new PriorityQueue<>(Comparator.comparingDouble(Ev::t)); int out = 0;
            x = make.get(); q.add(new Ev(0, 0, 0, false));
            while (true) {
                Ev e = q.poll(); if (e.t > edge[3]) break;
                if (e.done) { out--; x.onSample((long) (e.sent * 1e6), (long) ((e.t - e.sent) * 1e6), e.in, false); continue; }
                int p = e.t < edge[1] ? 0 : e.t < edge[2] ? 1 : 2;
                q.add(new Ev(e.t - Math.log(1 - r.nextDouble()) * mean / m, 0, 0, false)); n[p]++;
                if (out >= x.getLimit()) { rej[p]++; continue; }
                out++; q.add(new Ev(e.t + mean * Math.exp(sigma * r.nextGaussian() - sigma * sigma / 2), e.t, out, true));
            }
            last = x.getLimit();
        }
        return String.format("%5.1f %5.1f %5.1f  limit %d", 100 * rej[0] / n[0], 100 * rej[1] / n[1], 100 * rej[2] / n[2], last);
    }
    static java.util.function.Supplier<Limit> make; static int last;
    public static void main(String[] a) {
        System.out.println("start limit, mean s, sigma, in flight, window: rejected % in minute 1, minutes 1-10, minutes 10-70");
        double[][] c = {{20, 10, .2, 60}, {20, 10, 1, 60}, {30, 10, .2, 60}, {30, 10, 1, 60}, {20, 5, .2, 60}, {20, 5, 1, 60}, {100, 1, .5, 60}, {100, 1, 1, 60}, {100, .08, .2, 140}, {100, .08, .5, 140}, {100, .08, 1, 140}};
        for (double[] x : c) for (int w : new int[] {0, 1, 5, 30}) {
            make = () -> { Gradient2Limit g = Gradient2Limit.newBuilder().initialLimit((int) x[0]).minLimit(20).maxConcurrency(2000).build();
                return w == 0 ? g : WindowedLimit.newBuilder().maxWindowTime(w, TimeUnit.SECONDS).minWindowTime(w == 30 ? 1 : w, TimeUnit.SECONDS).build(g); };
            System.out.printf("%4.0f %5.2f %.1f %4.0f  %s  %s%n", x[0], x[1], x[2], x[3], w == 0 ? "none" : (w == 30 ? "1-30" : w + " s "), run(null, x[1] * 1000, x[2], x[3]));
        }
    }
}
