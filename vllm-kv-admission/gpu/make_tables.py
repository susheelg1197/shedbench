"""Rebuild the GPU tables of Paper 5 from the raw records. Usage: python3 make_tables.py"""
import json, os, statistics as st
H = os.path.dirname(os.path.abspath(__file__))
def load(d): return [json.loads(l) for l in open(os.path.join(H, d, 'results.jsonl'))]
def table(d):
    R = [r for r in load(d) if r['phase'] == 'main' and r['mode'] == 'sync']
    print(f'\n## {d}: {len(R)} runs, lengths ok in {sum(bool(r["lengths_ok"]) for r in R)}')
    key = lambda r: (r['setting'], r['slack']); base = {(r['slack'], r['seed']): r for r in R if r['setting'] == 'default'}
    print('| setting | cap | tok/s each | vs default % | per step % | recomputed % | first token s mean | p99 gap ms | longest gap s each | ms/step | preempt | free% waiting | max running |')
    for k in sorted({key(r) for r in R}):
        X = sorted((r for r in R if key(r) == k), key=lambda r: r['seed'])
        rel = lambda f: ', '.join(f"{100*(r[f]/base[(r['slack'], r['seed'])][f]-1):+.1f}" for r in X if (r['slack'], r['seed']) in base)
        m = lambda f: st.mean(r[f] for r in X if r[f] is not None) if any(r[f] is not None for r in X) else float('nan')
        each = lambda f, n=1: ', '.join(f'{r[f]:.{n}f}' for r in X)
        print('|', ' | '.join([*map(str, k), each('tok_per_s', 0), rel('tok_per_s'), rel('tok_per_step'), f"{m('recomputed_pct'):.1f}", f"{m('ttft_mean'):.1f}", f"{1e3*m('itl_p99'):.0f}", each('itl_max'), f"{m('ms_per_step'):.1f}", each('preemptions', 0), f"{m('free_pct_while_waiting'):.0f}", each('max_running', 0)]), '|')
    print('other phases:', [(r['phase'], r['mode'], r['setting'], r['slack'], r['seed'], round(r['tok_per_s'])) for r in load(d) if r not in R])
def fit(ds):
    import numpy as np
    R = [r for d in ds for r in load(d) if r['phase'] == 'main' and r['mode'] == 'sync']
    # seconds = a*steps + b*output tokens (one per running request per step) + c*prompt-like tokens
    A = np.array([[r['steps'], r['output_tokens'], r['scheduled_tokens'] - r['output_tokens']] for r in R], float); y = np.array([r['engine_seconds'] for r in R])
    c, *_ = np.linalg.lstsq(A, y, rcond=None); e = 100*(A @ c / y - 1)
    print(f'\nfit {ds}: {1e3*c[0]:.2f} ms/step, {1e3*c[1]:.3f} ms/output token, {1e3*c[2]:.3f} ms/other token; r = {c[2]/c[0]:.4f}; error {e.min():+.1f} to {e.max():+.1f}%')
D = ['.', 'trace']
for d in D: table(d)
for s in ([D[0]], [D[1]], D): fit(s)
