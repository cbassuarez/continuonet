# Does the written upper part leave room for the next bar?

Earlier dance terms changed few notes at matched tempo. The two-work
[R024 pulse comparison](../../round024/style/README.md) failed its held
controls. This experiment asks a different question. Given the meter and
the previous completed bar, how active is the next upper part, how does
it divide the pulse and does it withdraw before the barline? These are
written attacks and rests. Physical releases, touch, historical attribution
and a player's preference remain unobserved.

## Availability before measuring the targets

Use the local [PDMX edition](https://doi.org/10.5281/zenodo.15571083) only
where the catalog and source identify CC0 or Public Domain Mark and no
license conflict. First-pass metadata identified 138 nonconflict name hits,
including many generic folk dances, alternate editions, arrangements and
misleading matches. Inspect the part and meter headers before assigning
roles. Retain separate source, work, family and composer fields. Keep one
copy per movement. Fold variants of the same movement together even if
pitch, instrumentation or notation differ. Never count a different encoding
as independent. Log title conflicts, excluded material and source hashes.

* Primary C/P contrast uses only complete 3/4 bars of named chaconnes or
  passacailles, including Italian title variants. Lully contains both
  names. A keyboard reduction and a choral line still differ in texture.
  Separate composition-wide labels from the eight-bar passacaglia
  boundary for BWV 582. Use only the 168 complete variation bars in
  that edition. Exclude the fugue.
* The separate S/G check uses explicitly named siciliennes against named
  gigues from the same local collection, separately within 6/8 and 12/8.
  Preserve the two Stefani arias with the explicit subtitle Aria Siciliana
  in a separate group. Do not identify anonymous Sicilian dances,
  tarantellas or marches as siciliennes. Include other meters and controls
  for coverage only. Screen independently credited DCML Couperin movements
  outside training. Report any untestable title or meter combination.
* Admit the first upper written staff of a score only. Keep complete
  measures in score order with no expansion of repeated sections. Collapse
  simultaneous pitches. Ignore graces for onset counts. Tie continuations
  occupy time but do not add attacks. Break context at a bar with ambiguous
  duration, meter change, discontinuity, repeat or alternate ending. Check
  exact onset-shape and transposition-invariant fingerprints across works.
  A source revisited from R011 or R024 remains the same work.

## Decisions and compact representation

For each supported notated pulse count the presence of one or more
strictly interior upper attacks. The mean is the renewal probability.
The bar-level density classes are no attacks, at most one attack per
pulse on average, more than one up to two, and over two. Withdrawal
means at least a quarter pulse of complete written upper silence before
the barline. A fully silent bar has no withdrawal target. For binary
pulses distinguish attacks at 0 and 3/4 from 0 and 1/2. For compound
pulses distinguish 0, 1/2, 2/3 from 0, 1/3, 2/3. Require exactly the
specified positions and no others within the pulse. Keep the number
of ineligible groups visible.

Store anonymous count cubes by prior density and withdrawal, meter and
work. Keep no pitch or performed timing, staff content or chronological
sequence. Repeat the checks after discarding repeated pairs of adjacent
rhythmic shapes within each work. Use a separate count for skipped
measures and unscorable cells. No repertoire-specific tempo, future
contact, title, performer or composer may enter a title-free predictor.

## Fixed held comparisons

Use one entire composer at a time for testing. Separate the DCML source
and all known duplicate movements. Give equal mass to each composer,
then eligible work, then opportunities. Compare meter alone against
meter plus preceding density and preceding withdrawal. Within each
eligible exact meter, also compare adding title within the same previous
context, and the opposite title. Infer prior distributions by equal-work
and composer smoothing. Start with one uniform pseudo-work for a
meter marginal, then two prior work equivalents per finer conditional
stratum. No selecting parameters from held outcomes. A title contrast
requires both titles in training. Emit feature support counts, missing
groups and any unavailable prediction. No tempo or pitch features.

Report mean cross-entropy in nats and Brier loss, a change for each
work, whether composer wins outnumber losses, and the sensitivity to
repeated written shapes. Keep a title-specific decision only when both
titles have at least two independently held composers in the same meter,
each title improves average log and Brier losses against context alone,
overall loss beats swapped titles, and the repeated-shape control retains
the gain for both names. Audit concentration by instrument family and
language. An effect from the named scores alone never establishes a
difference in historical performance.

A title-independent context head needs both held losses improved overall,
improvement for a majority of held composers, lower log loss with repeated
shapes removed and a separate source with supported meters and the same
direction of mean change. Store the negative controls and abstain from
unsupported distinctions. An explicitly named score's descriptive
distribution can be auditioned as an exemplar if the title gate fails.
All player edits and audition tests belong to integration.
