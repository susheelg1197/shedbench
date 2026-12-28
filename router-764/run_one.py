#!/usr/bin/env python3
"""One run: 4 mock LLM servers, one real vllm-router, one open-loop client.

All three share one clock (t = 0 when load starts). Prints one JSON line.
Mocks have a fixed token rate and fixed slots, so results do not depend on CPU
speed as long as max_lag_ms (event-loop lateness, reported) stays small.
"""
import argparse, asyncio, collections, hashlib, json, os, random, re, sys, time

p = argparse.ArgumentParser()
a = p.add_argument
a("--bin", required=True); a("--rule", default="")      # "" = commit as built
a("--mode", default="healthy"); a("--load", type=float, default=.85)
a("--seed", type=int, default=0); a("--port", type=int, required=True)
a("--thr", type=int, default=2); a("--cap-ms", type=int, default=2000)
a("--scale", type=float, default=1.0)   # 10 = real time (60 s streams, 30 s timer)
a("--open-s", type=int, default=0)      # override the breaker timer
a("--slots", type=int, default=32); a("--policy", default="power_of_two")
a("--sessions", type=int, default=0); a("--no-retry", action="store_true")
a("--route", default="/v1/chat/completions"); a("--fixed-len", action="store_true")
a("--break-tokens", type=int, default=4); a("--end", type=float, default=48)
a("--heal", type=float, default=24); a("--req-timeout", type=int, default=1800)
a("--patience", type=float, default=10); a("--keep", action="store_true")
a("--fail-thr", type=int, default=5)
a("--ret-after-open", type=float, default=0)  # B returns this many s after the breaker opens
a("--window", type=float, default=600)      # s after half-open, for the "win" counts
A = p.parse_args()
S = A.scale
TOK, FIRST = .25 * S, .05 * S
T_FAIL, T_RET, T_HEAL, T_WIN, T_END = 8 * S, 10 * S, A.heal * S, 11 * S, A.end * S
MEAN_TOK = 24
T0 = None
now = lambda: time.monotonic() - T0
B = 1  # index of the server that fails


class Mock:
    def __init__(s, i, port):
        s.i, s.port, s.free, s.q, s.conns, s.srv = i, port, A.slots, collections.deque(), set(), None
        s.running = 0; s.cold_left = 0; s.log = []; s.back = False; s.stalled = None

    def state(s):
        if s.i != B or T0 is None or now() < T_FAIL: return "healthy"
        t = now()
        if A.ret_after_open:
            if not s.back: return "down"
            if A.mode == "stall1": return "stall1" if s.stalled is None else "healthy"
        elif t < T_RET: return "down"
        if A.mode in ("connect", "break", "breakload", "hang") and t >= T_HEAL: return "healthy"
        return A.mode

    async def listen(s):
        s.srv = await asyncio.start_server(s.conn, "127.0.0.1", s.port, reuse_address=True, backlog=512)

    def stop(s):
        s.srv.close()
        for w in list(s.conns): w.transport.abort()

    async def take(s):
        if s.free: s.free -= 1
        else:
            f = asyncio.get_running_loop().create_future(); s.q.append(f)
            try: await f
            except asyncio.CancelledError:
                if f.done() and not f.cancelled(): s.give()
                raise
        s.running += 1

    def give(s):
        while s.q:
            f = s.q.popleft()
            if not f.done(): f.set_result(None); return
        s.free += 1

    async def conn(s, r, w):
        s.conns.add(w)
        try:
            while True:
                head = await r.readuntil(b"\r\n\r\n")
                m = re.search(rb"content-length: (\d+)", head, re.I)
                body = await r.readexactly(int(m[1])) if m else b""
                if not head.startswith(b"POST"):
                    w.write(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 2\r\n\r\n{}")
                    continue
                if head.split()[1] != A.route.encode():  # cache_aware asks every worker to tokenize (/render, /tokenize); this mock cannot
                    w.write(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n"); continue
                if not await s.stream(json.loads(body), r, w): return
        except (asyncio.IncompleteReadError, ConnectionError): pass
        finally:
            s.conns.discard(w); w.transport.abort()

    async def stream(s, req, r, w):
        """Serve one stream. Watches the socket so a client that leaves frees the slot."""
        n = int(req.get("max_tokens") or req.get("max_output_tokens") or 24)
        work = asyncio.ensure_future(s.serve(n, w))
        gone = asyncio.ensure_future(r.read(1))
        try:
            await asyncio.wait({work, gone}, return_when=asyncio.FIRST_COMPLETED)
            return work.done() and not work.cancelled() and work.exception() is None and work.result()
        finally:
            for x in (work, gone):
                if not x.done():
                    x.cancel()
                    try: await x
                    except (asyncio.CancelledError, Exception): pass

    async def serve(s, n, w):
        chunk = lambda d: w.write(b"%x\r\n%s\r\n" % (len(d), d))
        w.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nTransfer-Encoding: chunked\r\n\r\n")
        st = s.state()
        t_in = now()
        if st == "hang": await asyncio.sleep(max(0, T_HEAL - now())); return False
        if st == "stall1": s.stalled = t_in  # the first stream after the return, so the probe
        await s.take()
        try:
            t = time.monotonic() + FIRST
            if st == "cold" and s.cold_left > 0: s.cold_left -= 1; t += 2 * S
            step = TOK * (3 if st == "slow" else 1)
            for k in range(n):
                await asyncio.sleep(max(0, t - time.monotonic()))
                if k == 1 and st == "stall1": await asyncio.Event().wait()
                if k == A.break_tokens and (st == "break" or (st == "breakload" and s.running > 8)):
                    s.log.append((t_in, now(), n, 0)); return False
                chunk(b'data: {"id":"c","object":"chat.completion.chunk","created":1,"model":"m","choices":[{"index":0,"delta":{"content":"%d"},"finish_reason":null}]}\n\n' % s.i)
                t += step
            await asyncio.sleep(max(0, t - time.monotonic()))
            chunk(b"data: [DONE]\n\n"); w.write(b"0\r\n\r\n")
            s.log.append((t_in, now(), n, 1))
            return True
        finally:
            s.running -= 1; s.give()


pool = []


async def one(port, n, sess, out, idx):
    t0 = now(); status = 0; ttft = None; srv = None; ok = False
    body = json.dumps({"model": "m", "stream": True, "max_tokens": n, "input": "x%d" % idx,
                       "messages": [{"role": "user", "content": "x%d" % idx}]}).encode()
    head = (f"POST {A.route} HTTP/1.1\r\nHost: r\r\nContent-Type: application/json\r\n"
            + (f"x-session-id: s{sess}\r\n" if sess is not None else "")
            + f"Content-Length: {len(body)}\r\n\r\n").encode()
    r = w = None
    try:
        while pool:
            r, w = pool.pop()
            if not r.at_eof() and not w.transport.is_closing(): break
            w.transport.abort(); w = None
        if w is None: r, w = await asyncio.open_connection("127.0.0.1", port)
        w.write(head + body)
        h = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), A.patience * S)
        status = int(h.split(b" ", 2)[1])
        if status == 200:
            tail = b""
            while True:
                limit = (A.patience * S - (now() - t0)) if ttft is None else (1e9 if A.ret_after_open else 60 * S)
                d = await asyncio.wait_for(r.read(65536), max(.01, limit))
                if not d: break
                tail = (tail + d)[-4096:]
                if ttft is None and b'"content":"' in tail:
                    ttft = now() - t0; srv = int(re.search(rb'"content":"(\d)', tail)[1])
                if b"[DONE]" in tail and tail.endswith(b"0\r\n\r\n"): ok = True; break
    except asyncio.CancelledError:  # cut off at the end of the run: record it as failed
        if w is not None: w.transport.abort()
    except (asyncio.TimeoutError, asyncio.IncompleteReadError, ConnectionError, OSError): pass
    tot = now() - t0
    if w is not None:
        if ok: pool.append((r, w))
        else: w.transport.abort()
    ideal = FIRST + n * TOK
    late = ok and (ttft > 1 * S or tot > 1.5 * ideal + 1 * S)
    out.append(dict(i=idx, t=round(t0, 3), n=n, st=status, ttft=ttft and round(ttft, 3), tot=round(tot, 3),
                    srv=srv, ok=ok, late=bool(late), sess=sess))


async def main():
    global T0
    mocks = [Mock(i, A.port + 1 + i) for i in range(4)]
    for m in mocks: await m.listen()
    env = dict(os.environ, RUST_LOG="info")
    env.pop("PROBE_RULE", None)
    if A.rule: env.update(PROBE_RULE=A.rule, PROBE_CAP_MS=str(A.cap_ms))
    cmd = [A.bin, "--host", "127.0.0.1", "--port", str(A.port), "--prometheus-port", str(A.port + 5),
           "--policy", A.policy, "--cb-failure-threshold", str(A.fail_thr), "--cb-success-threshold", str(A.thr),
           "--cb-timeout-duration-secs", str(A.open_s or round(3 * S)), "--cb-window-duration-secs", str(120 if A.ret_after_open else round(6 * S)),
           *([] if A.ret_after_open else ["--health-check-interval-secs", "3600"]), "--request-timeout-secs", str(A.req_timeout)]
    if A.no_retry: cmd.append("--disable-retries")
    cmd += ["--worker-urls"] + [f"http://127.0.0.1:{m.port}" for m in mocks]
    pr = await asyncio.create_subprocess_exec(*cmd, env=env, stdout=-1, stderr=asyncio.subprocess.STDOUT, limit=2**20)
    trans, raw, rule_seen = [], [], []

    async def logs():
        async for line in pr.stdout:
            if A.keep: raw.append(line.decode(errors="replace"))
            if b"probe rule:" in line: rule_seen.append(line.decode().split("probe rule:")[1].strip())
            m = re.search(rb"state transition: (\w+) -> (\w+)", line)
            if m: trans.append((round(now(), 3) if T0 else -1, m[1].decode(), m[2].decode()))
    lt = asyncio.ensure_future(logs())
    for _ in range(300):
        try:
            r, w = await asyncio.open_connection("127.0.0.1", A.port)
            w.write(b"GET /readiness HTTP/1.1\r\nHost: r\r\nConnection: close\r\n\r\n")
            if b" 200 " in (await r.read(200)): w.close(); break
            w.close()
        except OSError: pass
        await asyncio.sleep(.1)
    else:
        print(json.dumps(dict(error="router not ready", log=raw[-20:]))); pr.kill(); return
    rng = random.Random(A.seed * 7919 + round(A.load * 100))
    rate = A.load * 4 * A.slots / (FIRST + MEAN_TOK * TOK)
    arr, t = [], 0.
    while True:
        t += rng.expovariate(rate)
        if t > T_END: break
        arr.append((t, MEAN_TOK if A.fixed_len else rng.randint(12, 36), rng.randrange(A.sessions) if A.sessions else None))
    T0 = time.monotonic()
    lag = [0.]; share = []

    async def ticks():
        nxt = time.monotonic()
        while True:
            nxt += .05
            await asyncio.sleep(max(0, nxt - time.monotonic()))
            lag[0] = max(lag[0], time.monotonic() - nxt)
            share.append((round(now(), 2), [m.running for m in mocks], [sum(not f.done() for f in m.q) for m in mocks]))
            nxt = max(nxt, time.monotonic() - .05)

    async def fault():
        if A.mode == "none": return
        await asyncio.sleep(T_FAIL - now()); mocks[B].stop()
        if A.ret_after_open:
            while not any(x[2] == "open" for x in trans): await asyncio.sleep(.2)
            await asyncio.sleep(A.ret_after_open)
            mocks[B].back = True; await mocks[B].listen(); return
        await asyncio.sleep((T_HEAL if A.mode == "connect" else T_RET) - now())
        mocks[B].cold_left = 32; await mocks[B].listen()
        if A.mode in ("break", "breakload", "hang"): await asyncio.sleep(T_HEAL - now())
    tk, ft = asyncio.ensure_future(ticks()), asyncio.ensure_future(fault())
    out, tasks = [], []
    for i, (t, n, sess) in enumerate(arr):
        d = t - now()
        if d > 0: await asyncio.sleep(d)
        tasks.append(asyncio.ensure_future(one(A.port, n, sess, out, i)))
    if A.ret_after_open:  # do not wait for a stream that never ends
        _, left = await asyncio.wait(tasks, timeout=30 * S)
        for x in left: x.cancel()
        await asyncio.gather(*left, return_exceptions=True)
    else: await asyncio.gather(*tasks)
    tk.cancel(); await ft; pr.terminate(); await pr.wait(); lt.cancel()
    summarise(out, trans, share, mocks, lag[0], rule_seen, raw)


def summarise(out, trans, share, mocks, lag, rule_seen, raw):
    win = [o for o in out if o["t"] >= T_WIN]
    bad = lambda o: (not o["ok"]) or o["late"]
    ho = next((t for t, _, s in trans if s in ("half_open", "HalfOpen")), None)
    closed = [t for t, _, s in trans if s in ("closed", "Closed")]
    t_close = closed[-1] - ho if closed and ho is not None and trans[-1][2].lower() == "closed" else None
    bins = collections.defaultdict(list)
    for o in win: bins[int((o["t"] - T_WIN) / S)].append(bad(o))
    worst = [b for b, v in bins.items() if sum(v) > .1 * len(v)]
    t_norm = None if ho is None else (T_WIN + (max(worst) + 1) * S - ho if worst else 0)
    # first time B holds at least 80% of the mean of the others' streams for 1 s
    fair, since = None, None
    for t, r, _ in share if ho is not None else []:
        if t < ho: continue
        if r[B] < .8 * (sum(r) - r[B]) / 3: since = None
        elif since is None: since = t
        elif t - since >= 1 * S: fair = round(since - ho, 2); break
    print(json.dumps(dict(
        rule=A.rule or os.path.basename(A.bin), bin_md5=hashlib.md5(open(A.bin, "rb").read()).hexdigest(), cmd=sys.argv[1:], bin=os.path.basename(A.bin), mode=A.mode, load=A.load, seed=A.seed, thr=A.thr, cap=A.cap_ms,
        brk=A.break_tokens, scale=S, policy=A.policy, route=A.route, retry=not A.no_retry, rule_seen=rule_seen[:1],
        n=len(win), failed=sum(not o["ok"] for o in win), late=sum(o["late"] for o in win), bad=sum(map(bad, win)),
        late_ttft=sum(o["ok"] and o["ttft"] > S for o in win), failed_status=sum(o["st"] not in (0, 200) for o in win),
        st503=sum(o["st"] == 503 for o in win), t_half=ho, t_close=t_close and round(t_close, 2),
        t_norm=t_norm is not None and round(t_norm, 1) if t_norm is not None else None, norm_censored=bool(worst) and max(worst) >= int((T_END - T_WIN) / S) - 1,
        t_fair=fair, wait_sum=round(sum((o["ttft"] or 0) for o in win), 1), trans=trans, lag_ms=round(lag * 1000, 1),
        b_served=len(mocks[B].log), **({"reqs": out, "share": share[::20], "raw": raw[-200:]} if A.keep else {}))))


asyncio.run(main())
