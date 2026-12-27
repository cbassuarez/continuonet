# A remembered release changes the singing line

In a G minor exercise the top G sounded across a change of bass or was
struck again by a different finger. The difference came from hiding one
performed observation sixteen bass attacks earlier. Both performances had
the same 111 earlier contacts and finger assignments through the first
differing lift. This is evidence of causal reach under a specified memory
intervention. It establishes neither listener preference nor a general
improvement.

## Method

[The plan](PLAN.md) fixes three original exercises and records the additional
G minor search after the initial sixteen-attack test produced no change.
The [carry fit](../../carry/README.md) supplies a joint distribution over
held keys. Its older context had better average subset loss on work five
but reduced top-choice accuracy. Two of seven musicians lost, and the earlier
whole-player experiment increased several unwanted patterns. This study
uses those weights unchanged. The [credits](../../../player/SOURCES.md) and
[terms](../../../player/ACoRD-LICENSE.txt) apply.

[The hook](recall24.py) runs inside the single player's feedback loop after
local repairs. It can address one zero-based event per performance. Only a
stable, free right-hand pitch with the same position in the two proposed
grips is eligible. A joint prediction is marginalized to that one pitch.
Mandatory motions, intricate figures, ornaments, pending orders and
cadential constraints keep priority. A changed lift has to pass the solver's
next-entry reservation. Every observed contact is resolved using the
following attack. The recent window and up to eight older observations
within thirty bass attacks are selected before one specified observation
is hidden. Its removal cannot admit a replacement. The draw is indexed by
seed and slot, with hold chosen above one minus the predicted probability.
No instruction means no change.

A final check rebuilds all participating observations from emitted MIDI
and rejects stale decisions. The paired test additionally requires an actual
new attack in the short arm while the other key is still down. It checks
the score, current features, draw, earlier tempo and executed contacts,
clipped finger assignments including transfers, the destination grip,
registration and MR09. It rechecks figures, bass, counterpoint, keys and
physical witnesses. Unconstrained feedback can then diverge. In a second
test, both arms receive the baseline tempo and left-hand proposals before
the solver and must preserve the complete clock and left-hand performance.
Replaying these constraints without a memory decision must give the
identical baseline MIDI.

## Search results

| Panel | Seeds | Eligible 8 | Crossed 8 | Verified 8 | Eligible 16 | Crossed 16 | Verified 16 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Initial C, G minor and F | 48 | 56 | 3 | 3 | 12 | 0 | 0 |
| G minor extension | 48 | 39 | 3 | 1 | 18 | 1 | 1 |
| Total | 96 | 95 | 6 | 4 | 30 | 1 | 1 |

All 96 passive traces matched baseline MIDI. Every crossing was attempted
with both natural and fixed controls at the original seed. Seed 240822
changed an earlier finger despite matching earlier sound. Seed 240846
changed MR09 under natural feedback and yielded no timely contrasting
reattack under matched controls. Both are excluded. Ground seed 240809
passed at event 12. A single chord, absent cue, moving figure and both
thirds on the G arrival yielded unchanged controls. Deliberately corrupting
an earlier performed observation triggered rejection.

With natural feedback on C seed 240803 the hidden arm produced nine
scalar runs and one isolated group of five against eight runs and zero
groups. The two matched arms each had eight runs and zero groups. Later
grips diverged on this case even with fixed controls. The four other verified
pairs tied on these screens. None of the verified arms had a sub-60 ms
contact followed by more than 100 ms in its inferred line or before the
next right-hand attack. Keep the intervention diagnostic. The sample is a
search for switches with shared exercises and no independent quality test.

## Reproduce

From the repository root run the following with the frozen R023 archive.

~~~sh
.venv/bin/python -IB pretrain/round024/recall/check.py
~~~

The harness verifies archive hashes and inserts the one hook at the
same point in the archived player's call to its superclass. The integrated
R024 build embeds it directly. [Measurements](measurements.json) include
both arms in full-then-hidden order, note and finger witnesses, MIDI hashes
and rejection reasons. The complete opportunity census is written to
`local/round024/recall/results.json`.

In the R024 package these are the two original controls. Each uses three
statements in 4/4 at 84 bpm with microtiming, and only the visibility of
one earlier observation varies.

~~~python
import reader

examples = [
    dict(text='C3*2 A2*2 | F2*2 D3*2 | G2*2 E3*2 | A2*2 F3*2',
         key='C', finish='C3*4', seed=240805, event=17, lag=8),
    dict(text='G2*2 A2*2 | Bb2*2 G2*2 | C3*2 D3:#*2 | G2*2 F2*2',
         key='Gm', finish='G2*4', seed=240854, florid=.5, event=19, lag=16),
]
for example in examples:
    cfg = example.copy()
    cue = dict(event=cfg.pop('event'), lag=cfg.pop('lag'))
    for hide in (False, True):
        p = reader.round024(**cfg, meter=4, passes=3, bpm=84, timing='micro',
                            remember=dict(cue, hide=hide))
        data = reader.verified24(p)
~~~

* **C, seed 240805.** On event 9, C4 and A4 had stayed down. At event
  17, keeping or hiding this observation gave hold probabilities 0.309335
  and 0.223882 with draw 0.716300. The inner C5 under finger 2 began on
  tick 30764 and lasted until 36480 with full memory. Hiding the observation
  led to a lift at 34366 and a new attack at 35906. The first natural tempo
  difference came at 34560. The left hand diverged later in natural playback.
* **G minor, seed 240854.** A G5 had lifted at event 3. At event 19, keeping
  or hiding that observation gave probabilities 0.154872 and 0.233933 with
  draw 0.817242. Under full memory finger 5 released the top G at 38220
  and finger 4 returned at 38577. With the observation hidden, finger 5
  held G from 36506 through 40090. The entire left hand and sequence of
  grips agreed. Natural tempos first diverged at 40320 after the held
  note ended.

In each example the 111 earlier contacts and all 111 earlier finger
assignments agree through the first differing lift. Timing is in ticks at
960 ticks per quarter. Only MIDI-level behavior was evaluated.
