# Ordinary R050 can change the opening, seldom on this panel

In the [planned screen](PLAN.md), changing just the dance name changed **2 of 80 sicilienne–gigue performances and 0 of 80 chaconne–passacaille performances**. Both changes came from the same six-chord exercise. The 24 additional 3/4 comparisons produced zero changes. This is a targeted search with four bass designs and reused seeds. It provides examples for listening and no estimate of recognition or preference.

| Pair group | Pairs completed | At least one shared gate | Different gate probabilities | Different MIDI | Different clock | Different bass track |
|---|---:|---:|---:|---:|---:|---:|
| 3/4 | 80/80 | 77 | 74 | 0 | 0 | 0 |
| 6/8 | 80/80 | 77 | 75 | 2 | 2 | 0 |
| 3/4 additional | 24/24 | 22 | 20 | 0 | 0 | 0 |

A shared gate means the two finished logs have MR05 head 1 on the same written slot. The probability column counts pairs with any unequal five-decimal probability vector there. The log can lose a rejected proposal. The post hoc 3/4 extension used the two exercises with the largest mean per-comparison maximum head-1 probability difference, exercises 2 and 4, on the next twelve seeds. All 12 alternate spellings from the four families produced exact canonical captures on the first exercise and seed in their meter, including MR05 probabilities. No calls failed. The counts cover 184 distinct pairs, 12 additional alias calls and two paired replays with a passive profiler.

## Listening candidates

Both compare ordinary style=sicilienne first and style=gigue second. The [results](results.json) include the exact configurations, fingerprints, draws, first contrasting actions, later effects and delivered tempo differences. All time offsets are relative to the first native bass attack. These are measured MIDI contrasts, without a listening test.

* **50117** starts with a high five-attack turn under sicilienne and a plain chord under gigue. All left assignments and all later attacks, ends and finger assignments at or after tick 960 match. Both attempts chose ornament. The MR05 rank tilt moved the chosen candidate index from 2 to 1 with the same noise. Gigue's candidate failed the metrical grouping check in group15.regroup and voice15 simplified the opening. The plain result follows a local withdrawal. This example isolates the audible opening especially well, but does not show a lower gigue ornament-entry vote.
* **50115** contrasts the D3 chord at 1.605 s. Sicilienne adds a five-attack neighbor figure where gigue spreads a single principal across that rank. The ornament logit tilt was +0.398607 versus 0.0, giving ornament probabilities 0.14875 versus 0.10498. The same noise gave ornament versus plain with no local withdrawal. Later right-hand slots 3, 5 and 6 also changed. The final extra lower octave begins five ticks earlier under sicilienne. Use the first three bass positions for the direct comparison.

The prescribed tempo was 80 bpm with micro enabled. The actual clock matched through the end of the first contrasting slot in both examples. Afterward the maximum absolute elapsed-time differences at tempo boundaries or the end were 10.126 ms and 10.745 ms respectively. The unchanged bass track in the table includes note pitches, onsets and releases in ticks. All written bass, meter and registration data matched. There was no changed pair whose entire microtiming map matched.

## Checks and limits

Only reader.chains was called. No upper study or timing override was applied. The sealed player passed its ZIP and unpacked file pins. Each performance passed verified50, keyaudit, MR09, exact equality of assignments and actions with decoded notes, substitution15 and whole-reading join29 judgment. Passive call-frame replays for the two contrasts reproduced all four MIDI hashes. The first differing sampled decisions used identical Gumbel vectors and logit differences exactly explained by MR05 tilts within 1e-12. For 50117 the local failure recurred on successive internal passes. Repeated traces of the same event count once.

The inherited title terms in positions.json enter beat-position contrasts against same-duration peers. Passacaille has no title coefficients. Its canonical name reaches MR05, which retains the generic terms. The balance07 side profile uses role alone. This native research screen measures neither broader dance fluency nor the site transport.

Run from the repository root. Each screen process uses one numerical thread. The main screen has two workers. Execute the other scripts serially.

```sh
d=pretrain/round050/contrast
.venv/bin/python -IB "$d/screen.py"
.venv/bin/python -IB "$d/extra.py"
.venv/bin/python -IB "$d/watch.py"
.venv/bin/python -IB "$d/report.py"
```

Raw pair evidence and passive call traces live in local/round050/contrast. The analysis reads the named jobs in order, ignoring unrelated files.
