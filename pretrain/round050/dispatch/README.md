# R050 native replay of the worker configuration

**The dance name reached the placement scorer in all 64 matched jobs. All 32 dance pairs still played the same notes with the same fingers, tempo and registration.** Passacaille now reaches the scorer by name, with zero title-specific placement weights. No study option was set.

The replay used all 64 fixed-settings inputs from the [R049 panel](../behavior/README.md), two keyboards, two statements and a tonic finish. The four dance names each supplied 16 jobs. The driver applied the pinned R050 serializer edits after dev.sequence.transport, evaluated only the configuration function and its pure dependencies in Node, and ran the resulting bridge.realize natively with the sealed R050 reader. No browser, server or audio ran.

| Name | Reader and placement tags correct | Candidate scores checked | Title coefficients | Nonzero title contribution |
|---|---:|---:|---:|---:|
| Chaconne | 16/16 | 150 | 6 | 150 |
| Passacaille | 16/16 | 150 | 0 | 0 |
| Sicilienne | 16/16 | 150 | 8 | 150 |
| Gigue | 16/16 | 150 | 6 | 150 |

Each name's 150 retained rank scores span 70 slot occurrences. A slot can have several candidates or decision stages. We recomputed each stored MR05 score from its actual recorded site and compared its total with the same features under unspecified style. A nonzero contribution can disappear after relative scoring or leave the chosen action unchanged.

## Paired outcomes

* All 64 ordinary jobs passed the whole-reading judge at the original seed. All 64 written retained-seventh opportunities played correctly, with continuous root contact and 56 complete pairs of 80 ms grips. The labels share the underlying exercises.
* All 64 matched the R049 **direct** named input in MIDI bytes, assignments, tempo map, hand activity, registration and literal joins. R049 passed passacaille to placement as unspecified. R050 keeps the name.
* Against the R049 **bridge** without style, 62/64 were unchanged. The two changed requests were indices 36 and 37, the same C minor harpsichord line and seed 501067 in 6/8 with sicilienne and gigue. Both produced the same change. In the return the right-hand D5 moved one tick earlier, and at the finish the left-hand C2 moved one tick earlier. Three tempo entries changed. Pitches, releases in ticks, fingers and registration held. The largest scheduled onset difference was 11.749 ms and total duration increased by 2.034 ms. This does not distinguish the two labels.
* dev/sequence.py lines 62–68 omit continuation when the first counted job also finishes. All ordinary calls used this path. Another 64 explicit empty-history controls with keep set to null returned identical schedules and MIDI, a closed first stage, no pause and no edits. Neither arm retried.

## Reproduce

Use the pinned R049 records from [behavior](../behavior/README.md) and the unpacked R050 archive and ZIP. The exact seven-line snapshot insertion and transport are checked before dispatch.

```sh
d=pretrain/round050/dispatch
.venv/bin/python -IB "$d/replay.py"
.venv/bin/python -IB "$d/report.py"
```

[Case digests](cases.csv) use zero-based jobs and score indices. [Counts and changes](results.json) preserve the timing differences. Full requests, bridge schedules and physical observations stay in local/round050/dispatch/records.json. This is a regression on the prior panel. It does not establish perceptual recognition, automatic-character behavior or live browser playback.
