# An interior answer on an existing attack

I can finish a shake on the lower side of its principal. The hand can keep the same notes underneath it and take its breath in exactly the same place. I tried this only inside an already placed gesture on the archived R165 reader. This study is separate from the long-chord exchange. I recommend keeping it offline for listening.

## What reached the keys

I used twelve new original exercises with eight settings of seed and school apiece, all at Florid. The 96 baseline hashes matched their individually measured originals. Eighteen requests reached at least one optional hand solve. Ten had a hand accepted somewhere inside the reader. Nine actually returned a changed performance. All nine replayed with identical MIDI and finger assignments.

| Type of delivered change | Count |
|---|---:|
| Two interior pitches in an arch-shaped diminution | 4 |
| One interior pitch in a repeated passing gesture | 3 |
| One interior pitch during a trill | 1 |
| Last neighbor in an existing short shake | 1 |
| Isolated three-attack response | 0 |

All 6,390 issued attacks kept their original ticks and releases. All 304 explicit figure checks passed, using a minimum overlap of 0.01 quarter note. The 22 left-hand ornaments, all low contacts, tempo maps, grip paths and cadence signatures were preserved. I compared the whole issued performance to the proposed substitutions. Every other pitch was unchanged. I required the fingers outside the affected span and at its boundaries to agree. Repeated internal attempts do not count as delivered changes. The diagnostic counters include replay of a success, so I use presence per request when describing their scope.

## A short shake

The original exercise brief11, seed 1412925, uses a C major air at 71 with the continuo school and microtiming. Over D3, the final neighbor in the shake changes from E5 to C5. The C5 takes finger 3 at 420.29 ms and lifts at 486.15 ms. The principal D5 returns at 503.40 ms and releases at 1480.41 ms, retaining the original landing. F4 and A4 still sound underneath this turn. The rest of the bar gives the voice room to ring.

The physical times establish only that the behavior reached the performance. They do not establish a listener preference. The reader still uses the earlier prefix forecast in this branch. I preserve the original forecast under the diagnostic trace, shorten the alternating prefix by two and report the already available contrary return as the issued exit. The shape and exit contract are checked against the actual hand. The reported predictor probabilities remain those of the original decision and cannot serve as labels for the altered contour.

## Why I would hold it

Of 359 observed issued lines, 242 had a shape worth checking before physical and placement limits. Sixty-eight of those were protected by the cadence, approach, arrival or ending. I left those alone. Of 57 isolated neighboring figures, 35 were in this protected group. Five requests reached the more restrictive check for a same-direction answer after an earlier gesture, and none produced an isolated replacement.

The broadest change here is a redistribution of emphasis inside an existing line. Across the nine changed slots the total contact time outside the written pitch classes fell from about 4.32 to 3.79 s. The transformed line can still raise a concern. At 1412605 a new F♯ over C lasts 169 ms. At 1412733 one neighbor changes midway through an extended trill. Both passed the mechanical checks. I would listen for roughness and an unintended accent before trying either in a shared reader.

There was no recording input or human evaluation. These are development examples only. The proposed second set in `exercises.py` remains unused. The study ended after this development comparison at the shared compute stop. There is no integration, published checkpoint or additional training request here.

## Reproduction and evidence

The artifacts are `local/round170/sparse/native.json.gz` and `local/round170/sparse/dev-test.json.gz`. The study loads a private sealed reader and writes only its own diagnostics. The first script captures unaltered precommit choices and issued keys. The second compares the original with a one-position rehearsal at the same seed. These commands describe the completed development comparison.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=pretrain/round170/sparse
.venv/bin/python -IB "$D/trace.py"
.venv/bin/python -IB "$D/pair.py" dev
```

The optional `analyze.py` reads those files and can summarize either the initial opportunities or the changed performances. It does not call the reader.
