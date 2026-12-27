# Shorter alternating returns

A second pass is warranted **only after the ordinary explicit request has exhausted its full up–down–up options**. The original nine successes retained their MIDI, fingers and evidence in the isolated test. Ordinary playback has no new brush probability. This is an editorial solution to a physical constraint. The [recording investigation](../attack/README.md) found no basis for assuming an upward repeat of the same two moving keys over an unchanged partner. There is no double-rise option here.

## Evidence from the isolated R060 experiment

| Panel | Original full | Three keys up–down | Pair up–down–up | Pair up–down | Unchanged decline |
|---|---:|---:|---:|---:|---:|
| 44 original requests | 9 | 4 | 10 | 5 | 16 |
| 24 transfer requests | 0 | 0 | 5 | 1 | 18 |

The 35 original declines contained 538 first vetoes. 243 were committed lines, 193 reserved events, 76 grip or carry count, 13 outgoing ties, 7 short events, 3 prepared contacts and 3 early releases. Among 99 slots worth rechecking, 44 lacked an isolated three-key grip, 23 lacked two freely releasing principals and one failed the voicing test. The 31 remaining slots spanned 21 requests. Ten incoming carries, five outgoing ties and four fresh short chords yielded 19 returns. The two quick exercises had no sufficient window under the clock and release checks. 14 more lacked any qualifying grip. No initial veto was erased from the log. The screening counts enumerate every slot, while attempted shapes stop at first success.

The transfer requests use R058’s six earlier bass lines and the same 750,000 µs quarter. These were reserved for this procedure after the module was fixed. They are reused exercises and many share settings or sound. R060 ordinary differed from R058 on 11/24 inputs, so all contrasts use the paired R060 baseline. Of 368 slot vetoes, 220 were committed lines, 112 reserved, 36 grip or carry count. Only six slots qualified. All six preserved an incoming partner. They span just **two of six designs** and each new shape has direct MIDI evidence. Indices 8 and 11 used line 2. Indices 16–19 used line 4.

Across 25 new deliveries the proposal added 84 upper contacts. First-to-last attack spanned 283.941–548.402 ms. The moving fingers cleared their keys for 78.482–99.230 ms per reversal. On a two-key motion the stationary third stayed depressed, so only the four three-key versions lifted the whole right hand. 36 complete retained-seventh joins, 33 literal motions, 121 prior-bound pitches and 13 transfers were preserved across those deliveries. These figures count occurrences in performances. A correctly held seventh alone does not prove 80 ms of full simultaneous harmony. The sealed comparison checks that separately.

## Implementation

[reduced61.py](reduced61.py) accepts only an explicit declined alternate with the native certification callback. Its candidates arise after the original event, lookahead, memory, cadence, line and omission gates. Re-run the native group check through the line lock and require exactly the three licensed pitches over an unadorned bass. Two or more fresh place/spread keys must fit within this event and have no transfer. A carry or outgoing tie retains its entire contact. On three free keys try a three-key return, then two keys over an unchanged low key. With a stationary partner try three paired sweeps, then two. The deterministic clock draw uses the R059 brush ranges with a separate seed stream. No special seeds, timing fit or sampled music are shipped.

Re-read the decoded contacts for direction, same-finger repetitions and ≥70 ms reset. Require ≥60 ms between moving onsets, ≥60 ms key duration, ≥95 ms final upper support, ≥50 ms bass support after the last attack, and simultaneous contact per stroke. Keep original principal releases. The solver reuses the physical arm, keyboard and voice checks, cadence support checks, admission of projected and continued results, and the ledger seal. All pre-existing unsuccessful attempts remain visible on an accepted request. The derivative has `change.reduced61` and `change.observed.moving_lifts_ms`. The diagnostic screen separately records failed reduced attempts without changing the original decline evidence.

In the isolated copy, [run61.py](run61.py) inserts only a verifier branch and a final callback after the native guarded proposal. The sealed build places these calls inside `strokes24._observed` and `upper48.offer`. The runtime module SHA-256 is `26d6e9c09a10221c963fc2b9cb66700f71765eb3c183dd32d9c730d6babd2b5a`. All files in each extracted player are verified against the original ZIP. Synthetic input references, vetoes, hashes, shape and counts are in [development.json](development.json) and [transfer.json](transfer.json).

## Sealed R061 check

[Paired evidence](sealed.json) covers **68 complete calls per arm** on R061 archive `0fdacacdd5dd59dce3ecfb170740304a12d92041d0d7689f362451d00bc5282a`. For every request, R061 ordinary and explicit off matched the R060 ordinary MIDI, hands and performance ledger. Every R061 explicit alternate matched the isolated result on those measures. Of 59 earlier declines 25 now play a reduced gesture, with 34 unchanged. All nine original full gestures still play. The isolated copy and sealed build have distinct model names in their evidence.

No clock, length, registration, original final release, existing transfer or unrelated finger changed. The full panel retained 95 original literal motions, 334 bound destinations, 53 transfers and all 72 literal seventh joins. At 65 joins the complete grips sounded for at least 80 ms on both sides. Seven already had zero simultaneous support on the approach and stayed that way. These were r046-10 and r046-14 at slot 6, r046-44 at slots 12 and 19, r046-47 at slot 19, r047-round028-81 at slot 3 and r047-round038-34 at slot 14. The separate arrival61 intervention selected no event on this panel. Support values are stored in units of 1/960000 ms.

[Five post hoc controls](controls.json) select event 0 of r024-figure-harpsichord and event 1 of r024-figure-organ. Both deliver the reduced figure when directly requested. Projecting each to bare bass, or cutting the organ example before event 1, keeps the previous MIDI and the prior continuation hand with the request declined. On a projected refusal the public log still gives the original full-brush veto. The isolated diagnostic is needed for the subsequent veto.

## Reproduce from the repository root

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round061/physical
.venv/bin/python -IB "$D/common.py"
.venv/bin/python -IB "$D/common.py" --held
.venv/bin/python -IB "$D/run61.py"
.venv/bin/python -IB "$D/check.py"
.venv/bin/python -IB "$D/capture61.py"
.venv/bin/python -IB "$D/sealed.py"
.venv/bin/python -IB "$D/controls.py"
```

Use only your own local captures. The scripts use private Python pickles for lossless native records under `local/round061/physical/`. No external assets, server, browser or production reader edits are needed. The checks establish delivered performance and physical feasibility. Listening and any general claim about historical practice remain separate.
