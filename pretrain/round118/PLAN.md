# Which part of a dance pulse comes back?

I want to hear a different use of the same hands, with the bass, tempo and available fingers held constant. Ask whether the phrase moves through a held note, gathers several keys for a new accent, or keeps a line moving. After one active pulse, does a player give us a similar shape again or answer it another way? Does a name tell us anything more than the previous pulse and this place in the bar? Try this before making the name into a keyboard rule.

## Source and split

Use [R056's immutable part and movement ledger](../round056/dance/editions.json). Recheck hashes, role, meter and part name. Exclude Arnold. Use its 14 keyboard or keyboard-proxy movements, analyzing their upper staff only. Keep first parts and plucked parts as a separate check of rhythm alone. Use complete measures in precisely the named section, dropping repeat/ending bars, partial measures and uncertain ties, clearing history across each break. Honor a sounding tie without adding an attack. Store no notes or recordings. These holdings have appeared in earlier studies. No new independent edition is claimed.

Separate 3/4 (chaconne versus passacaille) from 6/8 (sicilienne versus gigue). Keep 12/8 first parts separate. Withhold composers as groups in triple meter and entire works in the single Bach family in 6/8. Weight works equally within composers and composers equally within each label. Match the pulse index in the bar. Report the two labels separately with work-level results. Treat role and uploader confounds explicitly. Report withheld first parts by meter and composer independently.

## Forecast

At the pulse, classify the first fresh contact as (a) none, (b) a single attack with no older key down, (c) a single attack over held support, (d) a group of at least two. Separately classify the distribution of attacks as none, one at the head alone, late entry, two at the head and an early or middle position, two at the head and a late position (at or beyond 2/3), or three or more starting on the pulse. Simultaneous notes count once for rhythm. Test also the strictly two-attack contrast in compound meter, splitting an exact 2/3 from other placements. Run a sensitivity check with only the first occurrence of each local category transition per work.

Compare an equal-title estimate to a shrunk estimate given the true title and a wrong-title control. Compare against the same training folds ignoring names. Hierarchically smooth probabilities for the last observed class, then position, back to the work-balanced marginal. In the sparse two-attack comparison use the marginal alone. Predeclare log loss in nats and multi-class Brier score, lower is better. Allow shared history if it improves against marginal on average and on both title groups. Require improvements on both title groups over pooled and wrong labels as well as in the first-occurrence test before crediting title transfer. Inspect direction on every work. Avoid generalization beyond the part being studied. Hold all modern listening references apart.

Even an unsuccessful title test need not erase the player's artistic choices. In that case document any specific interpretive options as such, constrain them by learned shared behavior and test real contact changes. Never train a recognizer on the generator and call that historical validation.
