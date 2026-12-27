# R042 automatic memory guards

The installed **9dbbd899f0ff** reader passed the fixed controls and the separate positive replay against **R041 724c04d7e33e**. This checks ordinary generation, including continuation with the explicit recall instruction removed. All inputs came from exposed development exercises. There was no new transfer test or listening test.

## Fixed controls

[Plan](PLAN.md) · [Replay](9dbbd899f0ff-guard.json) · [Malformed records](9dbbd899f0ff-invalid.json)

Across 20 controls and 42 requests there were 16 scored offers in 12 requests. Four requests kept their original choice, eight declined, and 30 logged no offer. **All 42 reproduced R041 MIDI, assignments and retained performance exactly.** Six interleaved retries reproduced the same evidence. Controls included eight- and sixteen-position returns, compound meter, an omission, a split harmony, preview cut, altered spelling and C minor A♭→G retained sevenths with either third. A projected rest broke the measured history. A bare attack retained its plain observation.

The audit rebuilds retained interval features from physical contacts and tempo, stops at the first unavailable position going backwards and checks up to 16 steps. It independently decodes the signed R027 tensors and reconstructs each reported score to absolute tolerance 1e-12. It compares the original and shifted winners on the same noisy draw. It checks legal contact and substitution witnesses, earlier fingers, bass, protected obligations, clock, cutoff and pause. A reported offer counts as exposure only.

Eighteen invalid requests raised ValueError. Short, interrupted and differently written histories made no offer. Altered evidence failed verification and a later valid call reproduced its original output. The tests cover internal consistency. A plausible replacement for an observation whose source contacts have already been discarded cannot be independently authenticated here.

## Selected changes

[Selection](POSITIVE.md) · [Replay](9dbbd899f0ff-positive.json) · [Appended endings](9dbbd899f0ff-finish.json)

The separate 23-request replay selected seven final requests after observing positive examples. Five changed the actual right-hand pitch sequence within the target, including in the committed continuation where applicable. The numbers below count right-hand attacks within one zero-based target event. The two opposite eight-position controls kept the original reading.

| Exposed exercise and seed | Event | Lag | Attacks R041 → R042 | Measured activity |
| --- | ---: | ---: | ---: | ---: |
| Whole score 4, organ 420445 | 11 | 8 | 5 → 5 | 1 → 1 |
| Arc, harpsichord 320060 plain | 1 | 8 | 8 → 3 | 1 → 0 |
| Rise, harpsichord 320030 plain | 1 | 16 | 3 → 9 | 0 → 1 |
| Rise, harpsichord 320030 stroke | 1 | 16 | 3 → 9 | 0 → 1 |
| Rise, organ 320085 stroke | 1 | 8 | 1 → 6 | 0 → 1 |

Both sixteen-position histories yielded identical target-job MIDI beginning `41746c7fcd`. That pair cannot establish an audible response to the specific earlier cue. The whole-score change illustrates why counting attacks alone misses some differences. Selection precludes estimating how often changes occur.

All seven appended endings matched the full R041 assignment records, including fingers and crossing contacts. All seven reverse-order retries matched. Forcing the whole-score comparison to refuse the proposed change restored the original performance. Changing the reported accepted event caused verification to fail.

## Earlier builds

* [4e60ab05055a](4e60ab05055a-invalid.json) failed seven input checks. Two cutoff types raised TypeError and five inconsistent history records passed. In the duration case the correction changed from 0.308876 to 0.518832 and the proposed winner flipped from 1 to 0. Delivered MIDI remained unchanged. Both subsequent builds rejected all 18 invalid inputs.
* [bedb477d290b](bedb477d290b-finish.json) missed both one-pass finish regions in the 320060 pair. The plain condition replaced two pitch/time/track contacts. The separate ending audit identifies the finish via slot resets and includes contacts sounding across that boundary. The final build protected both regions and restored the assignments while retaining the earlier target change.
* All three builds had the same counts on the fixed control replay. The selected changes and the malformed input tests identified issues outside that initial screen.

## Reproduction

From the repository root with the pinned players and earlier local inputs available, run each script in its own process. The two reference commands write only under local/round042/guard. Reports are named by candidate seal.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round042/guard
P=local/round042/player-9dbbd899f0ff
.venv/bin/python -IB "$D/proof.py"
.venv/bin/python -IB "$D/positive.py" reference
.venv/bin/python -IB "$D/run.py" "$P"
.venv/bin/python -IB "$D/invalid.py" "$P"
.venv/bin/python -IB "$D/positive.py" "$P"
.venv/bin/python -IB "$D/finish.py" "$P"
```

For the earlier finish discrepancy use `finish.py` with `local/round042/player-bedb477d290b`. The diagnostic preserves all seven results even when a mismatch would stop the strict positive replay.

## R025 legacy check

[Steps seed 25133](9dbbd899f0ff-legacy.json) was a separate follow-up to the last ordinary-vs-hidden assertion in R025 `check.py`. The explicit hidden request on R042 retained the original hidden MIDI `fabc15f68246…` and the exact ordinary R041 assignments. Ordinary R042 produced `42ea6884077d…` both before and after interrupting an explicit repeat. No explicit repeat state persisted.

Eight offers produced one changed winner at event 11, lag 8, correction +0.7326646027. The right hand played seven attacks there instead of one, changing observed activity from 0 to 1. All 74 earlier assignments, 25 lower contacts, four contacts in the ending at event 24, clock, registration, structure and omission mask matched. Counts overlap. This case had no crossing contact at the target and no retained seventh. Four later events preserved exact pitch order, fingers and all other non-time fields but moved note starts or releases. Largest signed shifts at events 12, 17, 18 and 20 were −5, −32, −7 and +1 ticks respectively at 960 ticks per quarter.

Reproduce using the variables above.

```sh
.venv/bin/python -IB "$D/regression25.py" reference
.venv/bin/python -IB "$D/regression25.py" "$P"
```
