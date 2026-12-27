# An earlier stroke and the next return

[Plan](PLAN.md) · [Source, strokes and controls](cue27.py) · [Counts and matched examples](results.json) · [Paired checks](audit.py)

**One changed upper strike pattern increased the later correction. No tested later entry draw switched.** In 64 takes, 239 eligible return comparisons pointed to 211 distinct earlier sites. The native grip screen retained 49 right-hand stroke requests. Of 32 verified strokes, four preserved the old activity flag and 28 changed it from zero to one. All 28 changes came from the stepwise exercise. All preserved intervening MIDI and the left hand. Twenty-six also preserved every finger outside the altered grip.

All 34 corresponding returns showed a larger full correction and exactly matched controls. Two comparisons involved a subsequent change of fingering. The table retains only the 32 with every outside finger fixed. Multiple strokes on one site, and multiple later returns for a stroke, are dependent comparisons.

| Prior event distance | Strict comparisons | Distinct later sites | Median logit increase | Range | Possible draw changes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 8 | 21 | 11 | .13382 | .09666–.17084 | 0 |
| 16 | 11 | 6 | .10663 | .05425–.11146 | 0 |

On the stepwise exercise, seed 25126, the crush at zero-based event 3 raised the correction at 11 from .39884 to .56967, and at 19 from 1.05786 to 1.16453. Both gate winners stayed unchanged. The fixed panel shows memory of the early attack pattern in the model's numerical state. It supplies no example of a later audible change attributable to this edit.

## Method

The assay uses the original R026 stepwise and long exercises with seeds 25121–25152, three passes each and the same appended close. All music here is from project exercises. Verify the local R027 package against its manifest. On each ordinary take, independently request a trace and require identical source MIDI and fingering. Only free, recurring entries in that trace can be targets.

At each corresponding earlier event, try the archived right-hand strokes under the native grip screen and full verification. Omit redistribution because it would change the left hand. Decode the verified ordinary and edited takes. Require identical tempo maps, bass, registration, other hand, and MIDI attacks and releases outside the selected right-hand interval. Exclude any changed right strike held into a later interval. Count stronger matches with every finger assignment outside that interval fixed. A case with unchanged activity is a negative control. Activity requires an upper attack at least four semitones above the bass and at MIDI 48 or higher between the later of 145 ms or 20% of the bass span and the 80% cutoff.

Rebuild both histories from emitted MIDI using the sealed observation code. Require one changed flag and equality of every written and timing input. The last four events are unchanged. Recent-only, timing-only, earlier-muted and selected-cue-muted corrections must each agree exactly across the two takes. The full correction is the learned logit difference between ornament and plain. Compare the later recorded gate under each correction by reusing the same three Gumbel draws. Bound every reported base probability by ±0.000006 to cover rounding to five places. Count any possible winner change within these bounds. This isolates a recurrent contribution with all other gate inputs held fixed. The later decision was never played with the earlier edit fed back into a live solve.

~~~sh
.venv/bin/python -IB pretrain/round027/earlier/cue27.py
.venv/bin/python -IB pretrain/round027/earlier/audit.py
~~~

## Follow-up on one ground

The [larger screen](LONGER.md) kept the same 2/2 steps and counted 512 new draws. Across 3,543 lag-specific opportunities, 306 passed the earlier grip screen for at least one right-hand stroke. Swapping the old binary activity between its only two possible values could not change the later sampled option in any of the 306, even allowing for rounded probabilities. As a result, no further actual strokes qualified for replay. The first panel tested legal, verified changes. This second panel bounds sensitivity under the fixed recorded gate. Neither exercise measures what would happen if a newly played first statement also changed later hands, tempo or subsequent context.

The [6/8 single-cue experiment](../README.md#listen) asks a separate question. Hiding an old observation can change attack timing, including when an attempted ornament is ultimately played plain. A tested legal intervention in a prior grip remains a higher bar.

~~~sh
.venv/bin/python -IB pretrain/round027/earlier/extend.py 3
~~~

[Counts](extend.json) · [Draw bound](extend.py)
