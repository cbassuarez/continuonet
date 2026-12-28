# R169 · An answer at the same point in the preceding bar

[Plan](PLAN.md) · [Comparison](DESIGN.md) · [Decision on playback](ADMISSIONS.md) · [Held test](LOCK.md) · [Code](bar169.py) · [Two learned weights](bar169.json)

An upper key can speak again after the bass and other fingers have come to rest. The preceding pulse already influences that choice through R118. I tested whether hearing the same place one bar ago adds information. It did in the triple dance scores. The update in 6/8 was worse than retaining the old forecast, so the player leaves that meter alone.

## Score study

I used the same [public domain movements](../round056/dance/editions.json), cuts, part choices and rhythm and contact definitions as [R118](../round118/README.md). [The extractor](observe169.py) checks all source hashes and reproduces each R118 aggregate before extending its anonymous counts. Each example requires two neighboring complete bars within the same section. Training omits the test composer's movements in 3/4. The seven compound keyboard and proxy movements are all Bach, so these tests omit one whole piece. A further inner holdout supplies forecasts for fitting the adjustment. Within each meter I average works within composer, then composers within title group, then the two groups equally. Neither title enters the forecast.

For each class, multiply the probability of the class heard at the same place one complete bar earlier by exp(b) and renormalize. [The fit](fit169.py) estimates a shared coefficient across meters for contact and another for rhythm. The shipped values would be 1.598221 and 1.3572 in natural log units. The shuffled control permutes the earlier outcomes within their exact pulse positions and works. Lower losses are better.

| Meter and task | Previous pulse | With preceding bar | Shuffled bar | Brier before → after |
|---|---:|---:|---:|---:|
| 3/4 contact | 1.081 | 0.812 | 1.069 | .559 → .390 |
| 3/4 rhythm | 1.410 | 1.031 | 1.319 | .693 → .480 |
| 6/8 contact | .376 | .395 | .433 | .162 → .161 |
| 6/8 rhythm | .911 | 1.034 | .993 | .389 → .430 |

The keyboard chaconne and passacaille groups each benefited on both tasks. The [full report](study.json) includes movement-level exceptions. On seven additional 3/4 first parts the rhythm loss fell from 1.239 to 1.010. In [other keyboard repertory](cross.json) it fell from 1.423 to 1.103 on four works and worsened from 1.148 to 1.202 on two works in R098's composer panel. These are exposed historical checks with related editions and definitions, so I kept the proposal local to the two triple dances. This evidence measures pulse prediction and cannot establish a listener preference.

## What actually changes

One direct score adjustment altered eight of 48 development readings and lost six contacts. It also changed later bass notes or timing. I withdrew it. R169D checks a left-hand and right-hand solution first, retains the originally chosen keys and tests only a supported answer already available under R119. A dyad, one key or a pair of returning keys stays under the ordinary hand gates. The earlier bar must be complete inside the present statement. A pickup alone supplies no prior. A repeated figure can still be silent. The question never changes a free roll's speed, a trill's subdivision or the internal timing of a written inégal pair.

[Native comparison](native.json) on R165. The first six new exercises were development material. The later six were registered before running. Each group contains 144 readings over the same six grounds, with matched dance names, schools, tempo and amount variants. The rows within one ground share material.

| Inputs | Change to issued readings | Additional contacts | Net contact matches by pulse | Net rhythm matches by pulse |
|---|---:|---:|---:|---:|
| Development | 9 / 144 | 4 | +7 | +3 |
| Development with rotated history | 5 / 144 | 1 | −1 | −2 |
| Fresh | 1 / 144 | 0 | +2 | +2 |
| Fresh with rotated history | 6 / 144 | 0 | −7 | −2 |

The two rightmost columns count changes in exact class agreement with the original preceding bar, including pulses with no attacks. They are diagnostic counts and do not measure musical quality. The native phase control rotates each three-pulse history before offering it, leaving the observed history intact for measurement. Removing the adjustment restores every ordinary MIDI hash. A real effect survived the stricter test, but it is rare, especially in the fresh group. Six grounds are too few for a rate estimate. Circumstances in which the current answer is already appropriate, there is no free finger, or the hand would disturb another contact remain ordinary readings.

## Checks against later readers

The R167 ordinary and proposed records match R165 for all 144 fresh requests in each arm. [Forty-two direct controls and eighteen streamed parts](controls-167-proof.json) include an organ, omitted gestures, zero amount, straight timing, 3/2 and 6/8 at equal quarter rates and equal main-pulse rates. All direct controls were unchanged. The first passacaille beginning with a pickup changed one response. Its next two passes matched. A separate [same-keys test](PHASE.md) gave no additional changed performances on the 144 development readings and stays outside the reader.

[Diagnostic reconstruction](diagnose169.py) separately verified six R165 Play hashes from the exposed chaconne. The first reading delivered three unequal pairs and the sixth five. The other four had no confirmed unequal pairs. The six-bar wave was identical under the two timing settings. All of this is outside fitting and selection.

## Listen locally

These are selected original exercises, each played first by R167 and again at 5.00 s by the shared R172 reader. Both use the site's recorded harpsichord, key returns and measured first room. The [offline renderer](secondary/hear169.py) omits the browser's extra hall and compressor. Each pair shares one level adjustment. For all four, the earlier hash also equals the R172 hash with the R169 option withdrawn.

* [B-flat chaconne](../../local/round169/secondary/Bb-11-chaconne-earlier-then-R172.wav) changes which key replies first at 2.11 s and 7.11 s. The gap between replies falls from 529 to 265 ms.
* [C minor passacaille](../../local/round169/secondary/Cm-0-passacaille-earlier-then-R172.wav) lets G4 join the earlier of two E-flat attacks. The dyad moves 313 ms earlier. Compare 2.43 s and 7.43 s.
* [C passacaille](../../local/round169/secondary/C-0-passacaille-earlier-then-R172.wav) adds one upper return and moves the other.
* [G passacaille](../../local/round169/secondary/G-9-passacaille-earlier-then-R172.wav) advances a single G5 renewal by 291 ms.

## Shared hook

Insert these lines inside R119's `play` immediately before its feasibility loop over sorted `best`.

```python
    from r169 import bar169
    best=bar169.propose(p,i,options,count,hist,j,w,sig,stay,f,before,best)
```

Use the one shared [R170 dispatch](../round170/dispatch170.py) at a solved hand after the normal R127 retry has declined, passing `(bar169, couple170)` in order. R169 supplies `targets`, `install` and `preserves`. It requires the actual pulse classes, subsequent releases, untouched key movements, finger assignments at both edges, later hand, previous tempo and bass all to agree with the proposal. Any refused rehearsal leaves the original available. The only runtime files here are `bar169.py` and `bar169.json`. The study has no server or UI. The isolated test harness never writes to a sealed player.

## Reproduction

Run in this order with the repository interpreter, isolation and a single numerical thread. The score extraction needs the locally available public domain archive. The other stages use the hashes in the repository and the previous checkpoint holdings.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
d=pretrain/round169
.venv/bin/python -IB "$d"/observe169.py
.venv/bin/python -IB "$d"/fit169.py
.venv/bin/python -IB "$d"/cross169.py
.venv/bin/python -IB "$d"/panel169.py develop control trial full admit
.venv/bin/python -IB "$d"/panel169.py range control proof proof-rotate proof-withdraw
.venv/bin/python -IB "$d"/panel169.py reserve control proof proof-rotate proof-withdraw
.venv/bin/python -IB "$d"/panel169.py pin-reserve control proof
.venv/bin/python -IB "$d"/evidence169.py range reserve pin-reserve
.venv/bin/python -IB "$d"/controls169.py 167 proof
.venv/bin/python -IB "$d"/secondary/listen169.py 167
.venv/bin/python -IB "$d"/secondary/listen169.py 172
.venv/bin/python -IB "$d"/secondary/hear169.py
```
