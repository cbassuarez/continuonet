# R043 fresh rehearsal guard

[Plan](PLAN.md) · [Installed replay](5e8929a885f9-all.json) · [Isolation](5e8929a885f9-isolation.json)

This reuses exposed development exercises. It checks whether changing an unplayed reading can repair a retained seventh while respecting prior choices and commitments. It is a regression suite. The twelve selected failures and the later positive memory examples cannot estimate the benefit on independent music.

## Fresh complete readings

**All 85 requests passed on 5e8929a885f9.** Each of the twelve diagnostic seeds now produces the same verified MIDI, native assignments, tempo, omission mask and memory decision with or without an empty continuation. The explicit continuation also supplies a transport token. The checker compared complete readings with the same seeds on 9dbbd899f0ff.

Nineteen of the earlier 24 joins had a recorded failure. All 24 now pass. At each join the common upper root stays depressed across the bass step. Each moving pitch reaches its written octave and rank, with both pitches sounding for at least one fifth of their respective intervals. The entry test, one fifth into each arrival, found all three intended pitch classes and no conflicting third. Coverage and early arrival are separate tests. On R042 the first join of 420120 passed rank and coverage but had an arrival-third fault.

Ten repairs preserved the original R042 ordinary clock and lower assignments. On 420103 and 420150 these changed, reproducing the earlier empty-continuation MIDI. Three repairs added an omission at an arrival and one withdrew embellishment at both approaches. A fresh reading can replan other notes from the beginning. The [full panel](../compare.json) records changes before the first faulty join on eleven of the twelve readings. These checks establish the retained seventh and its immediate motions. They do not establish preservation of later terminal ornamentation or a listener preference.

## Preserved commitments

The replay has 85 requests. Sixty controls matched R042 exactly on the recorded fields, including MIDI, assignments, tempo, register, decisions, tokens and full timeline when available. One extra request supplied an explicit omission, and 24 paired requests exercised the twelve known failures.

| Control | Requests | Result |
| --- | ---: | --- |
| Already successful | 7 | Six had selected an earlier ground28 solution. One already satisfied both joins. |
| Explicit instructions | 12 | Study, reference, answer, clauses, breath, disabled anticipation, hidden echo, opening, upper, remember, pince and stroke retained their own behavior. |
| Preview and projection | 5 | Kept lengths 6, 7 and 8, unrelated rest and removed approach matched the earlier schedule and token. |
| Two-stage returns | 12 | Six streams retained twelve seventh joins and delivered all six promised pitches in their original ranks. Pauses of 36, 37, 52 and 48 ms also survived. |
| Measured histories | 22 | Both sides of each selected pair ending at 320060, 320085 and 427025 reproduced the earlier decisions and exact upper sequences. |
| Ordinary and hidden 25133 | 2 | Ordinary retained its event 11 decision and the hidden exercise retained its earlier output. |

A cut at 7 on seed 420103 retains the approach and discards the arrival. The earlier transport checks a paired seventh only after its arrival is retained. The preview and split tests require that contract to stay unchanged. At 8 the solver must retain both positions. Similarly the projected rest away from the pair leaves two obligations, while explicitly removing the first approach leaves only the other pair. An explicit study can retain an existing problem by design.

The separate omission at event 1 on seed 420103 remained in force. The ordinary planner repaired both joins and preserved the original clock and lower assignments for this request.

## Interrupted and rejected calls

The isolation check interrupted 420117 while the native reservation had temporarily replaced the playing hooks. Another thread classified an explicit reference request during that interval. Its output matched the R042 control. Playing hooks and per-call contexts returned to their starting state. The next ordinary call matched the first verified R043 performance.

Forcing all four comparisons to refuse a repair yielded the original standalone reading marked unresolved. A transport request then declined instead of issuing a token. Explicit recall without enough history remained declined and retained the original R042 stream. A closed token, damaged digest, impossible rank, boolean cut and unknown option all raised ValueError. A subsequent valid request fulfilled its pledged rank and reproduced the original committed token. Altering the rehearsal mode also invalidated the verification evidence.

## How to reproduce

Use both extracted players from the repository root. The first command captures the reference in the ignored guard folder. The independent capture validates each archive file and the signed R027 tensor identity. Each command uses one Python process. The isolation check overlaps two callers under the shared reader lock.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round043/guard
P=local/round043/player-5e8929a885f9
.venv/bin/python -IB "$D/check.py" reference
.venv/bin/python -IB "$D/run.py" "$P" all
.venv/bin/python -IB "$D/isolation.py" "$P"
```

The source digests in `check.py` pin the exposed R042 inputs and the earlier decoder used for history verification. Each installed run checks MIDI, substitution and key witnesses. The stream checker rebuilds absolute timing from emitted token segments, shifting transfers as well as attacks and releases. It preserves all earlier segments in the audit after the reader has pruned them from its next token.
