# What actually sounds at the local fifth in R052?

The reader delivered the retained G, directed C and F, both written thirds, and the correct bass at **28 of 28** C-minor joins. The ordinary player decorated **five arrivals**. A separate numeric request played on 15, but just seven added a turn to the same ordinary reading while preserving every other contact. **Four of the 13 declined requests changed the music.** The ordinary and study routes can start from different readings.

[Plan](PLAN.md) · [Individual calls](results.json) · [Counts](summary.json). This is native replay of the sealed local R052 archive. There are 57 calls, including 19 ordinary readings, four earlier comparisons and 34 separate arrival requests. All returned a verified performance. The C-minor sample is selected from earlier examples, including known positive ornaments. It contains 13 ordinary performances of five distinct bass patterns, counting the short and repeated canonical ground as one. The six additional performances use one original E-minor pattern. These are correlated examples. They give no estimate of a historical rate, listener preference or comparative intensity against a tonic.

## Hearing the written solution

* The first statement at **71103** gives the exact requested order. At MIDI bass 44 → 43 the upper notes [67,72,77] move to [67,71,74] or [67,70,74]. G4 remains depressed. C5 descends to B4 or B♭4. F5 descends to D5. The first return then takes D–E♭–D on the major arrival and D–C–D on the minor one. These R045 additions account for the two earlier MIDI fingerprints that changed. Removing those additions on the study path recreates the prior [R038](../../round038/takes.json) baseline hashes.
* At **71102** with the same written figures and a single pass, C5–F5–G5 goes to B4 or B♭4 with D5 and G5. This is an octave rotation of the requested upper voices. The ordinary reading decorates F on the approach in both qualities. The reference decorates C. The MIDI clock and left assignments match in each comparison. Both ordinary digests still match [R022](../../round022/cadence/package.json). Across all joins, G was lowest in the upper hand on both sides 11 times. The remaining 17 are rotations. Twenty-four bass motions are A♭2–G2 and four A♭3–G3.
* All four selected [R038](../../round038/README.md) requests at seed **38183**, slot 15, still give a clean D4–E♭4–D4 after the arrival. Each replaces a single D, retaining its attack, final release and finger and all other assignments. The fingers are 3–4–3 except for 2–3–2 on the minor harpsichord. The two R040 ordinary fifth ornaments at **38161** and R041 minor third ornament at **40153** still match their saved digests. The [R031](../../round031/README.md) explicit bass turns before the approach also match. Each uses left fingers 2–3–2, with no other contact change. In all, 19 of 21 named archive comparisons matched.
* On the new E-minor terminal iv–V approach, the bass ascends a tone. All six readings identify a half cadence and sound the major third D♯ over B in the bass with F♯ and upper B. Five decorate the approach, none the arrival. All six numeric requests decline unchanged with “no written arrival”. The ordinary half-cadence label is available, while the specific retained-seventh planner has no target here. The role and terminal position are confounded in this single control.

## Where the gaps are

| C minor | Sites | Approach activity | Arrival activity | Numeric played | Single isolated addition |
|---|---:|---:|---:|---:|---:|
| Return | 15 | 7 | 4 | 12 | 7 |
| Before ending | 5 | 5 | 1 | 3 | 0 |
| Terminal | 8 | 8 | 0 | 0 | 0 |

An active site has a fresh upper attack with a kind other than place, spread or resolution. This includes strands. Four fifth turns occur at returns and the remaining figure is a third turn before the ending. In this panel five ordinary and seven isolated cases are disjoint, leaving eight interior sites with neither result under this test. This is a lower bound on isolated opportunities. The study route suppresses earlier automatic decisions.

For each site the script checks actual bass contacts, full simultaneous chord support on both sides, exact ranked transitions with no octave substitution, a single crossing key, at least 20% written coverage of the moving principal keys, and the third without its opposite one fifth into the arrival. Native keyboard, finger, cadence and ledger checks precede the comparisons. The complete grip is present at the one-fifth probe on all 28 arrivals and 22 approaches. The six early approach misses describe what sounds at that instant. All 28 complete grips do sound during the approach. In the two 38183 harpsichord slot-15 approaches their aggregate overlap lasts only 37.46 ms. The other 26 exceed 80 ms. These durations sum the intervals with the specified bass and exactly the three upper pitches. They do not establish perceptual salience.

## Why an explicit decline can change notes

In R052, a numeric `answer` fails the ordinary classification in `r043/rehearse43.py`. This bypasses fresh whole-score handling including `turn45` in `r029/join29.py`. In addition `r038/answer38.py` sets its restoration context to False for an integer. R040 skips its own recovery whenever that context is set. The explicit request can therefore use a stale baseline. Twelve of 28 answer reference hashes differ from their ordinary counterpart. Ten requests change contacts outside the target and six change earlier ones. No written join is lost here. All 12 preserve left fingers and decoded tempo. Counts of changed contacts in the JSON are symmetric differences of full assignment records, so a retimed key can contribute two.

A minimal example from the unpacked player uses

```python
import reader
cfg = dict(text='C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2', key='Cm', meter='4/4',
           bpm=76, instrument='harpsichord', passes=3, school='continuo',
           seed=71103, timing='micro', finish='C3*4')
ordinary = reader.chains(**cfg)
study = reader.chains(**cfg, answer=7)
print(ordinary['round024']['turn45']['slot'])  # 3
print(study['round024']['answer38']['status'])  # declined
print(reader.verified52(ordinary) == reader.verified52(study))  # False on R052
```

A safer numeric path should start from the actual ordinary reader output and keep that exact output on refusal. A played option should be compared against it contact by contact, including any already occupied figure. Preserve the separately requested restoration experiment.

## Exercise 3.12

The [existing source notes](../../specials/EXAMPLES.md) identify Schulenberg 3.12 as the Corelli Op. 2 No. 8, III exercise with a hemiola and a simple sixth at the final descending semitone. The upper sixth rises by a whole step. It has no simultaneous 763 hold. [R024](../../round024/takes.json) records two distinct takes. The four-event `sixth312` diagnostic has 16 contacts and a clean terminal Phrygian V in B minor. Its exact MIDI and ledger are in the successful [R052 parity panel](../../round052/accepted.json). The 26-event `study312` preset has 127 contacts in the archived reading. Both listening names remain in the R052 link manifest. The full preset hash is absent from this parity panel. No fresh performance of that full preset is claimed or reconstructed here.

## Reproduction

From the repository root with both installed R052 and the frozen R024 ledger present, run

```sh
.venv/bin/python -IB pretrain/round053/cadence/check.py
.venv/bin/python -IB pretrain/round053/cadence/summary.py
```

All calls use the original seed, with one process and no fallback seeds. There is no UI or model change.
