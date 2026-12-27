"""After the GPU run: does vLLM's scheduler on the CPU make the same decisions when each request is handed over before the same step?

usage: python replay.py VLLM_SRC ADMISSION_DIR TRACE.json.gz ...     (the traces are in the results zip)
Compares every step: one-token requests, other tokens, waiting, running.
"""
import gzip, json, os, re, sys


def replay(A, trace, setting):
    """Returns the number of steps and the first step that differs, or None."""
    s = A.build(setting, 2048, 4096, False); live, when = {}, {}
    for k, n in trace["handed"].items():
        when.setdefault(n, []).append(int(k))
    hasher = A.get_request_block_hasher(A.BLOCK, A.sha256)
    for n, want in enumerate(trace["steps"]):
        for k in sorted(when.get(n, [])):
            _, p, o = trace["requests"][k]
            sp = A.SamplingParams(max_tokens=o); sp.update_from_generation_config({}, A.EOS_TOKEN_ID)
            live[str(k)] = A.Request(str(k), [1000 + k] * p, sp, None, block_hasher=hasher); s.add_request(live[str(k)])
        out = s.schedule(); x = list(out.num_scheduled_tokens.values()); one = sum(v == 1 for v in x)
        if [one, sum(x) - one, len(s.waiting), len(s.running)] != list(want[1:]):
            return len(trace["steps"]), n
        ids = list(out.num_scheduled_tokens)
        toks = [[] if live[r].is_prefill_chunk else [A.EOS_TOKEN_ID if live[r].num_output_tokens + 1 == trace["requests"][int(r)][2] else 7] for r in ids]
        s.update_from_output(out, A.ModelRunnerOutput(req_ids=ids, sampled_token_ids=toks, logprobs=None, prompt_logprobs_dict={}, pooler_output=[]))
        for r in ids:
            if live[r].is_finished():
                del live[r]
    return len(trace["steps"]), None


if __name__ == "__main__":
    src, adm, files = sys.argv[1], sys.argv[2], sys.argv[3:]
    sys.argv = [sys.argv[0], "steady", src, "-"]; sys.path.insert(0, adm)
    import admission as A
    A.init_none_hash(A.sha256); bad = 0
    for f in files:
        setting = re.match(r"main-\w+?-\w+?-(.+)-s\d+\.json", os.path.basename(f)).group(1)
        n, first = replay(A, json.load(gzip.open(f)), setting); bad += first is not None
        print(os.path.basename(f), f"{n} steps", "all equal" if first is None else f"DIFFERS from step {first}")
    print(f"{len(files) - bad} of {len(files)} runs equal")
