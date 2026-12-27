# R120 · Long lines can displace the rest of the music

**Experimental comparison only.** Keep [R119](../round119/README.md) for listening. [Plan](PLAN.md) · [Pinned source](candidate.json) · [Results](comparison.json) · [Hand audit](hands.json)

The independent keyboard study supplied the interval fit, the cell timing distributions and a trial policy. [The integration](build.py) calls the existing hand and voice solver directly. It supplies choices before key commitment, without an alternate reader, a playback edit, or the separate harmonic planner. [The pin check](verify120.py) uses the three hashes recorded on receipt. No audio from a private reference entered either fit.

The [interval study](passaggio_report.json) trained on 3,519 and 3,940 upper-voice decisions in existing concert and sonata sources. The loss from one preceding interval beat a histogram, scrambled outcomes and two intervals in either transfer direction. On a further 3,185 decisions the losses were 1.321, 1.469, 1.491 and 1.328 respectively. Sustained-low-note examples were scarce, with five and 63 training observations. A special refit hurt both directions and stays out. The [timing study](cell_timing_report.json) has 13,413 training and 6,204 check windows. It chooses proportions in a compatible pulse with backoff. These are reused sources and overlapping opportunities.

## What went wrong

All 38 [long-value and control readings](panel120.py) passed verification, with 3,937 contacts. Across four seeds at full intensity the median longest gap between right-hand attacks, including the window edges, fell from 6.24 s to 1.31 s on five repeated Ds and from 9.36 s to 1.29 s on an isolated eight-quarter F. The median attack count rose from 25.5 to 92 on the Ds and from 2.5 to 30.5 on the F. A gap between attacks can still contain sounding notes.

At seed 71111 even moderate playing gave 14, 15, 10, 14 and 13 attacks, with a moving line in every bar. The trial traded away 36 positions over the panel, 12 of them approaches or arrivals. It retained the written bass, principal attack ticks and cadence labels. The auxiliary hand, supports and approaches did change. The [dance check](responses.json) retained only nine distinct chaconne / passacaille pairs of 24, down from 18. On the [larger 3/2 test](styles.json) that contrast fell from 18 to six of 24. The lost character and long looping turns outweigh the shorter gaps. Avoid assigning a new melody just because a note has room.

All 400 [general cases](regression.json) passed with 57 changed outcomes against R119. The [185 native and 220 bridge requests](accepted.json) passed with different outputs. This is a sealed source control, without promotion or a new user study.

Run `panel120.py` for 119 and 120. Run `hands120.py` for 117, 119 and 120, then for pairs `117 119` and `119 120`. Repeat the R119 native and cross checks for 120. Use `verify120.py` with the original local import and comparison files to rebuild and verify.
