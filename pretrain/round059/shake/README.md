# R059 · Faster shakes in ordinary playing

**The middle voice on the first D-major chord in G minor makes nine alternating contacts in 672 ms, down from 867 ms.** The same fingers 3 and 4 play the same A4 and B♭4. The other upper keys and bass retain their local attack and release ticks. No explicit gesture, study or ending is requested.

[Complete inputs for the two examples, MIDI SHA256s and every qualifying gesture](results.json) · [Four original bass designs](extra.py)

| Case | Slot, zero-based | Attacks | First attack, s | First gap, ms | Median later gap, ms | First to last, ms |
|---|---:|---:|---:|---:|---:|---:|
| fresh-09, continuo, seed 595253 | 4 | 9 | 5.764 → 5.780 | 171.9 → 121.1 | 96.3 → 78.3 | 867.4 → 671.6 |
| fresh-21, Couperin, seed 595457 | 0 | 10 | .077 → .077 | 200.1 → 146.8 | 101.9 → 78.1 | 994.9 → 774.2 |

Both compare the same request on R058 and R059. The opening tremblement alternates C5 and B♭4 with fingers 3 and 2 at identical local tempo. Both examples retain the first attack and final release ticks, the assigned fingers, and the other contacts beginning in that slot. In fresh-09 an earlier figure also changes. Local tempo differs by 0.134 ms per quarter and some later bass releases differ. In both examples later tempo feedback changes. The full performances are not isolated timing edits.

## What was checked

All 88 single-pass requests played on each sealed archive, with equal action-to-MIDI correspondence, native key and fingering checks, and MR09 verification. The 24 R054 single exercises and 32 R059 transfer prompts (first title, one pass) yielded only two matching five-contact harpsichord trills. We added 32 harpsichord requests on four new designs to find longer, clearer examples. This search and the screen are retrospective.

Require a full alternating line of at least five attacks, neighboring keys, before the final figure. Include only continuo or Couperin with a timed practice prefix or pulse20 body. Exclude written divisions, mixed tails, printed shapes, added endings and fixed cadential replacements. Match each rank's attack ticks and pitches against the actual MIDI contacts. Use the decoded tempo map for elapsed time. The first interval can include the initial hold, so report it separately before taking the median of the remaining gaps. Key release times can extend beyond the slot.

* Ten harpsichord matches and four organ matches retained the same rank, pitch sequence and finger sequence. All fourteen had a shorter median after the first gap. The median of those gesture medians fell from 96.7 to 78.2 ms on harpsichord and 92.8 to 79.6 ms on organ.
* One additional qualifying gesture appeared only in R059 (fresh-03, slot 7). Cases are correlated. The organ set includes the same seed in two meters. These numbers describe selected gestures and give no evidence of listener preference or broad historical practice.

## Reproduce

From the repository root, with both local archives and extracted directories present, run

~~~sh
export OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
D=pretrain/round059/shake
for P in local/round058/player-19c3d6059941 local/round059/player-eb77261b36e2
do
  .venv/bin/python -IB "$D/capture.py" "$P"
  .venv/bin/python -IB "$D/capture.py" "$P" --extra
done
.venv/bin/python -IB "$D/compare.py"
~~~

Local records stay in `local/round059/shake/`. A preliminary player was checked there as well. Only the two archive hashes pinned in [compare.py](compare.py) contribute to the report.
