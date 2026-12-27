# A seventh without changing the earlier hand

**All eight development misses and nine additional misses on four new lines were repairable with the entire performed prefix fixed.** The sealed R025 reader played all 96 new requests. Its 87 existing successes and all 13 controls remained identical. No previously committed attack, release, finger or exchange had to change.

I recommend allowing one conditional offer inside the experimental reader on this exact refusal. The benefit appeared on changed openings and changed registers at three previously difficult draws. All 32 requests with fresh seeds were already successful. This study cannot estimate rescue rates on unseen draws, general repertoire, or other styles.

## What had actually changed

[Plan](PLAN.md) · [Original R025 proposal trace](diagnosis.json) · [Development results and ablations](development.json)

All eight R025 outputs matched the previous stress MIDI digests. Each of the five internal proposals for each reading hit “Changed earlier attack.” The first proposal in every reading had the **same earlier attack times and pitches**. R025 also compares earlier releases through the cut. Three different constraints accounted for these failures.

| Original exercise and draw | Exact issue in the first retained proposal | Required remedy, verified by removing it |
|---|---|---|
| B minor `fall`, 35239, two organ readings | A preceding G released at tick 7568 instead of 7605. The little finger was still needed for the top E. | Move two free support onsets forward in time by 29 ticks in the new proposal. Leave the held F-sharp on its scheduled downbeat. |
| C minor `offbeat`, 37482, two organ readings | A D ended at 1841 instead of 1840, several beats before the approach. | Replay the already accepted earlier release through the native order channel. |
| C minor `offbeat`, 25636, four readings | A G ended at 479 instead of 478. A separate F began at 7440 and would now last to 9600. | Replay the prior order and preserve the F's exact full release at 8628 or 8629. Both are necessary. |

In the last row the carried F is an optional support. It remains down for almost half the approach. Losing this earlier release would pass a check that clips earlier notes at the boundary. The full assignment comparison rejects it. The adversarial tests also rejected modified ends or one-tick changes to silent exchanges. They verified restoration of the original hooks on interruption.

### Why 29 ticks?

The moving finger has five white-key widths to travel. The existing hand model requires 74 ms. The first retained proposal placed E at tick 7697. From the actual prior release at 7605, an attack at 7725 would give 73.506 ms, while 7726 gives 74.211 ms. The player moves the two free supports together by 20.459 ms before the keybed commits them. This preserves their order and the compact 60 ms group. Both remain down long enough to speak. The newly held F-sharp begins at 7680, crosses the bass arrival at 9600 and ends at 11491.

The calculation uses the committed hand, the present tempo and the current proposed grip. It enumerates ordered finger choices, checking overlap, same-finger reuse, crossings, onset spacing and key reset. The inherited whole-score verifier makes the final decision. An independent check in [evaluate26.py](evaluate26.py) exhausted all 60 distinct finger assignments at delays 0 through 29 for each development quality. Exactly two assignments worked at 29 and none sooner. This is the minimum **uniform delay of these free supports with the fixed onset and proposed contact lengths**. Other gestures remain possible. The keybed's distance limits are editorial physical assumptions.

The shift is relative to the rejected retained proposal. The original accepted, uncorrected performance also put E at 7726. The musical change includes removal of an interior figure and a genuine common tone across the bass change. A matched pair from the new `below` exercise is available locally as [original](../../../local/round026/binds/edc2fe85f91a252b9fdda6ffe6a2220daa8b5562e0da9fdf9a67541783791d0a.mid) and [proposal](../../../local/round026/binds/40155ea84e12ed75d016ba129b7605afaf743927a6770aaf3e250687465b0a36.mid). At 5.942 s the original attacks F-sharp again. The proposal holds that key from 4.609 through 7.283 s. This comparison supplies no listening judgment.

## Frozen follow-up

[Design and stop rule](PANEL.md) · [Frozen requests and hashes](frozen.json) · [New results](new.json) · [Controls](controls.json) · [MIDI readback](readback.json)

The 16 new original contours differ from each other and the 24 previous stress contours under transposition. Deliberately related openings and preparations remain. Each line has V and v over the same fifth bass, two known draws relevant to its family and one arithmetic fresh draw. All used Diruta, 106 quarter beats per minute and microtiming.

| New score family | Requests | R025 misses | Repaired |
|---|---:|---:|---:|
| Opening change | 24 | 3 | 3 |
| Support change | 24 | 0 | 0 |
| Register change | 24 | 6 | 6 |
| Other keys and triple meter | 24 | 0 | 0 |

The nine new changes cover five score and seed combinations. The new `below` readings at 35239 used a compact delay in both qualities. The `inversion` minor arrival at 25636 replayed an earlier release plus a crossing support's end. Both qualities of `low_answer` at 25636 and `above` at 25636 and 37482 replayed earlier orders. These are observed mechanisms in the new panel. Separate removal tests ran only in development.

The 17 corrected readings preserved 497 complete earlier or left-hand contacts, including four silent transfers. The native performer feedback before the target agreed throughout. Actual MIDI held a common pitch, arrived on the written bass, sounded the given third and passed the native physical and counterpoint checks. All 100 untouched new or control readings returned the baseline by identity and matched its MIDI. Controls included four prior R025 anticipations, two R024 repairs, short 3.12 and an interior case. The unrelated plain sixth control retained its prior doubled departing bass diagnostic. No additional proposal or seed was used on a refusal.

## Integration boundary

[binds26.py](binds26.py) is a portable proposal function. Within the existing lock, directly after `anticipate25.plan`, call `p = binds26.plan(p, packet, respond)` in the same default anticipation branch. No change to the archive or shared reader was made. An optional `report=[]` argument receives the decision only on an eligible attempt. The function checks for cadence mode, a failed terminal retained seventh, the exact refusal “Changed earlier attack” and the matching baseline digest. It calls the native retained solver once. Release caps never override stricter orders. It protects incoming resolutions, ties, handoffs and bound notes and leaves ornament onsets alone. All schedule changes occur before the current segment's feedback. Its stricter checks add full action and earlier heard-voice equality to the R025 constraints. Any failed offer returns the original object.

The integration test ran inside a private call of the native Python reader. Other optional interventions, packaged WebAssembly and the UI require their own tests. This is a constrained planning decision. No learning parameters, listening evaluations or deployment settings changed. See the [source credits](../../../player/SOURCES.md) and [license](../../../player/ACoRD-LICENSE.txt).

## Local reproduction

The scripts check the sealed R025 manifest, the original panel and outcome hashes, and the new freeze. The new freeze digest is `3315fbccb35cec9f36fd30778c29e102c11fe163a21c47b7e9570b2775c317b1`. Raw generated MIDI stays in ignored storage. To recheck existing local pairs without generating any new performances, run only the last command after setting the environment.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round026/binds
mkdir -p local/round026/binds
.venv/bin/python -IB "$D/trace26.py"
.venv/bin/python -IB "$D/panel26.py"
.venv/bin/python -IB "$D/evaluate26.py" development
.venv/bin/python -IB "$D/evaluate26.py" controls
.venv/bin/python -IB "$D/evaluate26.py" new
.venv/bin/python -IB "$D/readback.py"
```
