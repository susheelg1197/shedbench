# Three repeats and one new case (written Dec 30, 00:07, before the runs)
1. fast beside slow, OLD (one filter per policy): 15 to 35% refused in each repeat. 2. NEW (per route): 1 to 8% in each. 3. NEW below OLD in all three.
4. Adding a route with minRTT 500 / 50 on the Gateway policy: under 1% refused after the route is added (138 of 990 with {}), at 100 requests/s of 100 ms (about 10 in flight).
