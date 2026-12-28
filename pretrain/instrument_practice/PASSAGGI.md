# A free voice over a slow bass

## Decision before training

> I want to hear a player take a breath, go somewhere and arrive. A longa or a succession of semibreves should let the hand travel further and shape a longer answer. If the next bass moves, lead into it. If it stays, let the next answer grow out of what I heard. In florid playing I want far more of this throughout the span. I still want to hear the supporting notes and to know which voice is moving.

The existing pedal study changes vertical harmony. This study changes what the player does inside one harmony, with or without that planner. A pedal can have both. A single long dominant or tonic and changing whole-note basses deserve the same investigation. The private references are listening material only. No recording, transcription, measured target or extracted label from them enters this work.

Fit the next directed interval in a continuous single upper voice. A local turn that quickly reverses, an extended run and a skip that releases into a step should compete on the evidence of preceding steps. Use only the existing Couperin concerts 5–10 and the fourteen permitted Scarlatti works from the strict keyboard list. Separate the two collections, then pool. Test a smoothed two-interval context against an interval histogram, one previous interval and shuffled outcomes. Adapt once to adjacent contacts over a stable lowest pitch of at least four quarters in those same sources. Test on the known, separate Concerts 11–14 and Parnasse, including a separate sustained-bass breakdown. Use the simplest contextual fit beating histogram and shuffled outcomes in both directions of transfer, admit a second interval if the pooled cross-collection loss improves, and keep the pedal update only if it beats the unadapted fit in both directions on stable basses with a lower held mean. Fit no model to lengths derived from listening. Reuse the existing written meter-phase estimates for eligible subdivisions. Choose available space from nominal and elapsed length separately. This is an editorial transfer from written music to improvisation.

Compare an unchanged reader and the same reader with this proposal at .5, .75 and 1. First case is the exact archived five Ds at 58 bpm, playing seed 71111, Italian air, florid. Use a changing, slow bass at the same settings. Keep unsuccessful seeds. Check a single longer value, short controls, silence, fixed light positions, continuations and physical checks. Keep the written bass and any prepared or promised resolutions. Prefer a mobile voice against support to repeating a full grip. Do not substitute a dense left hand for the upper part. Evaluate committed fresh attacks, connected varied passages and silent gaps. Retain ordinary dense lines when already busy. Listen to the actual player output before forwarding a proposal. Automatic evidence does not settle musical taste.

## Results

The [fit](fit_passaggi.py) uses 3,519 eligible next intervals from Couperin and 3,940 from Scarlatti. Only 5 and 63 respectively occur with the whole four-note context over a stable bass. These are short written lines in the upper staff. The target bins group semitone distances 1–2, 3–4, 5–6 and 7 by sign. The keyboard applies them as approximate scale distances inside the pitches left free by the other fingers. [Archive identities, attribution, research-use terms and limitations](PEDALS.md) apply to this work too.

The [scores by collection](passaggio_report.json) average log loss within title and then across titles. Lower is better. The pooled diagnostic contains 3,185 additional targets from Concerts 11–14 and Parnasse, including 38 over stable basses. The held repertoire has been used for diagnostics in other studies.

| Prediction on | Interval histogram | One interval | Two intervals | Shuffled outcomes |
| --- | ---: | ---: | ---: | ---: |
| Scarlatti from Couperin | 1.7324 | 1.6233 | 1.6683 | 1.7921 |
| Couperin from Scarlatti | 1.5282 | 1.3733 | 1.4519 | 1.5617 |
| Remaining works from pooled training | 1.4694 | 1.3213 | 1.3282 | 1.4909 |

Use one interval. The stable-bass adjustment lost on both transfer tests, 1.6803 to 1.7123 and 0.5580 to 0.5754. It gained slightly on the pooled diagnostic, 1.1623 to 1.1543. Keep it out. The earlier [pedal harmony training](PEDALS.md) still supplies the vertical plan in the practice player. The [timing study](within_time.md) supports attention to how much time a player has and records why its predictive clock stays offline.

## What enters the reader

The [portable proposal](passaggi.py) needs [conditional interval weights](passaggio_model.json) and the existing [meter and phase table](cell_timing.json). Contour probabilities and metrical alternatives come from fits. Thresholds, density, easing off on organ, placement swaps, the short dissonance limit and the preference for less repetitive answers are editorial. No reference audio entered the tables.

* Keep the chosen placement count and the reader's fixed exclusions. In a lottery, trade eligible short positions for excluded, longer open ones. A host needs at least 1.95 written quarters and 1.38 seconds. The actual local clock determines how finely the hand can divide it. An 8-quarter span and a 4-quarter span at half the pace can have different choices. Very fast values can have none.
* Use bursts separated by longer held tones. The written rhythm fit can replace two or three intervals within a pulse. Sustain a consonance at an attack on a pulse. A connected step can move off it. Preserve the arrival and rejoin a required pitch. Only the native player can approve a contact.
* Leave a busy strand, prior target, explicit figure change, carried key, ordinary cadence and final slot to their readers. A previous bound note protects that rank. Another finger can answer it. Reiterated half closes inside one unchanged grip can move. On a plain authentic approach of at least two bars and six quarters, divide only a free voice, returning home with at least 1.25 nominal pulses reserved before the boundary.
* The reader's failed cadential hand can remove three earlier positions before it tries a different grip. On a new medial grip, reconsider one earlier whole note or longer with the same checks. Keep the caller's fixed mask. An early-release retry has fewer subdivisions and prefers a lower part. A rejection can still leave a bare bar.

## Porting into the shared reader

Keep one call to the existing chains entry. For the local comparison only, the context manager takes the reader lock and scopes three replacements to one reading. A permanent integration can call these pieces directly.

1. After the ordinary allocation, use the redistribution in `promote` on its result. Run the base allocation once. Retain the old budget and fixed positions.
2. At a cadential revoicing retry, recompute the local denial and early-release sets as in `retry`. Never write through to the solver's sets. Leave the full hand search in charge.
3. At the entry to `voice15.Player.arrange`, after any quiet or omitted positions, try `offer` on the existing events, passing the current amount. On a declined offer keep the ordinary decision. Pass the result through all native projection, hand, obligation, join and memory checks. Do not schedule events a second time.

The local wrapper applies at .5–1 to ordinary keyboard air or unspecified requests. The test of the portable functions against R117 uses keyboard exercises only. A permanent caller must preserve that scope or test other idioms separately. The harmonic planner and its relaxation of the internal light mask are specific to the R115 practice player. The portable fit has no dependency on either. See [playback, controls and reproduction](../../dev/practice/PASSAGES.md).
