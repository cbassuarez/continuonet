# Timing check before seeing either transfer table

I can play the middle of a six-note sweep many ways. Moving one attack by two milliseconds is a very small bet even if the travel is measured correctly. Test the estimate before deciding whether to spend that precision.

The three training player folds favor the five coefficients in `main/turn/0.05` for log ratios. The loss is the mean of squared errors on the two clocks, with equal weight per recording inside a player and then per player. The development aim was pairs of skips. The best model used all reliable triples in training. Two folds saved error and one lost. A direct key-distance estimate alone did poorly. Keep the trained intercept, relative distance, change of direction, peak and return to the first key. Do not add a fitted coefficient at the edge of a detected run. The solver and its complete selection trace are frozen.

* fit162.py aea63be3a2075cfe1a35cc0413e834e691ece23ea6f65fe33b11fd0783b90f90
* development.json 536d8215b715b029b0041d77f88b13c7a8c454a611f8370e862022ff230670ed

Primary tables are `skips` on Magna and archive separately. Compare with equal timing, a single average learned on fitting skips, a distance-only fit and a within-run shuffle at fixed estimates. Use distance penalty .05 on main for a matched removal. Use the two clocks separately. Require a reduction against equal, fitted bias and shuffle at both precisions on both clocks and both groups, with more than half of supported players improving on the paired clock average against equal. Include all players with examples. Report a sensitivity giving at least twenty examples per player. Inspect the interior-only, stricter three-key agreement screen, split into turns and through motions, all main examples and a conservative run excluding every named Bach, Buxtehude and Couperin in the transfer credits plus any further exact composer match to the fitting roster. Record uncertainty by player, plus magnitude at a nominal 180 ms total. Signed byte weights use a common scale and nearest rounding.

No new fitting after opening these tables. No reclassification of these same performances as independent listening evidence. These are consensus-selected fast attacks, sometimes polyphonic. Leave any failed or ambiguous method outside the keyboard.
