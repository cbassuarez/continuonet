# Free timing in the ordinary player

The final R059 reader kept both spontaneous rolling passages. All 94 rolls delivered by both seals were faster and had more attacks. The median gap across roll strikes fell from **130.3 to 87.2 ms**. The median interior gap of a closing shake fell from **118.7 to 84.8 ms**. These come from verified emitted notes and their own tempo events.

[Plan](PLAN.md) · [R058](player-19c3d6059941.json) · [R059](player-eb77261b36e2.json) · [Matched deliveries and site takes](pairs.json)

Each seal played the same 24 single-pass requests from [R054](../../round054/trials/panel.json) in each of ten conditions. These are 12 familiar lines on two keyboards. No timing overrides, new seeds or changed scores.

| Delivery | R058 | R059 | Lost on the new seal |
|---|---:|---:|---|
| Ordinary roll | 2 | 2 | — |
| Ordinary ending | 8 | 8 | — |
| Requested wave | 21 | 22 | — |
| Circle | 22 | 22 | — |
| Fan | 20 | 22 | — |
| Arc | 20 | 22 | — |
| Wave with neighbor across bass change | 4 | 14 | — |
| Wave with repeated key across bass change | 7 | 12 | 20, 21 |
| Flourish | 9 | 8 | 20 |
| Combined wave and shake | 5 | 5 | — |

Ordinary endings and rolls can coexist. The remaining control requests specify a plain ending. Of 240 calls, 135 delivered gestures, 66 declined and matched the current plain MIDI and fingers, 15 ordinary readings had no proposal, and 24 were plain controls. The two lost bridge requests returned an incomplete-roll refusal. The lost flourish would have changed earlier fingers.

## What changed in performance

* **Automatic circle, index 8.** The three bars now contain 27, 34 and 32 attacks, up from 24 per bar. The median gap fell from 115.7 to 87.1 ms. The repeated key lifted for 68.6 ms across the first change. The ending remained a spread.
* **Automatic wave, index 22.** The three bars changed from 18 attacks each to 28, 25 and 25. The median gap went from 133.9 to 88.9 ms. The flourish still returns to the principal and leaves 2.07 seconds of complete closing grip.
* All 118 changes of grip in the 116 new rolls put the first incoming upper attack after the bass. Median delay was 13.1 ms, with 110.8 ms between the last and next attack. Every one of 234 rolling grips exceeded 5 ms variation within either its odd or its even gaps, versus 23 of 194 before. Even the closest old paired grid of four, six or eight attacks per quarter missed by a median 22.6 ms per grip, taking the average distance to the closest grid point. Variation alone cannot establish independence from tempo.
* All 16 matched closing shakes got faster. The interior median excludes the first and last intervals of each alternating upper-note suffix. Combined endings alone still had a 106.1 ms interior median. Every final grip rang for at least 977 ms after the last reported gesture attack.

## Limits and verification

All 240 final schedules passed key and substitution checks. The 17,124 contacts matched MIDI, actions, finger assignments and performance records. All 240 directed motions and 246 new bind destinations sounded. No written bass attack, registration, seventh or capped support was lost versus the corresponding R058 or current plain reading. Full support requires all three actual upper keys together with the bass during the particular held seventh. On 20 of 60 crossings, indices 14 and 20 in every condition, approach support was already zero in R058 and stayed zero. All 60 arrivals had full support. The panel tests major arrivals only.

Earlier bind targets are choices in an uncommitted reading. Against the new plain controls, 70 such target pitches no longer attack at their old tick, all within the new roll or at the immediately following bass. Against R058, 40 prior targets changed, 26 outside that window. Across seals, 11 of 24 plain readings changed MIDI. Earlier playing and the lower hand can change in a new full solve. Closing gestures alone preserved prior fingers, lower contacts and tempo against their current plain control.

The [initial build](player-321f4037e4e6.json) lost the spontaneous circle despite keeping its spread. [Inspection](inspect59.py) found just 26.14 ms between key 77 lifting and returning at tick 7705. The [revised build](player-40e4ca59fca4.json) released the penultimate note earlier and restored the circle. The last seal changes the separate short brush. Site comparison uses the two automatic source takes exported by [auditions.py](../auditions.py), checking identical MIDI and all pitches, starts and releases within a nanosecond of the decoded clock. This checks data handed to playback. It does not test audio or listener preference.

## Reproduce

From the repository root with both sealed players unpacked. Run the site's take exporter first for the optional final comparison, or omit `--takes`. Intermediate builds are diagnostic only.

~~~sh
D=pretrain/round059/long
K=player-eb77261b36e2
.venv/bin/python -IB "$D/long59.py"
.venv/bin/python -IB "$D/long59.py" "local/round059/$K" 165370a8911a3060c3e9a500154317c185edb877d565ed173841fb3798d4f515
.venv/bin/python -IB "$D/audit.py"
.venv/bin/python -IB "$D/audit.py" "$K"
.venv/bin/python -IB "$D/pairs.py" "$K" --takes
~~~
