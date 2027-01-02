"""Mock upstream: /bad answers 429 after 1.0 s, /good 200 after 1.0 s. GET /arrivals lists when /bad was hit."""

import asyncio
import time

from aiohttp import web

arrivals = {"bad": [], "good": []}


async def chat(request: web.Request) -> web.Response:
    which = request.match_info["which"]
    arrivals[which].append(time.time())
    await request.read()
    await asyncio.sleep(1.0)
    if which == "bad":
        error = {"error": {"message": "rate limited (mock)", "type": "rate_limit_error", "code": "429"}}
        return web.json_response(error, status=429)
    return web.json_response(
        {
            "id": "x",
            "object": "chat.completion",
            "created": 0,
            "model": "m",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": "ok"}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }
    )


async def listed(_: web.Request) -> web.Response:
    return web.json_response(arrivals)


async def reset(_: web.Request) -> web.Response:
    arrivals["bad"].clear()
    arrivals["good"].clear()
    return web.json_response({})


app = web.Application()
app.router.add_post("/{which}/v1/chat/completions", chat)
app.router.add_get("/arrivals", listed)
app.router.add_post("/reset", reset)
web.run_app(app, host="127.0.0.1", port=8898, print=None)
