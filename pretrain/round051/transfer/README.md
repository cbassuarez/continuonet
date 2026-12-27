# Ordinary written returns, R050 to R051

**One of 72 readings changed.** All 108 calls per archive played at their original seeds. The first and final R051 builds produced identical captured rows across these requests. Neither width 5 nor any counted return demonstrated an audible gain in this panel. No listening test was run here.

## Locked material and eligibility

The initial plan, design and panel are pinned in frozen.json. Eighteen original interval shapes differ from each other and 174 previous shapes under the interval comparison in design.py. Each line used 3/4 or 6/8 at 78 bpm on harpsichord and organ. One route asked for two statements and a tonic together. The other committed a statement with two preview notes, then supplied the actual serialized hand on a second request for one statement and the tonic. Both routes used the same second seed, with independent realization histories. The repeated keyboards and routes do not constitute independent compositions.

| Bass entries | Jobs | Free exact matches | Offers | Jobs with offers | Changed draw |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 8 | 2 | 0 | 0 | 0 |
| 5 | 12 | 4 | 0 | 0 | 0 |
| 6 | 12 | 14 | 10 | 8 | 0 |
| 7 | 12 | 20 | 20 | 9 | 1 |
| 8 | 8 | 11 | 11 | 5 | 0 |
| 9 | 12 | 10 | 10 | 6 | 0 |
| 12 | 8 | 31 | 31 | 8 | 3 |

The R050 pass observed 101 eligible entry draws before applying the history limit. Filtering protected slots and their neighbors, omissions, prior binds and final entry mismatches left 92 in 42 jobs. All previous and returning written statements matched in full. Ten free sites lacked eight prior closed observations. R050 already offered the 11 width-8 sites. R051 offered exactly the other 71 in 31 jobs, 22 counted in 15 jobs and 49 streamed in 16. Scores and choices agreed with an independent application of the frozen R050 scorer to the original contacts and draw. The table uses the initial plan. The successful re-solve retained only the selected draw on the winning branch. Counting draw logs after playback would undercount eligibility.

## Sound and preservation

Four choices changed before checking the actual performance. In job 30 the organ returned the same upper pitches. Job 53 first attempted a different score at event 1. Job 55 would have changed protected fingers. The player declined all three proposals. **Job 53, event 4** succeeded on the next attempt. These are zero-based indices. The 12-entry C minor harpsichord stream in 6/8 at return seed 511915 changed the order B♭3–D4–G4 to B♭3–G4–D4. G4 came 61.232 ms earlier, B♭3 7.654 ms later and D4 3.402 ms later. Releases at that event were unchanged. Six upper attacks and five releases in event 5 came one tick (0.838 ms) earlier. No other contacts shifted. Neither the pitch inventory nor the activity flag changed. This is evidence of different timing and order, with no gain in ornament count.

All 36 preceding hands matched the original after stripping the added integer from the 28 applicable open boundaries and recomputing their digests. Every prior reference was checked against the actual hand. No closed response acquired that field. All 71 idle readings matched their original captured fields after allowing only the digest references and new offer diagnostics. No change to lower notes, clock, registration, protected finger contacts, prefix, join continuity, counterpoint checks, cadences or final tonic was observed. The 39 owed notes resolved, and all 48 marked seventh joins retained the correct rank and inflection. The same 44 supported both full grips for 80 ms on each side. Both versions logged the same 54 internal stream rejections before successful playback. Full MIDI and joined physical histories passed native key, assignment and substitution checks.

## Score-only diagnostic

For the successful event, compare.py takes the last 16 actual completed R050 observations, including the previous statement, and the original three noisy logits. It replays memory27.score at lag 12. The scalar d leaves the free logit unchanged, subtracts d/2 from plain and adds d/2 to ornament. At this draw the switch from plain to free occurs above 0.831373. Full history scored 0.851459. Neutralizing only the earlier activity bit scored 0.797514. Flipping that one bit scored 0.742210. Keeping only the latest four rows scored −0.205997. All three returned plain. Across 71 new offers just this choice differed when that single old cue was muted. These comparisons leave timing, other observed contacts and random draws fixed. They test a decision within the model. No alternate history was played here.

## Reproduce

From the repository root with both sealed players and their ZIPs available, run

```sh
t=pretrain/round051/transfer
.venv/bin/python -IB "$t/design.py"
.venv/bin/python -IB "$t/read51.py"
.venv/bin/python -IB "$t/measure.py"
check_transfer () {
    .venv/bin/python -IB "$t/candidate.py" "round051/$1" "$2" &&
    .venv/bin/python -IB "$t/compare.py" "$1" "$2"
}
check_transfer player-425f2d658c6e d9a56853bbf90b5f7bf7e6b052786b097663735c14e7ed5e9a89753f39681fd5
check_transfer player-1a7ca55fea43 d94ec6fc4371d3237cf9d22108861b58743d94188c12ea4fbb020bec197bed80
```

The comparison JSON records every switched request, the protected checks and any failures. The paired CSV retains every request. Full captures and per-site observations stay in local/round051/transfer. Both candidate pair ledgers have SHA-256 c517dcb8ffde72946713b4ab2b9efaee0979d0ac7c3bbc3f3e279ada02ef6fd7.
