"""Replay recorded GPU traces through a vLLM release that lacks pull request #66680.

usage: python replay_release.py VLLM_SRC ADMISSION_DIR STEADY_DIR TRACE.json.gz ...
Same as ../steady/replay.py, but the pull request's option is left out. It must be off, so nothing else changes.
"""
import gzip, json, os, re, sys

src, adm, steady, files = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
sys.path[:0] = [steady, adm]
sys.argv = [sys.argv[0], "steady", src, "-"]
import admission as A  # noqa: E402
from replay import replay  # noqa: E402
import vllm  # noqa: E402

print("vllm from", os.path.relpath(os.path.dirname(vllm.__file__), os.path.dirname(src)))
make = A.create_scheduler


def without_option(**k):
    assert not k.pop("scheduler_reserve_full_lifecycle"), "needs the pull request"
    return make(**k)


A.create_scheduler = without_option
A.init_none_hash(A.sha256)
bad = 0
for f in files:
    setting = re.match(r"main-\w+?-\w+?-(.+)-s\d+\.json", os.path.basename(f)).group(1)
    n, first = replay(A, json.load(gzip.open(f)), setting)
    bad += first is not None
    print(os.path.basename(f), f"{n} steps", "all equal" if first is None else f"DIFFERS from step {first}")
print(f"{len(files) - bad} of {len(files)} runs equal")
