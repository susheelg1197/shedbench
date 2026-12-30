# Do open WebSockets block a route? (written Dec 29, 23:55, before the run)
Branch 71c19ca8a in kind. Python websockets server; 3 sockets open for 30 s, meanwhile 10 plain requests/s for 20 s on the same route, one at a time; then the sockets close and 10 s more.
| Route | While open | After closing |
|---|---|---|
| /ws, policy {} | 100% refused | under 5% |
| /wide, minRTT 500 / 50 | 0 | 0 |
Also: the sockets stay open the full 30 s (longer than the 15 s route timeout).
