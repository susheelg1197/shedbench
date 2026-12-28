# Paper 1's trace test without the calls of about 30 seconds
Written 2026-12-28 10:26, before any of these runs.

Interfaces R (MS_15600/KLH0K5XWXZ) and S (MS_15600/KraG_YzyRm) contain 69 and 42 calls between 30.0 and 30.1 s, which look like timeouts. No other interface has a call above 2 s. The coefficient of variation falls from 6.65 to 3.19 (R) and from 7.08 to 2.88 (S) without them. Same simulator and seeds as ../papertrace; calls of 29.9 s or more are dropped and the rest is rescaled to a mean of 80 ms.

Known: with all calls, tolerance 1, 70% load, independent draws, the minimum-fed limiter rejects 7.2% (R) and 56.9% (S), the mean-fed one 56.1% and 32.4%.

- N1 (65%): the mean-fed limiter rejects less than 1% on both.
- N2 (75%): it rejects less than the minimum-fed one on both.
- N3 (80%): the minimum-fed limiter still rejects 3 to 13% on R and more than 50% on S.
- N4 (60%): replayed in trace order, the mean-fed limiter still rejects more than 1% on at least one.
- N5 (90%): at tolerance 1.5 the mean-fed limiter rejects nothing on either.

Consequence: if N1 holds, Paper 1's sentence "The mean is not safe either" must say that it rests on calls that look like timeouts. If it fails, the sentence stands and the paper can say that it does not depend on them.
