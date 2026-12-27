# R024 · A roll around a sounding key

Six opt-in keyboard demonstrations. A single call intervenes in at most one full bass event of an existing guarded performance. The shapes and conspicuous timings are editorial. There is no style classifier, period attribution, learned gesture preference, human vote or promotion. The ascending and descending held forms extend the existing R022 single-sweep vocabulary. The alternating form is a keyboard analogy to repeated brushes.

### What changed

On 96 distinct reference performances, 143 of 576 active requests produced verified changed MIDI. All 433 declines and 96 off controls retained identical MIDI, physical witnesses and performance ledgers. Each request starts from the untouched reading. These are paired attempts across six editorial studies, eight seeds (24931 through 24938) and two instruments. The repeated use of one performance by six arms makes these counts dependent.

| Request | Organ | Harpsichord | Observed in the decoded MIDI |
| --- | ---: | ---: | --- |
| held_up | 8 | 7 | Two new keys rise around a continuously held key |
| held_down | 9 | 7 | Two new keys descend with the identical carry rule |
| crush | 20 | 22 | An extra diatonic semitone neighbour overlaps its destination by 41.2–42.5 ms |
| passing | 13 | 16 | The source lifts, one dissonant scale step passes, then its destination starts 8.3–9.6 ms after release. The source returns as harmony |
| alternate | 12 | 16 | Three sweeps in up, down and up order. Full lifts of 87.6–95.4 ms. Six extra strikes |
| redistribute | 8 | 5 | One lowest upper tone moves to the left hand. Each accepted reach was an octave above the bass |

Both directions worked at the same cut in 14 readings. Seven kept an inner key between the two fresh keys. The two fresh attacks were separated by 172.6–173.7 ms. An independent native sonority check classified all accepted passing steps as passing. The rapid study admitted zero alternate sweeps. Two redistribution attempts failed to preserve the earlier fingering. One downward spread failed the existing physical key audit. Small measured travel margins elsewhere in a phrase remain advisory. A verified witness supplies one feasible fingering under this solver's constraints. No claim about a particular keyboard mechanism or listener perception follows.

The [plan](PLAN.md) was written before the study. After a first pass, a 35 ms minimum change to at least one original onset was added to the arms that keep the same number of keys. That review excluded two upward rolls and one redistribution. The smallest retained maximum shift was 100.1 ms for held rolls and 44.7 ms for redistribution. This is an explicit engineering contrast, chosen after inspection. [Results](results.json) give the final rerun, measured examples, all refusal counts before the first success or terminal decline, and the hash of the complete ignored log.

### Reproduce

Run `.venv/bin/python -B pretrain/round024/strokes/test_strokes24.py` and `.venv/bin/python -B pretrain/round024/strokes/panel.py` from the checkout. Each verifies the pinned archive and every manifest entry in a fresh isolated folder. The 61 controls include omitted slots, a divided figure, an actual cadence, off controls, dropped movements or carries, stale labels, altered contacts and fingers, native one-way and two-stroke controls, replay, independent integration of emitted tempo, and JSON round trips. No audio is loaded.

In the same process as the archived reader, make this folder importable and use the existing module directly.

```python
import reader, strokes24
p = reader.chains(text='C3*4 | A2*4 | F3*4 | D3*4 | G3*4 | E3*4 | F3*4 | G3*4 | C3*4',
                  key='C', meter=4, bpm=78, closing='key', school='continuo', timing='auto',
                  seed=24934, instrument='harpsichord', study=dict(mode='reference'))
q = strokes24.apply(p, 'held_down', event=5)
data = strokes24.verify(q)
log = q['strokes24']
ledger = reader.performance(q)
```

The same cue supports `held_up`. Organ seed 24932 at event 6 on the same bass supports each of the other four modes. The event is the zero-based bass index. Omitting it tries written slots in order and stops at the first compatible one. An explicit index confines the offer to that event. The default is `off`. Untreated reference and cadence readings only. A single previous explicit intervention or memory request blocks stacking.

### Guard and evidence

The timing map, written bass, registration, fixed slots, all existing left additions and all original final releases are preserved. Divided figures, omitted, cadential and protected slots, conflicting gestures, incoming resolution obligations and newly attacked notes that would carry into a later slot are excluded. A held stroke requires a pre-existing MIDI contact across the spread. Every earlier finger assignment, including all planned transfers on a sounding key, is pinned. A new continuous fingering is checked against both hands. Twelve redistributions and one crush needed different fingers on some otherwise unchanged contacts at or after the cut. The left-hand support retains the original guide rank in the comparison. Its voice is left unknown by the common ledger when there is no independent right-hand rank witness.

The complete native MR06, MR09, figure, reset, coverage, preparation and omission guards are retained. Candidate failures preserve the source. `reader.verified24` seals MIDI and the nested `round024.strokes24` evidence. `strokes24.verify` also checks the convenient top-level alias, event table, MR06 checks and actual timing observations against `reader.performance`. `change.observed.cue_ms` is elapsed MIDI time before the entry. Attack and release values are relative to that cue, with no sample playback lead-in. Negative onset means the key was already down. Positive overlap means concurrent keys. Negative overlap means a gap.

The original planning decisions, including the original cadence details, remain pre-intervention evidence. The changed slot's former hearing is archived as `prior_hearing`, its voice and strike rows are re-read, and movement diagnostics and the final ledger are recomputed. No later decision is presented as conditioned on a post-solve gesture.
