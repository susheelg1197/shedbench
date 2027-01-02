"""Open-loop load on the proxy (RATE req/s for DURATION s), then requests to "bad" per readmission from the mock."""

import asyncio
import collections
import os
import sys

import httpx

RATE = float(os.environ.get("RATE", 20))
DURATION = float(os.environ.get("DURATION", 30))
GAP = 2.5
PROXY = "http://127.0.0.1:4000"
HEADERS = {"Authorization": f"Bearer {os.environ['LITELLM_MASTER_KEY']}"}


async def main(label: str) -> None:
    statuses: collections.Counter[int] = collections.Counter()
    async with httpx.AsyncClient(timeout=60, limits=httpx.Limits(max_connections=None)) as client:
        await client.post("http://127.0.0.1:8898/reset")

        async def one() -> None:
            body = {"model": "g", "messages": [{"role": "user", "content": "hi"}]}
            response = await client.post(f"{PROXY}/v1/chat/completions", headers=HEADERS, json=body)
            statuses[response.status_code] += 1

        loop = asyncio.get_running_loop()
        started = loop.time()
        tasks = []
        for i in range(int(RATE * DURATION)):
            await asyncio.sleep(max(0.0, started + i / RATE - loop.time()))
            tasks.append(asyncio.create_task(one()))
        await asyncio.gather(*tasks)
        arrivals = (await client.get("http://127.0.0.1:8898/arrivals")).json()
    first = min(arrivals["bad"] + arrivals["good"])
    windows: list[list[float]] = []
    for t in sorted(t - first for t in arrivals["bad"]):
        if windows and t - windows[-1][-1] <= GAP:
            windows[-1].append(t)
        else:
            windows.append([t])
    print(f"leg={label} workers=2 rate={RATE}/s duration={DURATION}s statuses={dict(statuses)}")
    print(f"arrivals: bad={len(arrivals['bad'])} good={len(arrivals['good'])}")
    for k, window in enumerate(windows):
        name = "initial" if k == 0 else f"readmission {k}"
        print(f"  {name}: t={window[0]:.2f}-{window[-1]:.2f}s requests_to_bad={len(window)}")
    per = [len(window) for window in windows[1:]]
    print(f"readmissions={len(per)} per_readmission={per} mean={sum(per) / max(len(per), 1):.1f} max={max(per, default=0)}")


asyncio.run(main(sys.argv[1]))
