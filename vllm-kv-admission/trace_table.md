| Trace, arrivals, cap | default: recomputed %, tokens/step (range) | wm0.02: recomputed %, tokens/step (range) | wm0.05: recomputed %, tokens/step (range) | full: recomputed %, tokens/step (range) | frac0.25: recomputed %, tokens/step (range) |
|---|---|---|---|---|---|
| code, burst, 1000 | 1.0, +0.0 (+0..+0) | 0.0, -1.5 (-2..-1) | 0.0, -3.8 (-5..-2) | 0.0, -20.1 (-22..-17) | 0.0, -5.4 (-7..-4) |
| code, burst, 4096 | 1.0, +0.0 (+0..+0) | 0.0, -1.5 (-2..-0) | 0.0, -3.7 (-5..-2) | 0.0, -54.4 (-58..-48) | 0.0, -20.2 (-23..-17) |
| code, burst, exact | 1.0, +0.0 (+0..+0) | 0.0, -1.5 (-2..-0) | 0.0, -3.7 (-5..-2) | 0.0, -2.1 (-3..-1) | 0.2, -0.1 (-0..-0) |
| code, trace, 1000 | 1.1, +0.0 (+0..+0) | 0.0, -1.1 (-2..-0) | 0.0, -2.5 (-4..-1) | 0.0, -15.6 (-17..-11) | 0.0, -3.6 (-5..-1) |
| code, trace, 4096 | 1.1, +0.0 (+0..+0) | 0.0, -1.1 (-2..-0) | 0.0, -2.5 (-4..-1) | 0.0, -50.0 (-57..-40) | 0.0, -15.9 (-18..-10) |
| code, trace, exact | 1.1, +0.0 (+0..+0) | 0.0, -1.1 (-2..-0) | 0.0, -2.5 (-4..-1) | 0.0, -1.4 (-2..-0) | 0.3, -0.1 (-0..+0) |
| conv, burst, 1000 | 16.9, +0.0 (+0..+0) | 1.7, -1.3 (-2..-1) | 0.1, -4.0 (-4..-4) | 0.0, -39.9 (-41..-38) | 0.0, -7.6 (-8..-7) |
| conv, burst, 4096 | 16.9, +0.0 (+0..+0) | 1.7, -1.3 (-2..-1) | 0.1, -4.0 (-4..-4) | 0.0, -76.7 (-77..-76) | 0.0, -40.4 (-41..-39) |
| conv, burst, exact | 16.9, +0.0 (+0..+0) | 1.7, -1.3 (-2..-1) | 0.1, -4.0 (-4..-4) | 0.0, -11.9 (-13..-11) | 4.2, -0.6 (-1..-0) |
| conv, trace, 1000 | 15.2, +0.0 (+0..+0) | 1.0, -1.0 (-1..-1) | 0.0, -3.3 (-4..-2) | 0.0, -37.7 (-39..-35) | 0.0, -6.0 (-7..-4) |
| conv, trace, 4096 | 15.2, +0.0 (+0..+0) | 1.0, -1.0 (-1..-1) | 0.0, -3.3 (-4..-2) | 0.0, -75.7 (-77..-74) | 0.0, -38.3 (-40..-36) |
| conv, trace, exact | 15.2, +0.0 (+0..+0) | 1.0, -1.0 (-1..-1) | 0.0, -3.3 (-4..-2) | 0.0, -10.3 (-12..-8) | 4.0, -0.4 (-1..-0) |

('code', 'burst', '1000') default wait 435 preempt 4 free 5.9 | full wait 661 free 35 order ['default', 'wm0.02', 'wm0.05', 'frac0.25', 'full']
('code', 'burst', '4096') default wait 435 preempt 4 free 5.9 | full wait 1458 free 69 order ['default', 'wm0.02', 'wm0.05', 'frac0.25', 'full']
('code', 'burst', 'exact') default wait 435 preempt 4 free 5.9 | full wait 454 free 9 order ['default', 'frac0.25', 'wm0.02', 'full', 'wm0.05']
('code', 'trace', '1000') default wait 127 preempt 5 free 5.9 | full wait 299 free 35 order ['default', 'wm0.02', 'wm0.05', 'frac0.25', 'full']
('code', 'trace', '4096') default wait 127 preempt 5 free 5.9 | full wait 1048 free 69 order ['default', 'wm0.02', 'wm0.05', 'frac0.25', 'full']
('code', 'trace', 'exact') default wait 127 preempt 5 free 5.9 | full wait 139 free 9 order ['default', 'frac0.25', 'wm0.02', 'full', 'wm0.05']
('conv', 'burst', '1000') default wait 2054 preempt 108 free 2.8 | full wait 3676 free 43 order ['default', 'wm0.02', 'wm0.05', 'frac0.25', 'full']
('conv', 'burst', '4096') default wait 2054 preempt 108 free 2.8 | full wait 10052 free 79 order ['default', 'wm0.02', 'wm0.05', 'frac0.25', 'full']
('conv', 'burst', 'exact') default wait 2054 preempt 108 free 2.8 | full wait 2395 free 15 order ['default', 'frac0.25', 'wm0.02', 'wm0.05', 'full']
('conv', 'trace', '1000') default wait 272 preempt 97 free 2.9 | full wait 1761 free 43 order ['default', 'wm0.02', 'wm0.05', 'frac0.25', 'full']
('conv', 'trace', '4096') default wait 272 preempt 97 free 2.9 | full wait 8093 free 79 order ['default', 'wm0.02', 'wm0.05', 'frac0.25', 'full']
('conv', 'trace', 'exact') default wait 272 preempt 97 free 2.9 | full wait 549 free 15 order ['default', 'frac0.25', 'wm0.02', 'wm0.05', 'full']
default recompute by window {('code', 'burst', 'exact'): [0.2, 1.6, 0.6, 0.8, 1.6], ('code', 'trace', 'exact'): [0.3, 0.7, 2.2, 0.3, 2.0], ('conv', 'burst', 'exact'): [13.5, 21.4, 17.6, 17.3, 14.6], ('conv', 'trace', 'exact'): [15.0, 16.2, 15.8, 16.5, 12.4]}
