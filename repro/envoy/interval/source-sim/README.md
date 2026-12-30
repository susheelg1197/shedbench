# One extra measurement, in Envoy's own controller source
Simulated time, not a running Envoy. `gradient_controller.cc` of v1.40.2 is compiled against small stand-ins ([shim.h](shim.h)) and driven by a simulated server with 64 workers ([main.cpp](main.cpp)). `now` is the unchanged file. `capped` adds the lines in [patch.py](patch.py): after 5 windows in a row with minRTT plus buffer below the sampleRTT, measure once more, at most once between two periodic measurements. That limit is the rule of carrollco's [envoy#50183](https://github.com/envoyproxy/envoy/pull/50183), written for another case.

    ./build.sh OUT                          # needs a C++20 compiler, curl, python3
    python3 traces.py ../../../../envoy-check/envoy-remedy/trace_ordered.json OUT/traces
    python3 compare.py OUT OUT/traces       # results.txt, 8 seeds per case
    python3 all19.py OUT OUT/traces         # all19.txt, 19 services in normal traffic

What it shows ([results.txt](results.txt), [all19.txt](all19.txt)):
- The unchanged source settles at the limits 7 and 21 after a slowdown of 1.8 and 1.5 times, and refuses requests until the next scheduled measurement.
- With the extra measurement and even response times that is over in 3 to 4 seconds.
- **The price:** about 2 points less work served at twice the capacity with an interval of 60 s, 0.5 at 300 s.
- **Where it does not help:** with recorded response times at 1.5 times slower, single runs still lose more than 100 of 300 seconds, because noise used up the extra measurement. At 2.5 times slower with recorded times and 60 s it is slightly worse. Two of the four services that lose most in normal traffic are not helped.

The stand-ins are single-threaded: this says nothing about locking or races, and the patch has not been built into Envoy.
