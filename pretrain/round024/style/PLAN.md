# Can the pulse identify the dance at equal tempo?

The full question concerns chaconne, passacaille and sicilienne on the same
bass and the same clock. The [R022 title study](../../round022/gesture/README.md)
identified no clean sicilienne recording in its fourteen labeled harpsichord
tracks. Normalized rhythm called every held recording a chaconne. The four
Couperin score movements fully confound dance with meter. Do not infer the
other hand, a performed gesture or the identity of an unknown dance from
those sources. No new recording rights, scoring instructions or votes.

## Test a narrower learned preference first

Use [R011](../../bars/README.md) prepared attack masks with the original
work split and hashes. Reuse of written evidence adds no new independent
source. Train one distribution for Pachelbel P.43 and one for Bach BWV 582.
Use the same simple triple bar, upper staff only, and retain complete counted
bars. Hold out both Buxtehude works, BuxWV 159 and 161, which give a same
composer comparison. Handel HWV 432 has four beats. Exclude it. No tuning.

* In bars with one or two on-pulse attacks predict which pulse is the
  exception. Condition on density and use one binary event per pulse.
  First, second and third each receive two pseudocounts in each stratum.
  A bar with no such contrast contributes no target. Exclude the unresolved
  seventeenth shape. Apply the identical rule separately to the presence of
  attacks inside a pulse. Treat the latter as a secondary question.
* Compare cross entropy at equal work weight against an equal mixture,
  flat thirds, the opposite label and rotating both fitted pulse distributions
  by one or two. Preserve sparse and empty cells. Remove exact repeated
  shapes within a work for a sensitivity check. For a second source compare
  the two DCML Couperin chaconnes at their written 3/8 pulses. Exclude
  pickups, ambiguous ties, endings and incomplete bars where identifiable.
  The 12/8 siciliennes cannot supply simple triple labels. Keep the source's
  existing split separate. This is an external check on one class only.
* At minimum require lower loss on **both** held works and both external
  chaconnes than the equal mixture and the opposite label, with gains over
  flat and rotated references in the held mean. Even success cannot support
  automatic performance policy given one training work per name. Never use
  the classifier to assign a label to its own training performance.

## Matched performance

On sealed R024 `1aad0e02855e`, compare unspecified, passacaille, chaconne
and sicilienne under the literal supported style strings. Audit alternative
spellings separately. Use 80 quarter notes per minute with every tempo
message fixed at 750000 microseconds per quarter, two statements on a
harpsichord with the ordinary continuo school. Check matching written
bass and exact tempo for every comparison. Use both 3/4 and 6/8 on each
exercise, comparing titles **within** each meter. These are different pulse
groupings even when bar lengths match.

* Use two four-bar exercises in C and D minor, with three bass attacks in
  each bar, a longer final note and seeds 241401 through 241408. Add an
  F ground with one bass attack per bar as a same-position control. Keep
  all declines, no seed retries. Read MIDI and the performance ledger.
* Compare changed attacks and releases, bass and supporting left hand,
  pulse and displacement, harmony, ornamental actions, successive statement
  changes, register and cadential windows. Keep policy score changes
  separate from actual completed sound. Inspect the first qualifying
  natural three-way difference. Report the ceiling for identifying an
  individual title from identical notes in each matched set.
* Where the named styles lack human evidence, use three explicit manual
  opportunity masks at the same count. For C in 3/4 expose a different
  one of the three written pulse positions on every bar, holding all
  else including style fixed. Compare the first eight seeds, preserve
  declines, save the first triplet with three differing upper attack
  sequences and matching bass and tempo. These are original editorial
  control examples. Do not associate the masks with specific dances or
  claim identification by ear. No new blind trial or UI change.

## Clock constraint

The reader rejects an explicit clock in its public configuration.
The fixed experiment uses the R023 controlled harness technique of inserting
a constant tempo trajectory at the call to `play.perform`, upstream of all
attacks. Keep the sealed files unchanged, verify every exported tempo message
and report this as a diagnostic constraint. Run the same matrix through the
normal reader at nominally 80 bpm to measure natural feedback separately.
The first C control was checked while identifying the clock boundary. The
D minor exercise, F ground and remaining seeds have yet to be played.

~~~text
C3*1 E3*1 A2*1 | F2*1 D3*1 G2*1 | A2*1 C3*1 F2*1 | D3*1 F2*1 G2*1
D3*1 F3*1 Bb2*1 | G2*1 E3:6*1 A2:#*1 | Bb2*1 D3*1 G2*1 | E3:6*1 G2*1 A2:#*1
F2*3 | D3*3 | Bb2*3 | C3*3
~~~

Each ends on a separate three-quarter tonic. Manual opportunity masks also
omit the closing slot. Hold tempo fixed and school and style unspecified.
Save the original fixed-clock MIDI at the first accepted triplet. Recheck
proposed masks in natural operation.

## Additional control after the manual pulse test

All eight fixed manual triplets changed the upper attacks. All eight also
changed the executed bass durations. Keep those results. Re-run the same
eight manual triplets at the same fixed clock with one extra constraint.
Use the unconstrained-ornament baseline's left-hand proposals inside the
solver as in R023's controlled experiment. Require identical baseline
replay before testing the masks. Preserve any declined attempts, and
require identical complete bass, left hand, registration and tempo for a
demonstration. Keep this control distinct from ordinary public behavior.
Also inspect the first C example with a two-way verified difference and
unchanged left hand under the fixed clock. Compare against both of its
ordinary natural arms. Do not present any examples as proven historically
representative of a named dance.

## Alias check

Test a narrow spelling normalization as an offline opt-in. Compare the
three-way natural C control at 241405, its fixed version and the D minor
6/8 counterexample at 241406, including declines. Keep explicit requests
and effective internal names separate. Avoid inventing a passacaille
policy or treating a translated name as evidence of transfer between
traditions. Check old and normalized spellings against the already saved
canonical outputs and monitor any change of eligibility or MIDI. Keep the
legacy route untouched.
