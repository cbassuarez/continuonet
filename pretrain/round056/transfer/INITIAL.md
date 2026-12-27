# Initial screening of the printed pulse

**Both R056 readers reconstructed all 924 complete written pulses.** R055 reconstructed all 1,116 consecutive quarter windows, including windows that cut across the printed grouping. Only 561 of 924 written pulses matched both start and upper attack pattern on R055. Corrected grouping makes a physical difference on these examples. With the corrected grid held fixed, changing the forecast weights changes eight complete 6/8 performances and two returning passages.

[Locked plan](PLAN.md) · [Panel](panel.json) · [Interval screen](frozen.json) · [R055](player-f064816d40a2.json) · [Grid only](player-a2bf3572cc37.json) · [Trained](player-a27a83794f08.json) · [Pairwise changes](initial-effects.json)

Ten original ground designs were screened against 250 earlier interval shapes. Each design has one seed on each instrument with the same written quarters and tempo for 3/4 and 6/8. The two short openings last ½ and 1½ quarters. The comparison includes 40 complete jobs plus eight cut leads and their eight returns. Three pinned archives each played every request. Neither repeated measurements on one design nor the two signatures are independent works.

| Native result | R055 | Grid only | Trained |
|---|---:|---:|---:|
| Correct complete pulses on whole jobs | 415/704 | 704/704 | 704/704 |
| Correct complete pulses on streamed jobs | 146/220 | 220/220 | 220/220 |
| Different upper attacks across 20 whole meter pairs | 1 | 13 | 13 |
| Different upper attacks across 8 stream pairs | 0 | 5 | 5 |
| Previously written seventh crossings verified | 32/32 | 32/32 | 32/32 |
| Both sides with ≥80 ms complete support on the crossing key | 28/32 | 26/32 | 27/32 |
| Current bind destinations realized on the correct rank | 110/110 | 115/115 | 115/115 |
| Mean whole-pair change in middle versus third occupancy | 0 | +.01250 | +.01193 |

For each complete bar, count whether at least one right-hand strike lies within 120 ticks either side of the midpoint. Subtract the mean of the same indicators at the two interior thirds. Average within a reading, then subtract 3/4 from 6/8 within each pair. The trained contrast was positive on five pairs, negative on two and zero on thirteen. The small difference from grid alone gives little evidence of greater metrical emphasis. All 13 changed whole meter pairs also changed later tempo values. There is no exact same-clock listening comparison among those changes.

## What changes and what survives

* R055 headers distinguish every signature pair. The actual hands and clocks are equal on 19 of 20 whole pairs and all eight stream pairs. All 28 forecast sequences agree. R056 changes the forecasts on all pairs. Against R055 both versions preserve all 20 complete 3/4 schedules exactly, including the new pulse resets on four short-start readings. Both change 12 of 20 complete 6/8 schedules. The trained version differs from grid alone at indices 5, 9, 11, 21, 23, 29, 31 and 39.
* Every current assignment, transfer, literal seventh and all 52 directed motions passed. In the trained complete readings, 11 original bind targets are no longer struck at their old ticks. New bind decisions all resolve. The written bass attacks and pitches are unchanged. Seven complete readings change lower releases and two delay the additional closing octave by one tick. Any change in clock can also move a fixed tick in elapsed time.
* **Case 9, first A♭2–G2.** With the G3 strike that actually crosses, full approach support falls from 279.340 ms to 28.939 on grid and 28.133 trained. The trained realization first sounds the complete A♭2 + G3, C4, F4 for 401.115 ms with an earlier G3. G3 returns at 12756 and C4 releases at 12787. G3 stays down through the bass change at 12960. Case 15 was already below 80 ms and shifts from 37.745 to 37.520. Neither case loses the literal hold.
* On 9 and 11 the initial leads differ from R055. Replaying each return with its exact R055 hand reproduced the new reader's own returned MIDI, fingers and clock in [grid](player-a2bf3572cc37-matched.json) and [trained](player-a27a83794f08-matched.json). Both returns differ between grid and trained even with the identical incoming hand. Preview notes were excluded from contact counts.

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
  meta=pretrain/round056/initial/$role.json
  p=local/round056/$(jq -r .source "$meta")
  .venv/bin/python -IB "$d/capture56.py" "$p" "$(jq -r .after_sha256 "$meta")"
  .venv/bin/python -IB "$d/measure56.py" "$p"
done
```

The original aggregate and matched-hand comparisons were run with compare56.py and bridge56.py while these manifests were active. Those two scripts always evaluate the active R056 pair. The initial comparisons above retain the original archive hashes.
