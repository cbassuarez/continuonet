# R022 · Which way to open a chord

Written before the first fit. The incumbent is R021's private free placement with MR09, frozen at the input MIDI of each comparison. The public R008 and the pending independent S01 listening vote are untouched.

```text
I want a three-key right-hand grip to open in a direction and at a speed
that make sense in this phrase while the bass and each held contact stay
as played. The hand knows its planned pitches, clock, downbeat, written
bass and last committed opening. Train on ACoRD, retaining compact attacks.
Compare the earlier opening with a clock-only and a hand-aware model across
works, then listen at the first eligible grip in a complete performance.
If support vanishes across works, hold automatic changes. Let me compare
the audible sweep and continuity in two readings of the same ground.
```

## Rival decisions

1. Select a directional roll vs a compact or irregular attack. A player's own last opening may account for it. Use linked upper MIDI contacts, never pitch peaks, to teach this first.
2. Allocate time within a chosen sweep. A longer written note or slower pulse can explain a longer roll. Compare against the training median by direction, an equal split and a model with the same clock but no preceding opening.
3. Choose a location specific to a dance. A different meter or performer can give that away. Study title-labelled movements from one composer and separate recordings. Keep unrelated evidence separate and permit an inconclusive result.

## Frozen comparison

Use the project's ACoRD split. Works 001–003 train, 004 development and 005 held for this component. Earlier studies have seen them. Weight each work, then musician, then take equally. Include all 175 performances, with independent hand-aligned sensitivity counts. For each verified bass, seek exactly three overlapping fresh, distinct upper keys within an octave, no more than 60 ms ahead and at most 240 ms after the bass, constrained by the next anchor. All three keys must sound together for at least 32 ms. Require at least 48 ms total spread and 8 ms per gap for a directional label. A wide ambiguous order remains its own class. An overlapping arpeggio is a measurable attack pattern, not a claim about written intent or hand identity.

Fit four-way regularized multinomial choice and two ridge timing regressions. Use fixed penalties and no search over splits. Compare fixed rates, a clock, a grip, then a grip plus previous committed opening within four bass positions. Shuffle within takes as a negative control. Stop at one fit per variant. Lower cross-entropy versus the clock and no-history model on **both** works, majority of musicians improving on the held work, and beating shuffled targets are required for automatic directional proposals. Require timing error improvement over both a direction median and a clock model on both works, with first-gap error no worse than an equal division. Score timing conditional on a real roll. Publish failures. Require at least 20 training rolls for each automatic direction. Do not turn a clock effect or a sparse direction into an automatic policy.

Separately test chaconne vs sicilienne with two Couperin movements each. Compare the written sign rate by metrical third against a pooled placement distribution, swapping train and hold movements within both labels. Compare chaconne vs passacaille on strong-peak timing patterns from unambiguous titled solo tracks using the existing performer split, normalizing elapsed time to each track's own scale. No phrase attribution from a medley and no title guesses from speed. A missing class or incompatible observation type precludes a three-way trained style rule. Archive labelled, source-linked summaries only.

## Free playback

In a private R021 process retain the original controllers, clock, left hand, registration, pitches and releases for single sweeps. A rasgueado-inspired keyboard illustration may lift and re-strike a fresh right-hand grip once. It is a separate synthesis experiment. Reject unsupported grips, simultaneous ornamental commitments, held entries, cadence obligations, movement and key reset failures. Re-solve continuous fingering and re-run both player validators and MR09 verification after each change. Never let a rejected proposal enter the history. Test complete control, directional, repeated and learned arms with matched seeds on a short four-chord phrase, a repeated ground, A♭–G in C minor and a no-op control. Log failures, MIDI hashes, counts and first changed event. The first passing distinct four-chord Up/Down pair at seed 71102 is the first demonstration. The model stays experimental until an audible judgment. No release promotion.
