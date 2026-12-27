# R023 model acceptance

The final checkpoint `50e43788b5e3` reproduced every one of the 175 audited
outputs of `ff3841f93e60`, including the accepted seeds. In addition to the
proposal checks it verifies the final emitted hand on masked slots and excludes
the old reader branches from the archive. The [reuse test](reuse.json) replayed
all 175 through the unmodified bridge in a single Python process, with four
concurrent clients and a deliberate interruption inside a register change.
All seeds, MIDI digests, bass counts and durations matched. The internal
proposal functions were restored. The test supplies the practice explicitly
to avoid different historical defaults for an unspecified school. See the
[separate hand and figure audit](PALETTE.md) for post-generation edits.

The second archive passed the 175-request suite. The first archive returned
the requested masks but still played strands or divisions in 60 of the 84
requests with omitted slots. The audit now checks the actual attacks there.

| Measurement | bdc27c536b73 | ff3841f93e60 |
| --- | ---: | ---: |
| Verified performances | 175 | 175 |
| Default panel accepted on first seed | 84/92 | 87/92 |
| Mixed panel accepted on first seed | 37/40 | 37/40 |
| Fresh controls accepted on first seed | 30/30 | 30/30 |
| Additional study modes accepted on first seed | 13/13 | 13/13 |
| First seeds declined for coverage | 7 | 4 |
| First seeds declined for harmony, preparation or cadence | 3 | 3 |
| First seeds declined for MR09 committed motions | 1 | 1 |
| Omitted slots across accepted readings | 657 | 662 |
| Strands on those slots | 1,062 | 0 |
| Divisions on those slots | 108 | 0 |
| Chord placements, spreads and resolutions there | 1,146 | 1,407 |
| Written bass attacks | 2,526 | 2,526 |
| Additional left-hand contacts | 50 | 49 |
| Right-hand contacts | 12,191 | 11,154 |
| Explicit interval matches | 1,508 | 1,508 |
| Distinct MIDI outputs | 155 | 156 |
| Overall result with the omission check | Fail | Pass |

Every declined seed in this suite was accepted on the next call with the
next seed. The newer package accepted both Giga openings and the harpsichord
optional sixth on the first seed. These three differences in accepted seed
account for the different masks. Of 84 requests with omissions, 70 changed
MIDI. All 91 requests without omissions kept identical MIDI across versions.

The caller submitted 172 distinct model requests. One was a deliberate
determinism check. Two pairs differed only in post-generation hand directions.
All nine requests carrying silence or hand edits were audited on the underlying
bass. The model alone cannot establish the final result of those edits.

Both packages exposed the same callable under `reader.round023`, `reader.chains`
and `reader.continuo`. All results used the free MR06 player and MR09 policy,
and agreed with the requested school, amount, instrument, seed, mode and slot
mask. Re-encoded MIDI matched the recorded digest. The decoder found no
duplicate contacts, mismatches of explicit figures, bass or clock, invalid
fingering or key-reset violations. The minimum simultaneous distance between
an extra left-hand contact and the bass was one octave. These are event checks.
No listening assessment was made.

All first-seed declines were in cadence mode, which accounted for 163 requests.
Five of its accepted readings changed the reference MIDI. Among the other
12 mode controls, plain, shift, thin, breath, cross, up, down and rasgueado
changed MIDI. Reference, duration, near and choose kept it.

## Which controls changed the playing?

At seed 230571 all eight instrument and school pairs produced three distinct
right-hand event streams across amounts 0, 0.5 and 1. With full ornament, both
instruments had three distinct streams across four schools. The Diruta and
Santa María streams matched on this exercise. With no ornament the schools
all agreed for each instrument.

The separate fixed-seed follow-up paired those two schools on each instrument
at seeds 230572 through 230579. The results agreed across both archives.
Three of 14 complete pairs differed in right-hand contacts and tempo, at
230575 on both instruments and 230574 on organ. Eleven were identical. None
changed the extra left-hand contacts. Both schools on both instruments declined
230577 for insufficient explicit coverage. All four accepted 230578. This
diagnostic retains the four single-seed declines and exits with failure.

## Reproduction

Use the repository Python environment. The two full panels use the saved
configs in `local/round022/coverage/5c20f7b46386-71102{,-mixed}.json`.
The default run without `--saved` needs only the package and the 30 fresh cases
in the script. Either an archive or an extracted directory is accepted.

```sh
audit=pretrain/round023/validation/audit.py
.venv/bin/python -IB "$audit" local/round023/player-ff3841f93e60.zip --saved --modes --jobs 3
.venv/bin/python -IB "$audit" local/round023/player-bdc27c536b73.zip --saved --modes --jobs 3
.venv/bin/python -IB "$audit" local/round023/player-ff3841f93e60.zip --schools --jobs 3
```

Use the [full procedure](../README.md) for the final checkpoint. The first command here exits 0. The other two exit 1 for the reasons above. Reports
under `local/round023/validation/` contain the source hashes, prompt and seed
ledger, decline stages, MIDI and hand digests and duplicate groups. A digest
group is a set of equal outputs, independent of how many requests produced it.
