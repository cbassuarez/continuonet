# Which bass attack can carry a sign?

```text
I want the model to mark a sharply chosen bass attack or let it stand, while keeping the line easy to follow. Given this pitch, its place and value, and the flanking written bass notes, learn the lower staff's actual signs, including the overwhelmingly ordinary unmarked attacks. Compare with register and meter on unseen works. Hold the fit if interval and rhythmic context cannot beat those cues. Let me hear how easily I can trace the bass into the next change.
```

In Corelli 3.12 a G on the way to F♯ has enough time for extra contacts. Its semitone descent still needs to be heard as a departure and an arrival. Protect both and look elsewhere for a first trial. A single lower bite returns to the given bass. An approaching grace delays it. Neither can be inferred from a bare run of small note values.

| Decision | Evidence | Confound and simpler rival |
|---|---|---|
| Choose the attack and broad sign family | Lower staff signs, visible grace hosts, unmarked bass keys | A longer value or a particular edition may be doing the work. Compare a clock and register fit and separate entire works. |
| Select the auxiliary | Realized pitch spellings and actual resolutions | A nearby white key can be wrong. Leave pitch admission to the player's key and harmony logic. |
| Space and release the return | Measured low-register key actions | Sparse texture alone can conceal a bad release. Require the separate acoustic and physical checks. |

Fit the first only. A score has no ground truth for hand assignment, individual timing, discretionary improvisation or intelligibility. Signs are much rarer than plain attacks. A successful always-plain accuracy score would be meaningless.

## Budget and partitions

Source inventory included marginal sign counts and XML spot checks. No predictive comparison yet. Use single-note, unique sounding bass attacks on the lowest staff, no ties, hidden or cross-staff targets, lower chords, active lower competitors or upper voice crossings. Exclude ambiguous grace hosts and unresolved spanning trill marks. Split at pauses, repeat/ending branches, staff ambiguities and movement boundaries. Exclude written grace motion from predictors. Keep repeats folded. Keep related movements together.

* Direct keyboard fit on Scarlatti K.1–30 where available, W. F. Bach's three sonatas and selected PDMX CC0 two-staff keyboard scores. Use a single edition per work. Require an ornament or a grace on **either** staff somewhere in each PDMX file as a minimal encoding check. Preserve unmarked movements in DCMLab sets. Use one separate PDMX group for the movements of each partita. Include the French keyboard settings, including Lully arrangements, as keyboard notation. No music outside those scores or anonymous performances.
* Development on the available Scarlatti K.31–60. Exclude higher numbers. Transfer on all twelve J. S. Bach English and French suites, C. P. E. Bach, and Couperin's treatise excluding prelude 8. Group by suite, Wq work and treatise. Other components have seen several of these scores. These are held by this model, never a fresh test of the entire player.
* Keep Couperin ensemble bass a separate comparison with split by concert, 1–10 training, 11–12 development, 13–14 and Parnasse evaluation. No concerts in the keyboard fit. Exclude organ pedal sources. No reward labels from listening.
* Train two regularized logit models on the same predictors, first sign versus plain, second family given sign. Compare constant, register and meter with duration, then neighbor rhythm, then full approach and exit. Fixed ridge 4 on main slopes, 3 on family slopes, .25 on intercepts. Maximum 30 Newton steps. Use no hyperparameter search. Shuffle whole labels within movement with seed 122222. Repeat the full fit omitting one training collection at a time. Report all development and transfer checks, retaining adverse results.
* Require lower mean sign log loss than constant, clock/register and shuffle across the three equally weighted keyboard test collections, with at least two collections improved versus clock/register. Within collection weight groups equally. Report pooled and family loss, within-movement matched-duration ordering and deletion results separately. Hold family-specific claims unless conditional family loss improves on the constant. Hold automatic deployment regardless. Use the same model code on disk and at training. Check a fixture first.
* On the shared playback study use the first qualifying matched change under the parent's fixed case order. Reject changes to structural bass attacks, upper contacts, figure coverage, neighboring semitone departures or arrivals, independent reset and hand checks. Keep reference and candidate separate. If predictive or physical checks fail, retain only diagnostics.

Before fitting, cap each keyboard or ensemble training work's raw effective count at 600, without inflating small works. Use the same weights for both stages and controls. This limits the influence of long PDMX files where the edition mostly spells out figuration. Omit the malformed MusicXML with a backup preceding a measure (1188146) and out-of-range positions found by the first feature check. Keep both exclusions visible in the audit.
