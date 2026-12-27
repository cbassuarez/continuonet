# R022 • The part approaching a close on the fifth

## Research prompt

```text
I want the player to choose where an upper part should move inside the
penultimate harmony of a falling semitone, while preserving the primary
tonus, exact pitches in the figures, the fingered join and the freedom
to leave the line plain. The player knows the written bass, time,
intended grip and destination. It cannot know future actions. Teach it
from independent upper parts, including uneventful joins. Contrast a
clock, an unfitted duration prior, a shuffled control and training only
on the narrow material. If the duration predictor wins, hold the fit.
Let me hear whether one voice continues across the change of bass.
```

## Three distinguishable decisions

* **Where to divide.** The C of A♭–G in C minor may move before descending to B♮ or B♭. A retained G must not be mistaken for available space, nor an early entrance for continuity. Learn whether a part moves before its harmonic endpoint and, when it moves, whether the written contour changes direction. A simple duration effect might explain all of it. This is the selected question.
* **How late to start.** The same number of notes can press forward at different moments. MR10 has a held transfer study and recorded timing diagnostics. This study freezes attack timing models. Insufficient room and hand resets can masquerade as style.
* **When an ending deserves more activity than a tonic close.** The earlier [comparison](../../specials/divisions/contrast/README.md) does not establish a general effect. Leave this hypothesis open. No half-cadence intensity multiplier or invented minor labels.

## Boundaries

Schulenberg 3.12 has a G–F♯ bass, an exposed E rising a whole tone to F♯, and a hemiola. Avoid covering that step or doubling the G. The simultaneous seventh and sixth over A♭ are a different request. Seek the same physical G, C to B, F to D, with G in the bass. A chromatic alteration of one letter, an upward interval or an ordinary continuation is no automatic license. For an interior arrival require an explicit event. The governing key and quality of the local fifth remain separately observable.

The targets are score subdivisions, not signs, performers’ choices, hand labels or causal evidence for continuo practice. The same part and register must be continuous at both endpoints. A held segment with no interior attack is direct. A repeated pitch contributes an attack but no displacement. An earlier onset of the destination counts as a subdivision. A turn requires steps in both directions including the landing. Estimates can only modulate the native player's available choices within fixed bounds.

## Fixed run

Use the pinned S01 [sources and provenance](../../specials/CADENCE-SOURCES.md), the existing [work split](../../specials/work-splits.json), grouped before expanding voices. The old split was used for other experiments. Keep CRIM, Peri and Dowland entirely outside model selection as previously seen transfer diagnostics, reported separately. Exclude silence, discontinuity, crossing at endpoints and under-bass voices. Store source hashes, work-level comparisons, split counts and the fitted inference artifact. No raw scores in the inference package.

Pretrain a small three-class tanh network on non-semitone windows. Adapt to semitones. Compare training only on semitones, duration and meter only, a constant prior, the frozen pretrained model, labels shuffled within training stage, and the proposed model. Use fixed handcrafted scales, work weights tempered by the square root of work size, one seed, full passes with minibatches, at most 12 pretraining and 10 adaptation epochs. Choose epoch by equal-work development log loss on the respective material, no test tuning. Check analytic gradients against central differences. Verify saved predictions.

On held descending diatonic semitones require lower equal-work three-class log loss than the clock, constant and shuffled models. For deployment of fine tuning specifically require lower loss than frozen pretraining. Report training from scratch, by-corpus results, work reversals, narrow subsets and mismatches. An unconfirmed arm remains diagnostic only. A failure is preserved.

Playback compares matched native R021 seeds, native validation and MIDI digests enabled. Inspect both thirds, the direct sixth, unmarked passing candidates, transposition, repeated ground and a tonic close. Count proposed and committed choices separately. Exclude from a listening comparison any changed prefix before the target, changed time map or bass, failed grip, wrong actual third or broken retained note. Prefer the first complete matching comparison in seed order starting at 71102, at 76 bpm, C minor, two quarters per bass, mixed harpsichord, even timing. Inspect at most 12 seeds per third. Report unchanged outcomes. Existing left-hand review remains pending, separate and concealed. No automatic promotion.
