# The same player at the same written note

**All seven players were more likely to add a fresh upper pitch in the
longer take** of the same written bass span, averaged within each of the
two reserved works. The difference was 6.69 percentage points for ACoRD
004 and 6.64 for 005. The evidence weakens when the player must decide
in advance. The corresponding contrasts using only earlier pace were
0.56 and 3.43 points, positive for five players in each work.

**Hold the predictor outside playback.** The model with estimated time
helped against a model of practice and recent movement. On 004 a simple
prediction of no difference between takes did a little better. That
fails the [decision fixed before measurement](within_time_plan.md).
The study fits differences for diagnosis only. It supplies no new weights
to the reader, player or audio engine.

## What changed at a fixed score location

Each comparison fixes musician, piece and exact bass attack, including
its nominal length, meter position, figures and surrounding score. Compare
every pair of available takes. For the following contrasts, label the
longer one using either the measured or projected interval and subtract
the shorter take's movement indicator. Equal lengths have no ordering.
Equal outcomes stay in the calculation. Average over pairs within a
location, then locations per player, then players. All entries are
percentage points.

| Observation | 004 measured | 005 measured | 004 projected | 005 projected |
| --- | ---: | ---: | ---: | ---: |
| New upper pitch class | +6.69 | +6.64 | +0.56 | +3.43 |
| Middle 20–80% of the interval | +4.47 | +5.26 | +1.02 | +2.81 |
| Zero or one written figure group | +6.59 | +7.18 | +1.11 | +3.83 |
| One manually aligned take in pair | +6.67 | +8.71 | +0.43 | +5.32 |
| A repeated upper key | +3.78 | +3.24 | +0.30 | +1.20 |

The measured comparison uses 6,011 ordered pairs on 004 and 8,755 on
005. Individual player differences range from +2.87 to +13.44 points
on 004 and +1.83 to +10.99 on 005. The projected comparison uses 5,527
and 8,600 ordered pairs. Its player ranges cross zero. Among unequal
projected durations, the median longer-to-shorter ratios were 1.061
and 1.074. Five takes cannot provide many independent tempo contrasts.
The same seven musicians play all the pieces.

The primary target requires a fresh non-bass pitch class in an upper
register, absent earlier in the span. A different upper class must
already have sounded at least 45 ms earlier. Include notes held through
the opening. Count attacks from 170 ms after the bass to 80 ms before
the next written bass. An octave duplication and a solitary late entry
cannot qualify. This reduces the effect of spreading the initial chord.
A slowly spread chord, another voice entering, or a written resolution
can still qualify. A new pitch does not identify a particular ornament.
The repeated-key control can coexist with a new pitch. Its positive
association suggests that extra time also accompanies more general
activity.

## Forecast test

The previous estimate uses a median over up to eight verified preceding
intervals, omitting the adjacent one so that the current attack time
cannot enter its duration. The estimate starts at 750 ms per quarter.
The controls are recent movement over the same earlier intervals, an
indicator of missing history and a linear take index. The displaced
control rotates the earlier estimate across available takes of the same
note. Hindsight uses the actual current interval and is unavailable for
prediction.

The fit on works 001–003 associates a 10% increase in projected time
with about 0.9 percentage points more movement at equal control values.
This slope is a paired estimate. It cannot predict an absolute
probability at a new location.

Mean squared error for the difference of two binary outcomes follows.
Lower is better. The first three rows are in-sample. All paired
observations, including equal durations and equal outcomes, enter here.

| Work | Pairs | Zero | Controls | Clock only | Controls + clock | Displaced | Hindsight |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 001 | 5,598 | .107526 | .106418 | .106160 | .105816 | .106423 | .102989 |
| 002 | 7,402 | .191434 | .190928 | .191361 | .190854 | .190892 | .186337 |
| 003 | 5,372 | .052083 | .051964 | .052074 | .051934 | .051980 | .050219 |
| 004 | 6,015 | .210318 | .210784 | .210264 | .210543 | .210824 | .204890 |
| 005 | 8,765 | .176247 | .172336 | .174219 | .170900 | .172624 | .165754 |

The earlier clock did forecast elapsed-time differences. For the log
base two duration ratio, adding it reduced squared error from .18381
to .17718 on 004 and from .22038 to .16638 on 005. For the movement
target, five players in each work had lower error than controls alone.
The clock alone reduces error on 004 by only .000054 relative to
predicting zero change. Selecting it after seeing the diagnostic
would require a new independent test.

## Limits and follow-up

The archive README documents repeated performances without specifying
randomized tempo assignments. The measured interval could lengthen to
accommodate a gesture already chosen by the player. Fixed margins give
slower performances a longer detection window. The proportional check
retains a positive contrast, but neither comparison establishes the
direction of cause. Written value cannot vary within the matched note,
so this diagnostic cannot estimate a separate effect of nominal length.

A later controlled comparison could vary the planned pace while holding
the bass text, opening grip and seed constant. Log **accepted** new pitches,
simple renewals, preserved figures and quiet outcomes separately. Include
short notes and sparse passages. The current results offer no basis for
mandating a new pitch or fitting a universal increase.

## Coverage and reproduction

There were 18,235 written inter-attack intervals and 175 unbounded final
notes. Exclude 630 intervals crossing a written bass rest and 602 with
at least one unverified anchor. All 17,003 remaining spans enter the observation
table, including 283 with no qualifying upper contact, 655 no longer than
250 ms and 881 outside 160–2,500 ms per quarter. The latter can include
alignment errors. Seven observations lack any matched take. Of 33,152
pairs across all works, 28,033 have equal movement outcomes and 23,712
have no movement on either side. These are overlapping comparisons.

The archive has one manual bass alignment per player and work, 35 in
total. All matched by index. The other 140 use the existing automatic
alignments, computed offline. Earlier studies inspected the two reserved
works. They are diagnostics for this fixed fit. No independent listening
or new data collection occurred.

[Code](within_time.py) · [Coverage, weights, player contrasts and all losses](within_time.json)

Run from the project root with
`OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -IB pretrain/instrument_practice/within_time.py`.
Repeated runs yielded SHA-256
`d253aba4b228f7c761fdb410719dcd827d1639755242b7866c3d38e2dd68de83`.
The script checks source hashes, artificial cases, forecast invariance
to current duration and agreement with an independent nested mean.

Source and adaptation credit to Adam Štefunko, Suhit Chiruthapudi,
Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025),
[ACoRD](https://hdl.handle.net/11234/1-5963), LINDAT/CLARIAH-CZ,
Charles University. The contrasts and fitted estimates derive from aligned
MIDI and score intervals under [CC BY-NC-SA 4.0](../../player/ACoRD-LICENSE.txt).
See [project credits](../../player/SOURCES.md).
