# How often do the recorded voices answer together?

A held note, a newly struck step and two voices arriving at once make different demands on the keyboard. The player model forecasts six observable responses from the written bass and figures. These are soft probabilities of finding particular motions in performance. The data supply no human labels identifying authentic closes, voice identities, intended fingering or the degree of finality of a cadence.

## What the players actually played

[ACoRD](https://hdl.handle.net/11234/1-5963) contains multiple players and readings of five works. See [credits and adaptation terms](SOURCES.md). We used the original keyboard MIDI in the supplied archive, the score and the local alignment in aligned.json via trajectories.inputs. There were 175 takes, seven player codes and five takes per work and player. These are contemporary performances. Repetition of one passage cannot establish independent evidence for its written rhythm.

- We checked each proposed bass anchor against an actual attack with the same pitch and time. We measured changes between successive written bass attacks and excluded the scored bass notes. When several figures share a bass, the last figure governs the departure and the first figure on the next bass governs the arrival. There is no independent bass onset for a figure change on a sustained bass, so we made no training observation there.
- Of 17,605 candidate transitions, 16,027 passed. Missing anchors or gaps in the score eliminated 1,383, timing bounds eliminated 188, and an ambiguous lower octave at the last bass eliminated seven. The fit has 9,022 examples across 273 written positions from works 001–003. The two held-out works contribute another 7,005 examples across 210 positions. Weights give each available take the same share within a player, each player the same share within a position, and each position one vote.
- Positions in the measurement report identify work, zero-based arriving bass event and zero-based arriving figure slot. The report preserves each player's number of usable takes and positives for every target. An absent upper response at a valid boundary counts as zero.
- Across all works, 53 positions with a falling fifth or rising fourth in the bass provided 1,735 measured instances. Of these positions, the mean rate of a leading-note ascent was 20.7%. Two independent step motions occurred at a mean rate of 16.2%. For the 36 positions with an identified continuing pattern, the corresponding rates were 1.5% and 8.6%. A common key remained down at 38.1% of those sequence positions. These sets may overlap.

## What a dotted figure can tell us

Only **seven different bass positions** in these works have a 3:1 duration ratio. The fit contains just one. Repeated performances give 231 instances of all seven. The three literal dotted-quarter and eighth pairs occur in F3–E3–F3, E3–F♯3–G3 and F♯3–G♯3–A3. None is a direct dominant-to-tonic bass progression. Four longer 3:1 examples contain changes of figures within the longer bass. This corpus cannot establish a general rule for dotted cadential rhythm. The model shrinks its two dotted predictors especially strongly. A stronger stylistic rule elsewhere in the player needs separate musical justification.

The context includes the 3:1 pair across the arrival and the pair immediately preceding it, measured on adjacent figure spans or the encompassing written bass durations. A sequence indicator looks for adjacent groups of two or three contiguous slots of equal respective durations in which every bass pitch moves by the same semitone or whole tone, allowing octave displacement. It requires pitch variation within each group. Other predictors include the immediate harmony, earlier and following bass steps, shared pitch classes, inversion, register, accent, relative and absolute written durations, and whether this is the end of the piece. This recognizes a narrow class of sequences.

## Response definitions

Each step links two distinct MIDI contacts a semitone or a whole tone apart in actual register. The source must be above the old bass, struck at least 42 ms before the change and released from at most 175 ms before to 102 ms after. The destination must be above the new bass, struck from at most 72 ms before to 180 ms after, and remain down past 37 ms after the change. Short bass durations narrow these windows. The two attacks must be at least 45 ms apart. Permit up to 94 ms overlap or 215 ms silence, rejecting an intervening attack on either of the same keys. Rolled, anticipated or detached voices can fall outside these limits. Adjacent attacks in different lines can also look like steps.

| Output | Measurement |
|---|---|
| lead | Semitone up into the new bass pitch class |
| tenor | Whole tone down into the new bass pitch class |
| seventh | Over a falling fifth or rising fourth in the bass, the dominant seventh falls into a major or minor third above the arriving bass |
| paired | Two such nearby step motions of any harmonic function, with four different keys and preserved order between the parts |
| hold | A single upper key common to both harmonies held for at least 60 ms on both sides of the change |
| continue_step | A detected step followed by a further connected step within the first 70% of the arrival |

The named melodic roles are especially relevant when the bass reaches the root of the target harmony. For an inversion the names merely describe intervals relative to the written bass. A strict paired target misses a unison where two lines converge on the same physical key. A delayed final roll, a change of octave or a melody passing through a neighboring voice can likewise elude the test. The five terminal positions offer little evidence for a universal terminal rule.

## Held-out results

We fitted regularized logistic regressions for each response. The constant baseline is the fit-set frequency. The immediate harmony model includes the two stacks, direction of the bass and available pitch classes. The deployed model adds the contextual predictors described above. The following mean Brier losses use the same held-out positions from works 004 and 005. Lower is better.

| Output | Constant | Immediate harmony | Full context |
|---|---:|---:|---:|
| Lead | .04415 | .03823 | .03821 |
| Tenor | .05048 | .04796 | .05072 |
| Seventh | .01850 | .01412 | .01430 |
| Paired | .09210 | .08687 | .08796 |
| Hold | .22970 | .18308 | .18413 |
| Continue step | .01749 | .01748 | .01751 |

The full fit improved four outcomes relative to the constant baseline. The tenor and continuation estimates did slightly worse. Immediate harmony produced a smaller error on five of the six targets, so these held-out works provide little support for predicting the detailed choices from extra context alone. A separate leave-one-work-out run in the report rotates all five works through the test position. Its forecasts appear as out_of_work. Only works 001–003 supply the shipped weights. The same seven players occur across works. This split measures transfer to other scores by those players.

Run `python3 -B players16.py` to rebuild from the bundled data and `python3 -B players16.py --test` for positive and negative fixtures. Two runs on this machine reproduced identical model and report hashes. At runtime `players16.predict(sl, i)` takes the whole sequence of figure slots and the index of the arriving slot, beginning with 1 for the transition from slot 0.
