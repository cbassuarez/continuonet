# Bringing a key back over a sounding bass

## Decision before extraction

> I want the hand to choose which pitch of a grip to sound again when
> the bass continues, preserving the option to leave the grip alone.
> It knows the initial pitches, their order and relative register,
> the written value and how long it has waited. Learn the first return
> from repeated takes of ACoRD 001–003. Compare with choosing by rank
> alone or treating all upper keys alike on 004 and 005. If a richer
> fit loses to either in either work, retain counts only. I would
> listen for an inner voice refreshing a chord without taking the tune.

There are three distinct choices. The first renewed key can be identified
by its exact pitch, though a melodic return can look like a renewed chord.
Restrict this choice to the very first interior group. The time to wait
could be estimated from observed inter-attack time, but the amount of
time a bass was held is only known afterward. The release of a repeated
key may vary with its placement, but an approaching bass shortens the
available space. Describe these last two without predicting them.

## Fixed screen

* Read only the local ACoRD score, keyboard MIDI and existing alignments
  pinned by [within_time](within_time.py). Keep works 001–003 for training,
  004 and 005 separate for diagnosis. These works have been inspected
  previously and share seven players. Recheck the manual links. Require
  adjacent written bass notes without rests, verified in order. Keep all
  such notes in coverage, including missing grips and insufficient time.
* An upper pitch is at least seven semitones above the bass and at
  least MIDI 48, including octave support. The grip includes held pitches
  sounding at the bass and attacks through its first 120 ms. Ignore
  contacts shorter than 25 ms. Group starts within 45 ms. Search from
  170 ms after the bass to 80 ms before its successor, stopping earlier
  at actual bass release or another strike at or below the bass. Treat
  pitches in the intervening 50 ms between grip and search as ambiguous
  and report them separately. No decision can use a later release.
* Primary screen uses a single written figure group or none, a visible
  grip, a usable search window and a clear boundary. Retain silent
  windows. Describe the first interior group as only original pitches,
  only new ones or both. Exact keys distinguish an octave displacement.
  Compare single-key returns and simultaneous renewals, including full
  grips. Report timing and key-down length by observed placement in the
  written bass interval. These measurements do not supply future timing
  to a predictor. Also count complete unbroken long holds of at least
  1.38 s and two written quarters, and controls with multiple figures.
* The choice model sees one returning pitch in the first group and at
  least two initial pitches. It predicts a key offered for later
  physical checks. It cannot infer finger availability or assert that
  a renewal should occur. Require at least 40 training examples and ten
  examples from at least three players and five locations in each
  diagnostic work for a predictive claim. Report all counts even if
  coverage fails.
* Compare uniform, top and bottom preferences (4:1 weight), learned
  top/bottom rank, richer conditional choice and shuffled destinations.
  Use a multinomial logit over the actual grip with equal total training
  weight per work, then per player, and ridge .01 on the average loss.
  Use 24 Newton steps and seed 71773 for shuffling choices within grip
  size. Additional features describe octave support, thirds and fifths,
  register, previous carry, relative attack order, top and bottom rank
  times written value and wait to date. Require lower mean log loss
  than every rival in both works. No change to the reader or audio,
  no retraining on the diagnostic works and no promotion from a score
  comparison alone.

## Result

**Hold the ranking model.** In the two reserved works, an exact return
to the opening grip was usually a single pitch. Most of these returns
left the original pitch collection intact for the remainder of the
screened interval. The fitted choice of which pitch to bring back
transferred poorly. A uniform choice over all initial pitches scored
better in both works. That comparison ignores physical availability.

### What the players did

Numbers below count bass intervals pooled across takes, with zero or
one written figure group. Each column except the last two describes
the first interior group. A new key can be an octave displacement.

| Work | Windows | Quiet | New keys only | Mixed | Grip only | Of grip returns, one key | Stayed within grip |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 001 | 2,060 | 1,837 | 178 | 2 | 43 | 33 | 34 |
| 002 | 2,616 | 1,924 | 477 | 32 | 183 | 159 | 161 |
| 003 | 2,084 | 1,975 | 78 | 3 | 28 | 27 | 19 |
| 004 | 2,280 | 1,652 | 455 | 23 | 150 | 139 | 110 |
| 005 | 3,410 | 2,582 | 593 | 36 | 199 | 174 | 158 |

There was exactly one returning attack and no further upper group in
81 of the 150 grip-only cases in 004 and 126 of 199 in 005. The manual
bass alignments alone give 28 grip-only cases in 442 screened intervals
and 42 in 706. The remaining takes use the existing offline alignment.
The computed grip includes held upper notes sounding through the bass
attack. Those can belong to a previous harmony. Overlap, MIDI sustain
and an upper note on the other hand can each complicate interpretation.
For this reason the measurement concerns exact keys, without assigning
musical voices or fingers.

### Timing

Medians in milliseconds are separate descriptive statistics for the
first single-key return. Spacing is measured from the previous attack
of that exact pitch. The release gap is the interval from the previous
lift to the next attack. Key-down is the full new depression, which can
cross the next written bass.

| Work and subset | Cases | From bass onset | Spacing | Release gap | Key-down |
| --- | ---: | ---: | ---: | ---: | ---: |
| 004 all | 139 | 473 | 1,098 | 255 | 573 |
| 004 held in | 109 | 429 | 1,255 | 275 | 564 |
| 004 newly attacked | 30 | 577 | 575 | 143 | 623 |
| 005 all | 174 | 429 | 659 | 163 | 356 |
| 005 held in | 90 | 343 | 1,077 | 185 | 380 |
| 005 newly attacked | 84 | 498 | 484 | 136 | 336 |

The held-in and newly attacked split is an additional description
after fitting. A held-in key began more than 80 ms before the bass.
For attacks in the first versus second half of measured bass time,
median key-down lengths were 694 versus 504 ms on 004 and 339 versus
366 ms on 005. Direction varies by work. None of the single returns
had a negative same-key release gap. The medians should not be combined
into a single timing template.

For the stricter long-hold screen, require at least two written quarters,
1.38 s on the same bass and an uninterrupted bass through 80 ms before
the next attack. Work 002 supplied 403 intervals, 244 quiet, 104 new,
three mixed and 52 returning. There were 47 single returns with median
delay 1,179 ms, spacing 1,685 ms, release gap 392 ms and key-down 977 ms.
Work 004 supplied no qualifying intervals and 005 only four single
returns in 59 intervals. A separate long-hold fit lacks support.

### Which key returned

Conditional choice among at least two original pitches gives 195
training cases. The diagnostic groups are 128 cases at 50 locations
from seven players and 154 cases at 69 locations from six players.
In three-pitch grips, bottom, inner and top returns were 25/13/11 and
26/30/22 respectively. At the return, only one initial pitch had
already been released in 55/128 and 91/154 cases. That observation
uses the performed release, which is withheld from all predictors.

| Mean log loss | Uniform | Top | Bottom | Rank | Shuffled | Full |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 001 training | .993 | 1.347 | 1.560 | .755 | 1.099 | .694 |
| 002 training | 1.075 | 1.371 | 1.291 | 1.118 | 1.185 | 1.047 |
| 003 training | 1.134 | 1.359 | 1.536 | 1.083 | 1.241 | 1.039 |
| 004 diagnostic | 1.103 | 1.259 | 1.177 | 1.301 | 1.233 | 1.282 |
| 005 diagnostic | .954 | 1.203 | 1.176 | .998 | 1.004 | 1.013 |

The full model beat rank alone for four of seven diagnostic players
on 004 and one of six on 005. Choosing uniformly is a statistical
rival. A future player must still honor the actual held notes, feasible
releases, prepared resolutions, other moving parts and rests. One
reasonable listening hypothesis is that bringing back a single free
pitch can keep an existing sonority audible. These data cannot decide
when the user wants that sound or transfer its rate to every instrument.

### Reproduction

From the repository root run
`OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -IB pretrain/instrument_practice/retouch_fit.py`.
[Extraction and fit](retouch_fit.py) · [Counts, timing quartiles, models and diagnostics](retouch_fit.json).
All 17,003 verified intervals from the earlier alignment check were
recounted before grip and time screens. A take can appear at many
locations and each location can recur across takes. These samples are
dependent. No audio or saved performances were created.

This analysis adapts MIDI and score observations from Adam Štefunko,
Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr.
(2025), [ACoRD](https://hdl.handle.net/11234/1-5963), LINDAT/CLARIAH-CZ
at Charles University. The adapted statistics and weights retain
[CC BY-NC-SA 4.0](../../player/ACoRD-LICENSE.txt).

## Follow-up decision before measuring groups

> I want to know when to leave a space after renewed attacks, preserving
> silence and the bass release. Count one, two and longer sequences of
> distinct returns to the same grip. A chord struck together is one
> group. Challenge a possible pause after two against a simpler reason
> to stop, namely that the bass is about to end. If only a few locations
> support that contrast, leave it as a listening question.

Use the original primary windows and keep all cases with at least one
interior attack and no fresh pitch outside the opening grip throughout
the search. Keep the existing 45 ms clustering. Describe simultaneous
keys separately from successive groups. Count each interval once. Report
the observed gaps in seconds and as fractions of a written quarter,
using the measured time between adjacent bass attacks. This tempo is
retrospective. Compare first gaps across faster and slower halves of
the same work and give the number of represented score locations.

Measure a pause as no new group within 300 ms, and again within half a
performed quarter. Require at least that much remaining observation time
after each tested group. Include all eligible first groups in the
first-group denominator, even if nothing followed. Compare after group
one and group two within player, score position and available-time band
(one to two, two to four, or at least four observation horizons left).
Count the shared positions and average over matching strata. Require at
least 20 eligible second groups and five shared score locations in each
diagnostic work before drawing any conclusion about a pause after two.
This is descriptive and introduces no new fitted ranking.

### One group was typical

Of 482 intervals in which all interior contacts stayed in the initial
grip, **421 had one group**, 37 had two and 24 had three or more.
In 363 cases the entire response was one key, once. An interval that
stayed quiet, or brought in even one new pitch, is outside this
denominator. The count therefore describes the shape of a renewal once
it happens. It cannot estimate how often to renew.

| Work | Stable intervals with a return | One group | Two groups | Three or more | One key once |
| --- | ---: | ---: | ---: | ---: | ---: |
| 001 | 34 | 29 | 2 | 3 | 19 |
| 002 | 161 | 138 | 15 | 8 | 120 |
| 003 | 19 | 18 | 0 | 1 | 17 |
| 004 | 110 | 86 | 14 | 10 | 81 |
| 005 | 158 | 150 | 6 | 2 | 126 |

Counting simultaneous notes within each group gives 506 one-key groups,
45 two-key groups and 25 larger groups. Among 381 intervals where the
bass lasted through the search boundary, 330 still had just one group.
The 46 stricter long holds had 33 singles, seven pairs and six longer
sequences. Of these 46, **45 came from work 002**. The opening grip
may contain a pitch already sounding when the bass began, and a spread
chord wider than 45 ms can look like several groups.

### Spacing and tempo

Each sequence contributes its first gap once. The table gives medians
for the works with at least eight such sequences. The faster and slower
halves split at each work's median measured quarter length among these
sequences. No performer or location matching enters that split.

| Work | Sequences / locations | First gap | In quarters | Faster half | Slower half |
| --- | ---: | ---: | ---: | ---: | ---: |
| 002 | 23 / 16 | 399 ms | .633 | 215 ms | 554 ms |
| 004 | 24 / 15 | 264 ms | .220 | 206 ms | 307 ms |
| 005 | 8 / 5 | 341 ms | .443 | 341 ms | 324 ms |

The slower half of 002 and 004 has wider spacing. Work 005 reverses
direction with only four observations per half. The middle half of gaps
on 004 covers .171 to .251 quarter. On 005 it covers .232 to .460.
There is no clear shared subdivision. In 004 the first two groups use
disjoint keys in 20/24 sequences. In 005 five of eight repeat the same
individual key. A direction to repeat the same pitch twice would miss
much of the movement within an unchanged grip.

### No defensible pause rule

Among the 24 sequences with three or more groups, the second gap was
longer than the first in 11. This comparison omits sequences that
stopped after two. To keep such stops in the measurement, count fully
observed 300 ms windows after each renewal. An observed pause can still
contain a ringing key.

| Work | Pause after first | Pause after second | Shared positions | Matched difference |
| --- | ---: | ---: | ---: | ---: |
| 002 | 97/107 | 16/17 | 10 | +20.8 points |
| 004 | 63/79 | 6/13 | 7 | 0 points |
| 005 | 88/90 | 0/2 | 2 | −50 points |

The last column compares only shared player, score location and
remaining-time bands. The marginal fractions use all eligible windows.
After group two, a full half-quarter could be observed in only **two**
cases on 004 and **none** on 005. Both diagnostics miss the minimum
support. The remaining-time screen cannot fully remove the bias that
more active passages are more likely to have a second group. A solitary
rearticulation is a plausible listening candidate. Mandatory pairs,
an exact tempo grid and a rest after two lack support here.
