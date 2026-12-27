"""Builds admission_gpu_steady.ipynb from the third notebook (setup cells, patch, versions) and the files of this folder. Runs nothing."""
import hashlib, json, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
n = json.load(open("../admission_gpu_round3.ipynb")); old = n["cells"]; src = lambda i: "".join(old[i]["source"])


def rep(s, a, b, times=1):
    assert s.count(a) == times, (a[:70], s.count(a)); return s.replace(a, b)


def code(s):
    return dict(cell_type="code", metadata={"cellView": "form"}, execution_count=None, outputs=[], source=s.rstrip("\n").splitlines(True))


def put(title, name):
    text = open(name).read(); assert "'''" not in text and not text.endswith("\\")
    return code(f"#@title {title} {{ display-mode: \"form\" }}\nput('{name}', '{hashlib.sha256(text.encode()).hexdigest()}', r'''{text}''')\n")


INTRO = open("intro.md").read()
s1 = rep(src(1), "TARGET_MIN = 60\n", "").replace("admission_gpu_round3", "admission_gpu_steady")
s1 = rep(s1, 'if k in ("gate", "warmup")}', 'if k in ("gate", "rehearsal")}')
s2 = src(2)
i, j = s2.index('if not shutil.which("nvidia-smi"):'), s2.index("q = sh(")
s2 = s2[:i] + '''NO_T4 = ("no T4 GPU, so nothing was started and no time was lost. In Colab: Runtime > Change runtime type > T4 GPU > Save, then Run all. "
         "If T4 cannot be chosen or Colab says that no GPU is free, the free quota is used up: come back in about a day. ")
if not shutil.which("nvidia-smi"):
    stop(NO_T4, download=False)
''' + s2[j:]
s2 = rep(s2, 'stop(f"this machine has a {g[0]}, but the test is planned for a T4. Choose T4 GPU in the runtime settings.")', 'stop(NO_T4 + f"This machine has a {g[0]}.", download=False)')
s2 = rep(s2, 'done("gpu", t)', '''MACHINE = sh("nvidia-smi --id=0 --query-gpu=uuid --format=csv,noheader", check=False).strip()
S.setdefault("machines", []).append(MACHINE)
sys.path.insert(0, str(OUT))
done("gpu", t)''')
s11 = src(11)
s11 = rep(s11, 'EXPECT = json.loads((OUT / "expect.json").read_text())\n', "")
s11 = rep(s11, 'sys.path.insert(0, str(OUT))\nimport importlib, gzip, analyze\nimportlib.reload(analyze)\n', 'import importlib, analyze, steady\nimportlib.reload(analyze); importlib.reload(steady)\n')
s11 = rep(s11, 'def run_engine(job, timeout=2400, tries=2):', 'def run_engine(job, timeout=1200, tries=2):')
s11 = rep(s11, 'traces=str(OUT / "traces"), eager', 'traces=str(OUT / "traces"), machine=MACHINE, eager')
s11 = rep(s11, '''f"{job['phase']}-{job['mode']}-{job['setting']}-{job.get('rep', 0)}"''', '''f"{job['phase']}-{job['cells'][0]['work']}-{job['setting']}-{job.get('rep', 0)}"''')
s11 = rep(s11, 'stop(bad[-1], download=job["mode"] == "sync")', 'stop(bad[-1])')
i, j = s11.index("LENGTHS = ["), s11.index("if not S[\"done\"].get(\"gate\"):")
s11 = s11[:i] + '''LENGTHS = [1, 2, 3, 5, 9, 16, 17, 33, 64, 100, 129, 200]
many = [[50 + i, o, 2048 if i % 2 else o] for i, o in enumerate(LENGTHS)] + [[2000 + i, o, o] for i, o in enumerate(LENGTHS)]   # long prompts are split over steps
gate = dict(phase="gate", setting="full", cells=[dict(work="len", load="all", seed=0, requests=many)])
''' + s11[j:]
s11 = rep(s11, "{r['wrong_lengths']} of {r['n']} requests", "{r['wrong_lengths']} of {r['planned']} requests")
REHEARSAL = '''#@title 8. Rehearsal: 40 seconds of steady arrivals above what memory can hold (not counted)
need("gate")
t = time.time()
r = last("rehearsal", "default")
if not (S["done"].get("rehearsal") and r and analyze.usable(r)):
    ok = run_engine(dict(phase="rehearsal", setting="default", cells=[dict(work="chat", load=3.0, seed=99, times=[10, 20, 10])]))
    r = last("rehearsal", "default")
    if r and not analyze.usable(r):
        stop(f"the bookkeeping is wrong with steady arrivals: lengths ok {r['lengths_ok']}, token balance off by {r['ledger_gap']}, "
             f"stops {r['preemptions_run']} here and {r['preemptions_vllm_metric']} in vLLM. Nothing was measured yet.")
    if not ok:
        stop("the rehearsal failed:\\n" + S.get("last_error", "")[-2500:])
    if r["preemptions_run"] == 0 or r["cancelled"] == 0:
        stop(f"the rehearsal did not fill the memory: {r['preemptions_run']} stops, {r['cancelled']} open requests at the end")
log(f"rehearsal passed: {r['preemptions_run']} stops, {r['cancelled']} open requests cancelled, all counts add up")
WORK = analyze.next_work(analyze.load(RESULTS)) or analyze.WORKS[-1]
log(f"this session measures: {WORK}")
done("rehearsal", t)
'''
REP = '''#@title {title}. Repetition {k1} of 3 (about 25 minutes)
need({needs})
t = time.time()
for job in analyze.plan(WORK, {k}):
    if not run_engine(job):
        log("skipped after two tries; the last cell will report the runs as missing")
S.setdefault("gpu_state", []).append(sh("nvidia-smi --id=0 --query-gpu=temperature.gpu,clocks.sm,clocks.mem,power.draw,clocks_throttle_reasons.active --format=csv,noheader", check=False).strip())
done("rep{k1}", t)
save(download=True)
'''
RESULT = '''#@title 12. Results
need("rep3")
rows = analyze.load(RESULTS)
text = f"# Steady arrivals on {S['env']['gpu']}, vLLM {VLLM_VERSION} + PR #66680, {MODEL}\\n"
S["summary"], S["verdicts"] = {}, {}
for w in analyze.WORKS:
    T, V = analyze.table(rows, w), analyze.verdicts(rows, w)
    if T:
        S["summary"][w], S["verdicts"][w] = T, V
        text += f"\\n## {w}: warm-up {steady.WARM[w]} s, window {steady.WINDOW} s\\n" + analyze.show(T) + "\\n\\n" + "\\n".join(f"- {x}" for x in analyze.notes(rows, w))
        text += "\\n\\n" + "\\n".join(f"- {k}: **{v}**" for k, v in V.items()) + "\\n"
(OUT / "summary.md").write_text(text)
save(download=True)
try:
    from IPython.display import Markdown, display
    display(Markdown(text))
except ImportError:
    print(text)
if not analyze.complete(rows, WORK):
    raise Stop(f"some runs of {WORK} are missing. Click Runtime > Run all once more; finished runs are skipped.")
print(f"DONE with {WORK}. Send back this file:", ZIP)
if analyze.next_work(rows):
    print(f"The other half ({analyze.next_work(rows)}) is a second session of the same length. When you want it, click Run all again (on a new machine, first drag this zip into the Files panel).")
'''
cells = [dict(cell_type="markdown", metadata={}, source=INTRO.splitlines(True)), code(s1), code(s2),
         put("3a. Arrivals, window rule and metrics", "steady.py"), put("3b. Benchmark script (one engine, one setting)", "bench.py"),
         put("3c. Run plan and summary", "analyze.py"), put("3d. Chat lengths: Azure LLM inference trace 2023, conversation (CC-BY)", "chat_windows.json"),
         code(rep(src(6), "3d. The Python", "3e. The Python")), code(rep(src(7), "3e. Exact", "3f. Exact")),
         code(src(8)), code(src(9)), code(src(10)), code(s11), code(REHEARSAL)]
cells += [code(REP.replace("{title}", str(9 + k)).replace("{k1}", str(k + 1)).replace("{k}", str(k)).replace("{needs}", '"rehearsal"')) for k in range(3)] + [code(RESULT)]
n["cells"] = cells
for c in cells:
    text = "".join(c["source"]); assert "round3" not in text and "EXPECT" not in text, text[:60]
    if c["cell_type"] == "code":
        compile(text, "cell", "exec")
json.dump(n, open("admission_gpu_steady.ipynb", "w"), indent=1)
print("cells", len(cells), "code cells compiled", sum(c["cell_type"] == "code" for c in cells))
