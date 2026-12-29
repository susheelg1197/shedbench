"""usage: python compare_builds.py KIT_DIR VLLM_SRC OUT.json   Run once per vLLM build, then compare the two files."""
import json, sys
kit, src, out = sys.argv[1:4]
sys.path.insert(0, kit)
import try_your_load as T
sys.argv = ["admission.py", "try", src, "-"]
import admission as A
import vllm
make = A.create_scheduler
def create(**k):
    if not k.get("scheduler_reserve_full_lifecycle"):
        k.pop("scheduler_reserve_full_lifecycle", None)
    return make(**k)
A.create_scheduler = create
o = dict(vllm=src, cache_tokens=32768, no_prefix_caching=False, max_num_batched_tokens=8192, max_num_seqs=256)
rows = {"vllm": vllm.__file__}
for kind in ("short", "heavy"):
    for arrival in ("burst", "steady"):
        for seed in range(3):
            w = A.workload(kind, arrival, "1x", seed)
            reqs = [(t * 0.045, p, n) for t, p, n, _ in w]   # one step taken as 45 ms
            for mark in T.MARKS:
                r = T.replay((mark, ("t4", 1, 1), o, reqs)); r.pop("clock")
                rows[f"{kind}-{arrival}-{seed}-{mark}"] = r
json.dump(rows, open(out, "w"), indent=1)
