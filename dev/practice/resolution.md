# One free finger under a prepared 4–3

The pinned practice player excludes the entire grip from its renewal planner
when any key carries a contrapuntal obligation. In the
[`written-resolution` exercise](passage_controls.py) the fourth has to stay
down. The other fingers can sometimes refresh a supporting pitch while
the suspension continues. This pilot asks how much one such attack buys.

## Reproduce

Run in a fresh process at the repository root with the local R120 player.

```sh
CONTINUONET_ROUND=120 CONTINUONET_SPEAK=1 \
  OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  .venv/bin/python -IB dev/practice/resolution_test.py
```

[The script](resolution_test.py) checks reader `4f134d4cd3f6` and speaker
`2b0b757d0186` against their full digests. It records the session, paired
MIDI hashes and active trials' emitted contacts in the ignored
`local/instrument_practice/resolution_test.json`. The run here used session
`d7a1417a0519`. Only the treatment call temporarily replaces the proposal
function in memory. The saved speaker, player and checkpoint stay unchanged.

The trial requires exactly two written parts on one bass, at least four
quarters for the first, one prepared fourth held to the boundary, and one
step down to the third. It protects held and promised keys. Only a newly
placed fifth or octave can lift. The speaker's pulse, sample lifetimes and
first-choice weights set the time and key. The pilot stops at one offer
before the resolution. The usual feasibility, commitment and retry code
decides the result. All later slots use the ordinary planner.

## What reached the player

In `F3*4 | Bb2*4 | C3:4-3*8 | F3*4` at full amount and seed 23057, the
player held F5 from tick 3234 to 11520 and E5 from 11520 to 15360 in both
takes. It released C5 at 8563 and replayed it at 8640 with the same finger
after 87 ms. G4 stayed down. The inner line after the resolution survived.
The closing A4 began 16 ticks later and the final bass released 272 ms
earlier. The MIDI hashes begin `86edbd7136be` and `d5c29ea9e00f`.

There were 336 paired bridge comparisons, using 14 tonal and register
placements from B2 through E4, four seeds, 4/4 at 62 BPM, harpsichord,
Diruta, air. The long case has four quarters each for 4 and 3. All 224
active pairs added one supporting attack 0.75–2 quarters into the fourth.
145 doubled the bass and 79 replayed the fifth. The 56 long pairs at zero
amount and 56 short pairs at full amount (one quarter per part) were
identical to their controls.

[The bridge audit](passage_audit.py) verifies the emitted MIDI, key use,
fingering, written bass, figures and action times. Every pair retained the
requested seed, voicings, preparation, resolution, primary bass note ticks
and performed bass onsets. The sounding fourth and third kept their onset
and release times. Finger assignments could change.

The [sample lifetime estimate](speaking_controls.py) measures seconds
within the suspended fourth when every right-hand key has released or
exceeded its measured decay time. Lower means more estimated coverage.

| Amount | Baseline mean (s) | Pilot mean (s) | Improved / 56 |
| --- | ---: | ---: | ---: |
| 0.25 | 1.115 | 0.540 | 40 |
| 0.50 | 1.108 | 0.575 | 40 |
| 0.75 | 1.107 | 0.635 | 35 |
| 1.00 | 1.110 | 0.849 | 30 |

79 estimates tied. None worsened. At full amount the one permitted
reattack always came by the first quarter, leaving a longer tail exposed.
The estimate ignores room response, masking and bass. It cannot establish
audible quality or historical suitability.

## Limits

The player uses earlier decisions for subsequent choices. In three pairs
(D4, E-flat4 and E4, seed 19261, amount 0.5) it added two inner attacks
after the resolution. Closing right-hand timing changed in 182 pairs and
the auxiliary left octave moved in 139. Closing pitches stayed the same.
The final tonic's performed bass release shifted in 220 pairs by −280 to
+156 ms, despite matching written ticks. A strict cadence-preserving test
would therefore reject this candidate. These are repeated transpositions
of one exercise. Other rhythms, meters, minor resolutions, repertoire
and listening quality remain untested. This is a standalone study.
