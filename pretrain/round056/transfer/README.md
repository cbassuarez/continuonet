# Hearing and playing the written pulse

**Both revised R056 readers reconstructed all 924 complete written pulses.** R055 reconstructed all 1,116 consecutive quarter windows, including windows that cut across the printed grouping. Only 561 of 924 written pulses matched both start and upper attack pattern on R055. Corrected grouping makes a physical difference on these examples. With the corrected grid held fixed, changing the forecast weights changes eight complete 6/8 performances and two returning passages.

[Locked plan](PLAN.md) · [Panel](panel.json) · [Interval screen](frozen.json) · [R055](player-f064816d40a2.json) · [Grid only](player-bd71ac58396f.json) · [Trained](player-67eddc763680.json) · [Pairwise changes](effects.json) · [Initial screening](INITIAL.md) · [Motion audit](motions.json)

Ten original ground designs were screened against 250 earlier interval shapes. Each design has one seed on each instrument with the same written quarters and tempo for 3/4 and 6/8. The two short openings last ½ and 1½ quarters. The comparison includes 40 complete jobs plus eight cut leads and their eight returns. Three pinned archives each played every request. Neither repeated measurements on one design nor the two signatures are independent works.

| Native result | R055 | Grid only | Trained |
|---|---:|---:|---:|
| Correct complete pulses on whole jobs | 415/704 | 704/704 | 704/704 |
| Correct complete pulses on streamed jobs | 146/220 | 220/220 | 220/220 |
| Different upper attacks across 20 whole meter pairs | 1 | 13 | 13 |
| Different upper attacks across 8 stream pairs | 0 | 4 | 5 |
| Previously written seventh crossings verified | 32/32 | 32/32 | 32/32 |
| Both sides with ≥80 ms complete support on the crossing key | 28/32 | 28/32 | 28/32 |
| Current bind destinations realized on the correct rank | 110/110 | 116/116 | 115/115 |
| Mean whole-pair change in middle versus third occupancy | 0 | +.01250 | +.01193 |

For each complete bar, count whether at least one right-hand strike lies within 120 ticks either side of the midpoint. Subtract the mean of the same indicators at the two interior thirds. Average within a reading, then subtract 3/4 from 6/8 within each pair. The trained contrast was positive on five pairs, negative on two and zero on thirteen. The small difference from grid alone gives little evidence of greater metrical emphasis. All 13 changed whole meter pairs also changed later tempo values. There is no exact same-clock listening comparison among those changes.

## What changes and what survives

* R055 headers distinguish every signature pair. The actual hands and clocks are equal on 19 of 20 whole pairs and all eight stream pairs. All 28 forecast sequences agree. R056 changes the forecasts on all pairs. Against R055 both versions preserve all 20 complete 3/4 schedules exactly, including the new pulse resets on four short-start readings. Both change 12 of 20 complete 6/8 schedules. The trained version differs from grid alone at indices 5, 9, 11, 21, 23, 29, 31 and 39.
* Every current assignment, transfer, literal seventh and all 52 directed motions passed. In the trained complete readings, 11 original bind targets are no longer struck at their old ticks. New bind decisions all resolve. The written bass attacks and pitches are unchanged. Seven complete readings change lower releases and two delay the additional closing octave by one tick. Any change in clock can also move a fixed tick in elapsed time.
* **Case 9, slot 6, first A♭2–G2.** Full approach support with the G3 strike that actually crosses lasted 279.340 ms on R055. It fell to 28.939 ms on the initial grid and 28.133 ms trained. The revision extends C4 to tick 12844 on the grid and 12845 trained. The two values are now **80.4854 and 80.7675 ms**. Both pass the 80 ms diagnostic. The trained realization also sounds the complete A♭2 + G3, C4, F4 for 401.115 ms with an earlier G3. The crossing G3 returns at tick 12756 and stays down through the bass change at 12960. Case 15 was already below 80 ms and shifts from 37.745 to 37.520. Neither case loses the literal hold.
* The revised players preserve all 16 original directed motions immediately following a 763 arrival on their exact ranks and keys, including B4–C5 on case 9 at the final tonic. Its first statement boundary in the complete performance had no marked leading step in R055 and still has none. The revision changes the full performance only on case 9 versus each initial seal, with no attack or tempo change there.
* **New obligations when splitting.** Cases 8 through 11 change even on the two 3/4 streams. The prior leads never required C4. Both revised versions carry a new rank 1 resolution into the return. B3 ends at tick 14400 and C4 attacks at the return's first tick on that same rank, without a pause. All four subsequent performances differ from those with the old hand. On the exact R055 incoming hand, the two 3/4 returns reproduce R055 and the two 6/8 returns differ from it in both [grid](player-bd71ac58396f-matched.json) and [trained](player-67eddc763680-matched.json). The two revised versions pass identical hands to their own returns. They differ on returns 9 and 11. Preview notes were excluded from contact counts.

The panel was fresh for the [initial screening](INITIAL.md). Case 9 helped motivate the support repair. Treat the revised comparison as an exposed regression.

This is a physical and metrical transfer check. The limited original exercises do not establish a preferred performance, learned intention, or historical validity. A short opening challenges reset at the next written barline. Its accent is not interpreted here.

## Reproduction

The freeze script validates existing files. From the repository root run the following. Captures confirm the archive digest, each extracted file and the actual emitted contacts. Results use 960 ticks per quarter. Only private raw ledgers under local/round056/transfer are needed for the later comparisons.

```sh
d=pretrain/round056/transfer
p=local/round055/player-f064816d40a2
.venv/bin/python -IB "$d/freeze56.py"
.venv/bin/python -IB "$d/capture56.py" "$p" 95d31be01ff55228a41f21bf22d17be493f66c6fa055c0afc652a1912dc9f91e
.venv/bin/python -IB "$d/measure56.py" "$p"
for role in grid candidate; do
  meta=pretrain/round056/$role.json
  p=local/round056/$(jq -r .source "$meta")
  .venv/bin/python -IB "$d/capture56.py" "$p" "$(jq -r .after_sha256 "$meta")"
  .venv/bin/python -IB "$d/measure56.py" "$p"
done
.venv/bin/python -IB "$d/compare56.py"
for role in old grid candidate; do .venv/bin/python -IB "$d/bridge56.py" "$role"; done
# After obtaining both initial captures as described in INITIAL.md
.venv/bin/python -IB "$d/motions56.py"
```
