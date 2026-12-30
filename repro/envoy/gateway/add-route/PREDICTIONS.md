# Does adding a route restart the limits of the others? (written Dec 29, 23:38, before the run)
NEW version, Gateway policy {}. Route fast, 100 ms, 100 requests/s, 10 s each, all inside one 60 s interval.
1. first load: 2 to 15% refused (first measurement). 2. again at once: 0 refused. 3. after adding a route with the filter: 2 to 15% refused again (limits restart). 4. again: 0. 5. after adding a redirect route (no filter): 0.
