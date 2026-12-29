"""The whole next_session.ipynb on the stand-in engine: cut after the caching and burst runs, resumed on a new machine, then run again.
usage: SPD=TEMP_DIR python test_next_session.py PATH/TO/steady   (needs the network for the pinned files; no GPU)"""
import json,os,sys,types,shutil,pathlib,tempfile,hashlib,contextlib,io,collections
HERE=pathlib.Path(sys.argv[1]); top=pathlib.Path(tempfile.mkdtemp(dir=os.environ["SPD"])); (top/"bin").mkdir()
sys.path.insert(0,str(HERE)); import selftest
fk=top/"fake_engine.py"; s=(HERE/"fake_engine.py").read_text(); a="    def get_metrics(self):"; assert s.count(a)==1
c="enable_caching=False"; assert s.count(c)==1
d="async_scheduling=False, max_num_seqs"; assert s.count(d)==1; e="types.SimpleNamespace(scheduler=self.s)"; assert s.count(e)==1; f="    @property\n    def total(self)"; assert s.count(f)==1
# a decode-only server: the prompt is there at the first start, all but its last token; after a stop it is computed again
for old,new in (("        self.waiting, self.running, self.requests","        self.connector=type((kw.get('kv_transfer_config') or {}).get('kv_connector','NoneType'),(),{})(); self.ready=bool(kw.get('kv_transfer_config')); self.given=set()\n        self.waiting, self.running, self.requests"),
                ("x = min(r.total, left); whole = self.need(r.total)","new = self.ready and r.rid not in self.given; have = r.total - 1 if new else 0; x = min(r.total - have, left); whole = self.need(r.total)"),
                ("r.blocks = self.need(x); self.pool.free -= r.blocks; n[r.rid] = x","r.num_computed_tokens = have; self.given.add(r.rid); r.blocks = self.need(have + x); self.pool.free -= r.blocks; n[r.rid] = x")):
    assert s.count(old)==1,old; s=s.replace(old,new)
fk.write_text(s.replace(c,"enable_caching=kw.get('enable_prefix_caching',False)").replace(d,"async_scheduling=kw.get('async_scheduling',False), max_num_seqs").replace(e,"types.SimpleNamespace(scheduler=self.s, batch_queue=[])").replace(f,"    @property\n    def num_output_tokens(self): return self.out\n"+f).replace(a,"    def reset_prefix_cache(self): return True\n"+a))
fake=top/"python"; fake.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{fk}" "$@"\n'); fake.chmod(0o755)
smi=top/"bin/nvidia-smi"; smi.write_text(selftest.FAKE_SMI); smi.chmod(0o755)
shutil.disk_usage=lambda p: types.SimpleNamespace(free=50e9)
os.environ.update(PATH=f"{top}/bin:"+os.environ["PATH"],FAKE_GPU="Tesla T4",PYTHONDONTWRITEBYTECODE="1")
cells=["".join(c["source"]) for c in json.load(open(HERE/"next-session/next_session.ipynb"))["cells"] if c["cell_type"]=="code"]
fsha=hashlib.sha256(fk.read_bytes()).hexdigest()
def session(base,card,upto=None):
    base.mkdir(exist_ok=True); os.environ.update(ADMISSION_BASE=str(base),FAKE_CARD=card); g={"__name__":"__main__"}; err=None
    for m in ("analyze","steady"): sys.modules.pop(m,None)
    keep=list(sys.path); out=io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            for c in cells:
                t=c.split("\n",1)[0]
                if upto and upto in t: break
                if any(x in t for x in ("Install vLLM","Apply the PR","Download the model")):
                    g["S"]["done"].update(install=True,patch=True,model=True); g.update(PY=str(fake),MODEL_DIR="x",FILES={f:["",fsha] for f in "abcd"}); continue
                exec(compile(c,t,"exec"),g)
    except Exception as e: err=repr(e)[:600]
    sys.path[:]=keep; return g,err,out.getvalue()
def show(tag,base,err,out):
    o=base/"admission_gpu_steady"; R=[json.loads(l) for l in open(o/"results.jsonl")]; C=[json.loads(l) for l in open(o/"results_caching.jsonl")] if (o/"results_caching.jsonl").exists() else []
    print(tag,"err",err,"| main rows",len(R),dict(collections.Counter((r["phase"],r["work"]) for r in R)),"| caching",len(C),"dups",len(C)-len({(r["setting"],r["work"],r["seed"]) for r in C}))
    q=o/"results_async.jsonl"; Q=[json.loads(l) for l in open(q)] if q.exists() else []; print("    async rows",len(Q),"distinct",len({(r["setting"],r["work"],r["seed"]) for r in Q}),"all flags on",all(r["env"]["running_settings"]["async_scheduling"] and r["env"]["running_settings"]["prefix_caching"] for r in Q),"checks",all(r["lengths_ok"] and r["ledger_ok"] for r in Q))
    q=o/"results_bursts.jsonl"; Q=[json.loads(l) for l in open(q)] if q.exists() else []; print("    burst rows",len(Q),"distinct",len({(r["setting"],r["work"],r["load"],r["seed"]) for r in Q}),"caching on",all(r["env"]["running_settings"]["prefix_caching"] for r in Q),"complete",all(r["completed"]==128 for r in Q))
    q=o/"results_decode.jsonl"; Q=[json.loads(l) for l in open(q)] if q.exists() else []; print("    decode rows",len(Q),"distinct",len({(r["setting"],r["load"],r["seed"]) for r in Q}),"connector",{r["env"]["running_settings"]["connector"] for r in Q},"ledger ok",all(r["ledger_ok"] and r["lengths_ok"] for r in Q))
    print("   ",[l for l in out.splitlines() if l.startswith("DONE")])
    print("    bench.py back to original:", "enable_prefix_caching=False" in (o/"bench.py").read_text())
a=top/"a"; g,e,o=session(a,"one",upto="9. Repetition 1"); show("cut after caching",a,e,o)
b=top/"b"; b.mkdir(); shutil.copy(a/"admission_gpu_steady/admission_gpu_steady_results.zip",b/"admission_gpu_steady_results (1).zip"); g,e,o=session(b,"two"); show("resumed on a new machine",b,e,o)
n=sum(1 for _ in open(b/"admission_gpu_steady/results.jsonl")); g,e,o=session(b,"two"); show("Run all again",b,e,o); print("    new rows on the third pass:",sum(1 for _ in open(b/"admission_gpu_steady/results.jsonl"))-n)
shutil.rmtree(top)
