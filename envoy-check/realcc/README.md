# Real `ewma_controller.cc` harness (envoyproxy/envoy#47989)

`sim.cc` is the event simulation from `../ewma2`, ported to C++. It drives the controller file from Envoy unchanged: `orig.cc` is `ewma_controller.cc` at 8779f4b. Small stand-ins in `shim/` replace the timer, clock, stats and config; the histogram is the real libcircllhist (py-0.3.2).

Variants:
- `orig.cc`: unchanged.
- `patched.cc`: the limit-move probe with the baseline hold.
- `recovery.cc`: the cut test only.
- `gated.cc`: the cut test with a 1.5x baseline gate.

Build (libcircllhist checked out in `deps/libcircllhist`):

    clang -O2 -c deps/libcircllhist/src/circllhist.c -Ideps/libcircllhist/src -o circllhist.o
    clang++ -std=c++20 -O2 -c -Ishim -Iinc_orig orig.cc -o orig.o
    clang++ -std=c++20 -O2 -Ishim -Iinc_orig sim.cc orig.o circllhist.o -o sim_orig
    ./sim_orig orig 3            # all scenarios, 3 seeds
    ./sim_orig orig 10 S6        # one scenario

For the other variants, replace `orig` with the variant name. Each `inc_<variant>/` folder holds the matching header.

Results are in the `results_*.txt` files. The predictions, written before each run, are in `../ewma2/PREDICTIONS.md`.
