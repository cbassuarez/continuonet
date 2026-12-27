# R067 · The lower hand at a closing chord

[Play locally](http://127.0.0.1:8816/labs/continuonet/) · [Candidate](candidate.json) · [Problem](PLAN.md) · [Schedule test](hand/lower.json) · [Matched endings](hand/contrast.json)

On the written A♭–G, the G stays held when the bass moves on to C. The resolving C arrives on time. The free E♭ can follow it by a little over a third of a second. Listen to how that slight separation changes the final harmony.

## Hear it

The first pass is R066. The second is R067 with the same tempo, approach and left hand. Both passes use the original site instrument with all preceding notes sounding into the comparison. The same seed also plays in the local score. All seven examples come from ordinary Play.

| Comparison | Second pass | Full reading |
|---|---:|---|
| [After G major in C minor](../../local/round067/continuonet-r067-major.wav) | 6.54 s | [A♭ to G with B♮](http://127.0.0.1:8816/listen/source-r067-major) |
| [After G minor in C minor](../../local/round067/continuonet-r067-minor.wav) | 6.58 s | [A♭ to G with B♭](http://127.0.0.1:8816/listen/source-r067-minor) |
| [D minor on organ](../../local/round067/continuonet-r067-flourish.wav) | 7.81 s | [Ten returning attacks](http://127.0.0.1:8816/listen/source-r067-flourish) |
| [Upper neighbor on harpsichord](../../local/round067/continuonet-r067-grace.wav) | 6.95 s | [After G minor](http://127.0.0.1:8816/listen/source-r067-grace) |
| [Upper neighbor on organ](../../local/round067/continuonet-r067-organ.wav) | 6.28 s | [After G major](http://127.0.0.1:8816/listen/source-r067-organ) |
| [G minor in 6/8](../../local/round067/continuonet-r067-lilt.wav) | 6.55 s | [After D major](http://127.0.0.1:8816/listen/source-r067-lilt) |

The [unchanged control](http://127.0.0.1:8816/listen/source-r067-control) has a compact rolling gesture and a full spread at the finish. [Worker](worker.json) · [Recomputed without stored notes](fresh.json) · [Drawing and scheduling](route.json) · [Measured audio](audio.json)

## What changed

The ground solver had promised to sound the lower C octave at tick 17318. A new candidate contained 17325. During trial fingering the keyboard restored 17318 correctly and the grip checker then saw a mismatch. In the [test](hand/lower67.py), all 20 placements from 70 to 450 ms failed before the grip was given the committed lower part, and all passed afterward. The lower octave still sounds at 17318. The trial and actual keyboard now consult the same function inside the reader.

The first [attempt](hand/first/candidate.json) interfered with two successful phrases. The [first](hand/first/fresh.json) changed an earlier trill, the [second](hand/first/draw3.json) displaced a compact roll. When a closing decision affects a simultaneous proposal, the solver checks the approach against the same gesture without the ending. Where two complete plans fit, prefer the one whose original octave is already in place. These choices restored both performances byte for byte.

The [builder](build.py) keeps the R054 [ending model](../round054/close/README.md), the real onset data, the free movement law and the existing decision of when to request decoration. No training or recording inputs changed. None of the musical rules are in the UI. The same requested plan produced the same notes and fingering on the ordinary and directed calls.

## Checks and limits

* In 2,592 matched calls the player delivered 588 decorated endings, up from 548. The gains are 36 spreads, two flourishes and two neighbors. One neighbor was a fallback for a combined request. The retained-seventh spread cases rose from 70 to 106 of 121. All 605 rolls and ten links survived. All 40 changed calls match the entire earlier fingering, tempo, actual left hand, resolving attack and voicing. Seven inherited warnings and one further case on the new set were checked as [left-thumb handoffs](hand/handoff067.json).
* The separate [200 calls](hand/DRAW.md) use four scores and 50 new seeds, selected by proposed movement before running the players. The 88 delivered rolls were unchanged. The table counts delivered non-plain endings among 40 proposals per condition, including short fallbacks. It describes this particular matched test. It gives no general rule favoring one third. Both listening references stayed outside the experiment.
* The [400 regressions](regression.json) were identical. The [185 native and 220 site checks](accepted.json) passed. The [clock](clock067.json) and [416 links](routes.json) remain usable. Human preference and release acceptance remain open.

| Approach and arrival | R066 | R067 |
|---|---:|---:|
| 763 to G major | 8 | 14 |
| 763 to G minor | 19 | 27 |
| 63 to G major | 27 | 27 |
| 63 to G minor | 24 | 24 |

Only **three of the 40 proposed composite finishes** played the complete gesture. A held upper note can still block a requested shake or leave only two free fingers to break the last chord. This is a separate question from the scheduled bass.

## Replay

Use the existing [parent performances](../round066/README.md), the local site checkout and a separate interpreter for each reader. Start from the repository root.

~~~sh
D=pretrain/round067
L=local/round067
Y=.venv/bin/python
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
"$Y" -IB "$D/build.py"
P="$L/$(jq -r .source "$D/candidate.json")"
for v in 066 067; do
  "$Y" -IB "$D/hand/capture67.py" "$v"
  "$Y" -IB "$D/hand/draw67.py" "$v"
  "$Y" -IB "$D/auditions.py" "$v"
done
"$Y" -IB "$D/hand/check67.py"
"$Y" -IB "$D/hand/lower67.py"
"$Y" -IB "$D/hand/handoff67.py" 067
"$Y" -IB "$D/clock.py" 067
"$Y" -IB "$D/accepted.py"
"$Y" -IB "$D/regression.py"
node pretrain/round024/pack.mjs "$P"
node "$D/links.mjs" "$P"
"$Y" -B dev/check_server.py "$P"
"$Y" -B dev/serve.py --whole --port 8816 --player "$P" --takes "$L/links.json"
~~~

Keep the parent available on 8815. Use a separate terminal for these commands. Browser session identifiers and rendered PCM hashes can vary. Use the check flag for a new run.

~~~sh
D=pretrain/round067
node "$D/audio.mjs" 8816
node "$D/worker.mjs" 8816 "$D" 8815
node "$D/routes.mjs" 8816
node "$D/fresh.mjs" 8816
node pretrain/round054/route.mjs 8816 "$D"
.venv/bin/python -IB "$D/verify.py" --check
~~~
