# R022 · Approaching the next clause

**Local research checkpoint.** The [lab](../../dev/README.md) runs the site controls, sampler and staff on the same playing. The study has a native R021 parent and an independent browser reference. There was no release change or listener vote. The [plan](PLAN.md) and [integration results](integration.json) record the controlled comparisons.

## What to listen for

Over A♭ with G, C and F, keep G depressed. At the change to **G in the bass**, let C fall to B♮ or B♭ and F descend to D. C minor remains the home key. With seed 71102 the [original](http://127.0.0.1:8767/labs/continuonet/?example=major&study=reference) divides the C line. In the [major](http://127.0.0.1:8767/labs/continuonet/?example=major) and [minor](http://127.0.0.1:8767/labs/continuonet/?example=minor) trials the activity passes to F. The changed phrase actually uses fewer attacks. This is a choice of line, with no automatic increase in density.

In [the eight-bar study](http://127.0.0.1:8767/labs/continuonet/?study=choose&seed=3#k=C&m=4%2F4&n=1&q=80&i=harpsichord&r=mixed&e=1&t=micro&c=key&b=C3*4+%7C+F3*4+%7C+G3*4+%7C+C3*4+%7C+A2*4+%7C+D3*4+%7C+G2*4+%7C+C3*4), listen when the bass leaves C for A at bar five. The new hand position is 13½ semitones lower by the midpoint of the outer keys. The hand clears for 78 ms. A [nearby version](http://127.0.0.1:8767/labs/continuonet/?study=near&seed=3#k=C&m=4%2F4&n=1&q=80&i=harpsichord&r=mixed&e=1&t=micro&c=key&b=C3*4+%7C+F3*4+%7C+G3*4+%7C+C3*4+%7C+A2*4+%7C+D3*4+%7C+G2*4+%7C+C3*4) uses the same written bass, left hand and tempo. The marked clause and proposed register are experimental inputs. The choice to move is sampled.

## What reached the player

| Study | Finding | Decision |
| --- | --- | --- |
| [Cadence and ornaments](cadence/README.md) | Pretraining on 94,470 written voice pairs and adapting on 26,805 semitone pairs reduced work-averaged test log loss from .584 for the clock to .326. The adapted model won in 60 of 63 reused work groups. | Run the bounded voice preference on eligible descending-semitone arrivals. The narrow rising-sixth test favored semitone-only training. Only two of 33 native examples changed, both at one seed. |
| [Moving between grips](movement/README.md) | The last two completed moves reduced held-work loss from .34034 to .33331 over current grip alone. Five of seven players improved. A longer recurrent history missed the development criterion. | `choose` uses the recent floating-point model. `cross` assumes a register change is requested and uses the smaller int8 current-grip fit. |
| [Written pulse and endings](meter/README.md) | Across 51,907 windows from 97 work groups, the immediate approach and arrival gained against downbeat alone. Earlier preparation and structural stops regressed. Combined external loss .43591 exceeded .42728 for duration and motion. | Retain written grouping, preparation, approach, arrival, repeat and stop in the trace. Hold learned timing changes. A marked stop alone implies no harmonic cadence. |
| [Rolls, strokes and dance](gesture/README.md) | The direction fit saw only six descending training sweeps. A normalized recording classifier assigned every held example to chaconne. A score advantage depended on a single sicilienne. | Keep up, down and down–up explicit. Leave automatic gestures and dance differences to further evidence. The return stroke is guitar-inspired. |
| [Capacity and arithmetic](scale/README.md) | Increasing independent training groups from 3 to 25 to 247 helped. At 247 groups the 923-parameter model beat its 10× and 100× variants. Repeating three works to full size overfit. | Keep the small fit. Int8 gradient transport retains floating arithmetic and optimizer state. At inference the four precision variants agreed on all 33 played endings despite changed probabilities. |

The previous [floridity contrast](../specials/divisions/contrast/README.md), [historical examples](../specials/EXAMPLES.md) and [left-hand study](../specials/left/README.md) remain separate. A simple approach such as 3.12 retains the direct rising sixth. A held seventh in a simultaneous 763 and a moving 7–6 call for different treatment. The minor third must be specified by the harmony. The native tests preserve left contacts, including ornaments already in the parent. No new left-hand ornament policy has been accepted.

## How the hand reaches the next clause

At one marked bass, search the remaining voicings for the requested direction, retaining the pitch classes and every earlier structural key. Reject a changed obligation, parallel, impossible key reset or fingering. Try a regular shift, a two-key arrival protecting the top line and required pitches, and a short upper-hand release. Apply proposals before committing the hand, then feed the executed contacts to the player. Compare the emitted MIDI to the original left hand, clock and earlier attacks. A release may move within 160 ms before the join. An outgoing continuation can veto the change.

The original [panel](panel.py) covered 64 seeds. One reference failed, at 40. A preliminary fresh-attack screen found 53 nearby transitions and missed ten held or staggered cases. The final contact measurement supported all 63, every one nearby. There is no observed rate of spontaneous distant motion to estimate here. The separate register stress test produced the following.

| Request | Verified | What actually sounded |
| --- | ---: | --- |
| Shift register | 40 | 17 light, 20 with a breath, 3 full |
| Two keys | 8 | 5 also had a breath. Four differed from the regular shift. |
| Short release | 28 | 27 had a regular shift for comparison. Sixteen of those differed. |

In [the full choice replay](choices.json), each observed class gets at most one proposal. With the nearby option present, the player stayed near 62 times and took a breath once, at seed 3. With a crossing requested it moved on 41 of 63 and retained the original on 22. Only seven crossings offered multiple distinct distant strategies. In the D minor demonstration at seed 6 the lighter arrival removes one key while keeping the same 146 ms release. The explicit breath **shortens** that gap to 78 ms. These are engineering examples, and the offering rate still limits the learned decision.

## Reproduce

Use the environment and private parent described in the [lab instructions](../../dev/README.md). The five study pages contain their own fits, controls, exclusions, sources and licenses. Work partitions were reused. The [bank census](gesture/inventory.json) found substantial overlap with earlier data. No independent tenfold sample expansion is claimed. The next data priority is matched, rights-cleared dance movements and more measured distant joins and downward rolls from independent players.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round022
trial=$(.venv/bin/python -B "$D/build.py")
.venv/bin/python -B "$D/check_travel.py"
.venv/bin/python -B "$D/check_bundle.py"
.venv/bin/python -B "$D/check_choices.py"
.venv/bin/python -IB "$D/scale/replay.py" "$trial"
~~~

The build stages a private copy, adds one worker entry and packages inference modules and selected weights. It writes the tree and ZIP under `local/round022/`. The integrated check extracts all 283 files to a temporary directory, verifies their manifest and compares against a second process using the separate native parent. It includes fresh G major and three-pass E minor controls, explicit gestures, a deliberately modified MIDI event and an invalid join. Both fresh controls matched the parent, with two returns and a final stop in the three-pass example.

From the unpacked root with NumPy installed

~~~python
import reader
p = reader.round022("C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2",
    key="Cm", meter=4, seed=71102, bpm=76, passes=1, timing="micro",
    instrument="harpsichord", closing="key", study={"mode":"cadence"})
midi = reader.verified22(p)
trace = p["round022"]
~~~

The Python study defaults to `reference`. Supply exactly one change per reading. Use `event=4` inside the study dictionary for the fifth bass in a movement experiment. The UI numbers bass notes from one. Retain the [player notices](../../player/SOURCES.md), [ACoRD terms](../../player/ACoRD-LICENSE.txt) and source-specific dataset credits. The private checkpoint is for local research.
