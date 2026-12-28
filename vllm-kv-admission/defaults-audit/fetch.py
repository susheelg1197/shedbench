import json, random, subprocess, time
def gh(q, page):
    r = subprocess.run(["gh", "api", "-X", "GET", "search/issues", "-f", f"q={q}", "-F", "per_page=100", "-F", f"page={page}"], capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stderr)
    return json.loads(r.stdout)
P = {}
for a, b in (("2026-06-28", "2026-07-31"), ("2026-08-01", "2026-08-31"), ("2026-09-01", "2026-09-30"), ("2026-10-01", "2026-10-31"), ("2026-11-01", "2026-11-30"), ("2026-12-01", "2026-12-27")):
    k = 1
    while True:
        d = gh(f'repo:vllm-project/vllm is:pr is:merged in:title "[Perf]" merged:{a}..{b}', k)
        for i in d["items"]:
            if "[perf" in i["title"].lower(): P[i["number"]] = dict(number=i["number"], title=i["title"], body=i["body"] or "", merged=i["pull_request"]["merged_at"])
        if len(d["items"]) < 100: break
        k += 1; time.sleep(2)
    print(a, d["total_count"], len(P))
L = [P[n] for n in sorted(P)]
S = L if len(L) < 150 else sorted(random.Random(5).sample(L, 150), key=lambda x: x["number"])
json.dump(S, open("sample.json", "w"), indent=0); print(len(L), "found;", len(S), "in the sample")
