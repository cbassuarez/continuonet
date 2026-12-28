# When does the figure start with an attack?

## Question fixed before fitting

I want the viol to distinguish two sounded attacks from leaving the upper string and returning to it. Preserve the underlying bass, the existing equal alternative and the one-quarter budget. Once a player has planned the pitches and decided whether the first interval sounds, it can use that information along with the meter and starting phase. It cannot know the end of a played note, the next observed gap or the actual elapsed tempo. I will use those written spans for labels only. The question is conditional on choosing either 1:1 or 3:1. The study gives no rate for deciding to play a figure in the first place.

The first competing explanation is the distribution of meters and beat positions. A second is a prolific movement dominating the counts. Test the first against the current metrical prediction, and give each title equal evaluation weight inside its collection. Separate repeated pitches from changed pitches. Leave the amount of subdivision and any dance exceptions for further study. Neither follows from the timing of an already chosen pair.

Use the same MR05 written rows and collections as [the larger cell study](CELLS.md). The existing reserved collections have been used for diagnostics. Keep them outside the fit, including all calibration. Use one fixed fit with no tuning. Predict each training collection using the metrical counts from the other training collections to supply calibration offsets. Fit an adjustment per action, then a separate rival split by whether the two written pitch sets agree. Compare with a constant per action, the current meter-only and meter-plus-phase models, and shuffled pitch identity. Keep a sensitivity for starts at least half a quarter into the bar, as required by the current final-quarter gesture.

For each action and pitch relation, require the split fit to beat the current phase model, action-only adjustment, constant and shuffled control on average and to beat the phase model in a strict majority of represented held collections. Require at least three collections with each outcome in both splits. Treat anything weaker as a failure for that action. Check that the emitted gesture really has the same attacks as its labels before recommending a playback change. No model will be mounted by this experiment.

The new single-course return moves a third to an available harmony pitch and back. Report the adjacent pair separated by a third and the still narrower return to the preceding pitch as descriptive subsets. They do not choose the fitted adjustment. Use fixed seed 42017 for the training-only shuffle inside each title and action. Use one unit of mass per title for calibration with a standard normal prior on each log-odds adjustment and half a title per outcome for the constant. No hyperparameter search.

## Finding

The distinction matters to the actual instrument. On a two-second host split over its final second, the upper contact of a double stop ceases at 1 s. A 3:1 request gives only one subsequent onset, at 1.75 s. A return on a single string sounds at **both** 1 s and 1.75 s. The same check with an equal split gives 1.5 s for the final onset. The undivided single course has no attacks in that interval. [The check](fit_attacks.py) reads the actual scheduled notes from [the hand](viol_gesture.py) before audio rendering. It tests what the scheduler can do under both requests, independently of how often the player asks.

For the written comparison, take adjacent fresh upper attacks in one track, measure, ending, segment and voice. Reject uncertain ties, carried pitches, tied continuations, an overlong hold, overlaps, inconsistent beat positions and overfull spans. A contiguous pair must fill exactly one quarter. For a gap, start at the preceding attack's written end and count the gap plus the returning note. Exclude intervening grace annotations on that boundary. This is only an inferred silence in that voice. It gives no assurance that another voice sustained the same bass. Compare 1:1 and 3:1 only, and test whether the two pitch sets agree. Repeats and changed notes have the same onset budget within each action.

The last quarter of a host lasting at least 1.5 quarters cannot start earlier than beat offset 0.5 within that bar. The “later” subset imposes this necessary condition. It does not test clock budget, finger motion or harmony. A third is two single pitches three or four semitones apart. For a return the preceding adjacent note must also be a clear, single note lasting at least half a quarter, ending at the first attack and having the same pitch as the second.

Each cell in the next table gives held negative log probability in nats, averaged within title then equally over titles in each represented collection and finally over collections. Counts give dotted occurrences divided by all eligible cells. The meter and phase columns use depths 2 and 4 of the existing fit. Action adjusts the phase log odds separately for pairs and gaps. Split estimates separate offsets for same and changed pitch sets. Shuffled breaks this association in training. Constant is the title-balanced rate for the action.

| Window | Train | Held | Constant | Meter | Phase | Action | Split | Shuffled |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All sounded pairs | 571/3656 | 258/1171 | .59083 | .57963 | .52953 | .51412 | .51774 | .51419 |
| Later, pitches change | 413/2778 | 186/857 | .62589 | .61363 | .54947 | .52952 | .53307 | .52999 |
| Later, pitches repeat | 36/133 | 7/19 | .76769 | .63453 | .54260 | .53134 | .61542 | .52999 |
| Later third | 6/285 | 6/104 | .35473 | .39676 | .45101 | .49512 | .48520 | .49371 |
| Later third returning | 0/26 | 0/12 | .24974 | .26670 | .36479 | .43730 | .42137 | .43505 |
| All gaps | 12/108 | 6/24 | .62127 | .61712 | .62954 | .62843 | .62498 | .62509 |
| Gap, same pitches | 0/31 | 1/8 | .45246 | .54053 | .58231 | .58832 | .64725 | .64589 |

The split fit fails the predeclared check. It improved upon phase alone for later changed-note pairs in all five collections, but the action adjustment and shuffled control both did better. For thirds and third returns the split adjustment did worse than phase in every collection. Only c11 and Parnasse supplied a held dotted third, five and one respectively. The 26 training returns come from ten titles, the 12 held returns from seven. Every held collection contains at least one return. For same-pitch gaps, c11 supplies a dotted example absent throughout training. The results do not support transferring an ordinary pair rate to a lift. Keep an even rejoin as a conservative playing choice and avoid inferring a prohibition.

## Reproduce

Run `.venv/bin/python -IB pretrain/instrument_practice/fit_attacks.py`. The [aggregate output](attacks.json) includes training offsets, title and collection support, the contact check, per-collection losses and input digests. The incumbent table is reconstructed independently and checked against `rhythm.json` before fitting. The saved fit is read back before scoring. Concerts 11–14 and Parnasse stay outside training. Earlier studies examined these works. The eighth prelude remains excluded.

This adaptation uses only the local MR05 [written upper-voice rows](../../local/rhythm/micro-05/score/README.md), from DCMLab's Couperin [keyboard studies](https://doi.org/10.5281/zenodo.14984598) and [concert collections](https://doi.org/10.5281/zenodo.15027239) by Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. Preserve the [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) notice in the source READMEs and the CC BY-NC 4.0 citation notice. These observations describe written upper voices. They cannot identify deliberate continuo diminutions, bowing or a preferred sound.
