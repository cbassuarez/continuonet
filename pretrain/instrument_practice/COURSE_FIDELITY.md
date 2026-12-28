# What can the ordinary recordings cover?

The 16 revised forms at seed 71102, with the separate course response off, produce 1,620 attacks. This reproduces [the saved audit](../../local/instrument_practice/positions-revised.json), including renewals and divisions. [The local selector](../../dev/practice/strings.js) gave 1,176 exact positions, 394 unknown strings and 50 documented different strings. MIDI 48 accounts for 40 mismatches, an open C requested and a stopped G string used. MIDI 64 accounts for ten, an upper D string requested and a stopped A string used.

All 298 ordinary WAVs in [Wolfe's local Orchidea library](viol_bank.md) passed archive checksum verification. Of these, 136 lack a course label. A search for explicit string and open-position descriptions in their non-audio RIFF chunks gave no additional labels. The ordinary inspection and seven-fret filter found no missing positions supplied by another labelled WAV. The separate sul tasto technique has low D stops at MIDI 41 and 42. Switching bow position would change the requested sound.

The first recording priorities are the C string at frets 2, 0 and 1. These account for 220, 145 and 26 uncovered attacks respectively, **391 of 444**. The upper D string at fret 2 accounts for 20. Alternatives exist elsewhere on the neck. Changing the performed fingering can move the hand, alter tuning or turn an open note into a stop.

## One neighboring fret

At MIDI 50 on the C string, try the labelled fret 3 recording in place of the unlabelled fret 2 fallback. Require a fresh ordinary attack lasting at least 450 ms, a matching mapped layer, a stopped source and at most 100 cents correction. Only 15 p and 104 mf requests qualify. The original p and mp sources are shifted by −98.79 and −95.13 cents. The old unlabelled mf source required +0.30 cents. All three files were regenerated in memory from the WAVs and compared sample for sample to their decoded FLACs.

| Selection | Original | Probe |
| --- | ---: | ---: |
| Exact course and fret | 1,176 | 1,176 |
| Same course, adjacent fret | 0 | 119 |
| Different course | 50 | 50 |
| Unknown course | 394 | 275 |
| Requested mapped layer across all attacks | 1,142 | 1,157 |

The same 119 notes were rendered individually using the actual dry voice method in muted offline Chrome at 44.1 kHz, holding tags, pitch target, scheduled duration and direction constant. The new rows retain their recorded fret. The separate level control matches the dry RMS of a one-second reference per layer, adding 3.74 dB for p and 4.39 dB for mf.

| Median paired change | Original loop calibration | One-second control |
| --- | ---: | ---: |
| First 100 ms | −2.05 dB | +2.34 dB |
| From 250 ms until 100 ms before release | −3.52 dB | +0.78 dB |
| Whole scheduled note | −3.42 dB | +0.96 dB |
| Peak including tail | −0.14 dB | +4.24 dB |

The largest dry peak was 0.276 before, 0.312 after and 0.517 with the level control. The preset loop RMS targets of 0.0635 and 0.080 were correct, yet many notes ended before reaching that portion of the stroke. Keep the intervention offline. The substitution trades nearly a semitone of correction and a changed attack for more reliable string identity, with no gain in exact positions. Neither the isolated levels nor the counts establish preference or mixed headroom.

## Reproduce

Run `.venv/bin/python -IB pretrain/instrument_practice/course_fidelity.py --capture --measure` with the local R106, sibling project, bank, Chrome and Puppeteer available. [Capture and checks](course_fidelity.py) use the current local scores with responses disabled in the process. [The offline renderer](course_fidelity.mjs) loads local FLACs into a blank browser page over a pipe. The cached schedule and measurements are ignored locally. Omit both flags to verify the saved run. [The aggregate](course_fidelity.json) preserves input digests, per-piece changes, source labels and level ranges. No mounted files change.
