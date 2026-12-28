# When to leave the opening grip

## Decision before fitting

> I want the player to let a new upper pitch enter during a long pedal
> when a continuation makes sense, while leaving room for a quiet ending.
> I can read the written bass, its meter, the time left and the upper
> movements already accepted. Learn from whole episodes including those
> without a new pitch. Compare with a constant rate, a clock and a model
> that knows only the written bass on separate Couperin concerts. If true
> upper history fails to help, or if the simpler model predicts static
> passages more accurately, keep the estimate outside the player.
> I would listen first to the five repeated
> D3 bars and a pedal with a written figure change, judging whether an
> inner voice leads naturally to its next entry and the figure survives.

The choice here is **when** to admit a changed pitch. Renewing the same
grip could sound busier without moving. A quarter containing an entry of
a new pitch class teaches the first decision. The simplest rival is a
fixed chance on every quarter. Two further decisions belong elsewhere.
The next harmonic family can be learned from successive verticalities,
but a passing note can look like a structural change. The destination
could follow its global frequency alone. Which finger can reconnect a
held tone can be studied in performed key overlaps, but ties after hand
transfer can resemble a single finger staying down. The register alone
could account for those overlaps.

## Fixed screen and stop rule

* Use Concerts 5–10 and the 14 sonatas allowed by the R031 common
  training split. Reserve Concerts 11–14 and Parnasse for diagnostics.
  Prior studies have examined these works and the training episode
  counts. Keep them distinct from fresh listening or a final test.
  Keep the same pinned editions and CC BY-NC-SA 4.0 notices as
  [pedal_data](pedal_data.py) and [pedal_extra](pedal_extra.py).
* Split each pedal into quarters from its start, retaining a fractional
  last window. Exclude the instant of the opening grip. Compare fresh
  non-octave upper pitch classes at each subsequent attack with the
  sounding upper classes at the previous arrival. A new class counts
  once per window, even after a bare opening. A missing voice, an
  unchanged reattack and an octave doubling alone do not count. Treat
  this as written movement, which can include passing notes.
* Fit one logistic model with a fixed log exposure offset, 20 Newton
  steps and ridge 2 on slopes. Give each title equal mass within a
  composer and each composer half the total training weight. Use the
  number of training windows for total mass. Features are opening,
  meter group, repeated versus sustained, a bass renewal in the
  window, log quarters left capped at eight, any previous movement
  and movement last quarter. No future upper notes, harmony labels,
  title or recording inputs. Compare constant rate, clock, written
  context alone, removals of time left and repeated-bass information,
  history alone and shuffled histories within titles (seed 71737).
* Compare mean title cross entropy, Brier loss and each title's
  reversals on the fixed diagnostic score set. Also propagate all
  possible history states with the model's own outputs. Score the
  probability of an entirely static episode by Brier loss and compare
  expected active windows against observations. The full model must
  beat all rivals on title-mean cross entropy, the written rival on a
  majority of titles and its static episode Brier loss, with both static
  and moving episodes represented. A failed screen ends this round.
  No retuning. Even a pass requires a separate physical and listening
  check. Freeze every player and preserve pending comparisons.

## Result

**Hold this predictor outside the player.** On the user's five whole
notes the model expects movement in 16.90 of 20 windows. The longest
training run is 13 quarters. The two repeated-bass diagnostic episodes
both come from the same movement, c12n01, and last five quarters each.
Neither supplies a positive example. A high predicted entry rate cannot
establish a convincing response over five bars.

| Score group | Titles | Episodes | Static episodes | Moving windows | After an earlier move | Still quiet after the opening |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Couperin Concerts 5–10 | 8 | 28 | 18 | 31/136 | 21/28 | 9/80 |
| Approved Scarlatti sonatas | 7 | 13 | 1 | 61/86 | 49/68 | 2/5 |
| Diagnostic concerts and Parnasse | 9 | 37 | 13 | 79/163 | 55/60 | 11/66 |

This study uses written attacks only. The opening window includes
a new pitch after the initial grip in 1 of 28 concert
passages and 10 of 13 sonata passages. A single pooled estimate risks
treating a running part in a written sonata as a continuo obligation.

### Frozen comparisons

Lower is better. Each title gets the same weight. Window scores use
previous observed movements. Static Brier and mean absolute count error
use complete unforced predictions, summing over possible histories.

| Inputs | Log loss | Window Brier | Static Brier | Count error |
| --- | ---: | ---: | ---: | ---: |
| Constant | .593 | .200 | .599 | 1.746 |
| Fractional exposure | .597 | .202 | .603 | 1.758 |
| Meter, opening and time left | .533 | .171 | .412 | 1.350 |
| Written schedule | .553 | .171 | .284 | 1.168 |
| Without time left | .328 | .095 | .220 | 1.173 |
| Without repetition features | .335 | .097 | .249 | 1.343 |
| Upper history alone | **.315** | **.081** | .304 | 1.525 |
| Shuffled upper history | .375 | .117 | .229 | **1.153** |
| Full | .363 | .112 | .225 | 1.174 |

The full fit improves log loss over the written schedule on all nine
titles. History alone does better than the full model on the three
largest groups, c11n01, c12n01 and parnasse_03. These supply 29 of the
37 episodes. Removing time left improves both the window loss and the
static Brier score. The small difference from shuffled histories and
the concentration of examples within titles limit any claim about
learning when an individual passage should move. Previous movement
may simply identify the kind of passage. Keep the diagnostic results
of the rivals as comparisons only.

### Reproduction and interface

From the repository root run
`.venv/bin/python -IB pretrain/instrument_practice/pedal_pulse.py`.
Two runs returned the same [report](pedal_pulse.json) SHA-256 digest
`79dca2b5871d7fe0a3f99682bca17e6fe0e5c918c08b374d1dd2f7ba717167bc`.
Checking all 32 histories of a four-and-a-half quarter example agreed
with the exact marginal probabilities for every fit. No reader,
renderer, hand checks or saved takes were changed.

For offline inspection only, import `pretrain.instrument_practice.pedal_pulse`.
`probability(20, [0, 4, 8, 12, 16], '4/4', [False, True])` scores
the third quarter after two committed windows. The return is `None`
once the pedal has ended. `forecast(20, [0, 4, 8, 12, 16], '4/4')`
returns the static probability, expected active windows and each
window's marginal probability. The function has no key, hand or
instrument information. A future player study would need to feed back
actual accepted entries, including any written changes, and preserve
all physical and written constraints before listening.
