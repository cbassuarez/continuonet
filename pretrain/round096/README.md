# R096 · Keep the turn connected

A change to the release of one short principal can affect the next harmony through the ordinary history model. In the [inner-voice comparison](../../local/round095/continuonet-r095-inner.wav) the last chord begins only 0.8 ms later and lets go 87.6 ms sooner. Earlier notes and the final release can have different answers. The note lengths still agree in ticks.

The [same 164 returns](releases.json) include 129 that overlap the neighbor and only three that leave at least 50 ms between keys. Seventy-seven have two or more other pitches sounding at the neighbor. Their 95th percentile of separation is 21.25 ms. None has the exact two independent supports examined here. These are written-to-recorded matches filtered for adjacent pairs. They cannot identify a preferred finger, an ornament sign or the best articulation for a specific chord.

[Test of three possible releases](probe.json) · [Plan](PLAN.md)

| Seed | Actual R095 gap | Slight lift | Keep the original note short under support |
|---|---:|---:|---:|
| 926939 | 16.9 ms | 21.3 ms | 92.7 ms |
| 927603 | 16.8 ms | 21.4 ms | 79.1 ms |
| 928572 | 16.9 ms | 21.0 ms | 119.8 ms |

Only the long separation recovered the earlier ending in 927603. It changed additional fingering in 928572. The simpler connected reading remains in R095. No new estimator, threshold or alternate release path is in the player. Without a trial change there is no separate archive for the longer or inherited checks. R095 covers both.

~~~sh
.venv/bin/python -IB pretrain/round096/rests96.py
.venv/bin/python -IB pretrain/round096/probe96.py
~~~
