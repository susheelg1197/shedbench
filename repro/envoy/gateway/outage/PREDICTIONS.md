# Does a pod outage on one route restart the limits of the others? (written Dec 30, 00:24, before the runs)
Gateway policy {}. Healthy route 100 ms, 100 requests/s, 10 s each. OLD = ea2762ca4, NEW = filter kept while a route has no ready endpoints. Two runs each.
1. first load: about 138 of 990 refused, both. 2. again: 0, both.
3. second route has no pods (it answers 503): OLD 2 to 15% refused on the healthy route, NEW 0. 4. pods back: OLD 2 to 15%, NEW 0. 5. again: 0.
listener_modified: OLD 2, NEW 0.
6. The connection is closed 50 to 70 s after the route is added (Envoy Gateway's drain time is 60 s), both versions. 7. Without a change it stays open 100 s.
