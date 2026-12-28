# Remembering a strain across an intervening episode

In A–B–A I reach the returning A with the fingers that ended B. I can still remember the notes I touched the last time I played A. A change of episode could put the wrong hand in that memory. R165 read the right high-level account of A but took its individual attacks from B whenever the durations matched. With a longer B the evidence disappeared.

[R167](candidate.json) keeps the two records separate inside the shared reader. The player can ask about actual upper attacks from a named earlier strain while joining from the latest verified physical hand. The existing score, meter and pickup identity check still applies. An adjacent within-job repeat keeps its current notes. An ordinary continuation without named sections retains its earlier behavior. No new weights, preference data or public control enter this change.

## Optional packet

In the digest-covered continuation body the adapter supplies `strains.heard` with each named R106 history, `strains.focus` with the next name and `strains.recall` with one record per name. Each record holds `ticks` and `keys`, a sorted list of unique integer pairs of relative onset and pitch strictly inside the completed extent, including zero. Preview notes are excluded. A genuinely silent period has no keys. The active R106 history must match that name's previous observations. A different terminal score identity may be used when the adapter introduces a final close. [Validation](named167.py) checks the envelope, names, ranges, order, mean register and correspondence to the stored history. A digest catches changes to the packet. It cannot prove the provenance of a freshly fabricated history.

An unplayed name supplies no attacks. A legacy named packet with summaries alone withholds the pitch comparison. A mismatch of score or duration also withholds the comparison. Immediate motion, tempo and debts always use the preceding hand. The [adapter](../../dev/practice/PORTABLE.md) enables named return packets with `recall=True`.

## Evidence

Five original A sections each returned after three contrasting B layouts at four settings. All 60 native returns closed and all physical checks passed. The first two readings, the incoming digest, seed, written bass, structure and pause matched R165. The selector consulted earlier keys in 56 returns with 1,354 calls including repeated checks. The final A has 4,040 contacts across all cases. 33 performances changed relative to R165. Removing the named contacts alone in R167 changes 32. In the first comparison the clock changed ten times and two lower parts changed edges by up to two ticks. Every lower pitch and track held. These are comparisons across five exercise families.

A [second study](MEMORY.md) isolates a single earlier observed attack while retaining all intervening data. The initial [attack-only criterion](at-attack.json) found zero examples. The [follow-up](memory.json) recognizes lifting one of two held keys as the beginning of the exchange. At eight positions of delay, seven of fifteen had eligible earlier observations and four delivered such an exchange. At sixteen, twelve of fifteen were eligible and nine delivered it. Every passing comparison preserves the entire earlier fingering up to that lift, every onset to the new attack, clock, bass timing and pause. Restoring the observation recovers the full original reading.

The [two windows](sound.json) use the checked local room and keyboard assets. Each starts at the returning A with one observation withheld, then the same return with that observation restored. There is no audio tail from B. At 3.186 and 8.711 s in `local/round167/memory-8.wav` compare E5 with G5. At 3.192 and 8.725 s in `memory-16.wav` compare F4 with A4. The difference begins at the lift, just over 100 ms before the attack. These are selected audible interventions. No listener preference follows.

The 400 standard jobs, 185 native ledgers and 220 bridge responses retained R165's results. All three arms of the 29 four-return streams matched the old records, including 116 stages, 8,138 contacts in the ordinary arm and ten independent multipass checks. The [verification](verify167.py) rejects 25 malformed, altered or contradictory continuations. In separate adapter trials on R167, the practice team reported 156 catalogue readings with 27,846 contacts and 34 dance Play and saved comparisons. On their original second A the query returned ticks 0, 15 and 71 from A in place of 21, 1073, 1317 and 1346 from B. This example itself kept the same music. The adapter and its catalogue are separate from this reader archive.

## Recheck

Use the pinned local archives from R165 and R167, or build the latter from R165 using [build.py](build.py). Run each arm in a fresh interpreter. Rendering uses the unchanged local sampler, originally on port 8845. Hashes refer to the saved takes. Fresh browser convolution may vary by a few low bits.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -IB pretrain/round165/studies165.py 167 ordinary streams
for round in 165 167
do
  .venv/bin/python -IB pretrain/round167/returns167.py "$round"
done
.venv/bin/python -IB pretrain/round167/memory167.py --attack
.venv/bin/python -IB pretrain/round167/memory167.py --write
node pretrain/round167/memory167.mjs 8845
.venv/bin/python -IB pretrain/round167/verify167.py
```
