# R176 · Private timing study

This is a local personalization of the [R175 keyboard reader](../round175/README.md).
The tracked source contains no listener records, exact masks or fitted model.
Keep the fitted archive private. The release candidate for general use remains
separate from this study.

## Scope

Each disjoint, graded lasso contributes one observation. The feature extractor
sees only its selected contacts and their score clocks. A transition spanning
multiple native calls has a single averaged feature vector. No judgment is
assigned to a neighboring voice, an uncircled beat, an entire measure, or the
double bar following a marked final measure. The original grades stay intact.

The fit balances the influence of performances. It uses logistic regression
with a shared ridge penalty and local coefficients on the dimensions mentioned
in the writing. The person preparing a run reads the comments and assigns
specific costs to reduce. Multiple directions share one auxiliary weight.
A favorable phrase with a caveat can keep its grade and still invite a
local correction. Neither a grade nor a written direction establishes
a preference between the original and an unheard alternative.

The reader verifies a complete parent performance and checks a digest of
its MIDI, instrument and ordered actions. An unmatched reading receives
no adjustment. On a match, the fitted costs rank local proposals. The
private file holds membership, parameters and the feasible rank from a
chronological rehearsal. It contains no replacement note sequences.
The reader regenerates that proposal before keyboard commitment and
checks the full result again. It keeps the parent if the proposal fails.
This edition accepts timing changes only. The native hand check preserves
pitch, fingering, ranks, meter, tempo, bass, and continuity commitments.

## Evidence and limits

The study used 70 disjoint groups. Six overlapping ratings, two replay
marks without generation provenance and three ungraded comments added
no observations. Of 66 written comments reviewed, 36 had a direction
suitable for the fit. Two approved passages had specific local caveats.
With the proposed dimensions fixed, dropping the auxiliary text terms
removed four chosen candidates from the positive-scoring set and changed
the rank of one other.

The sealed reader changed 117 contacts within 21 lassos across seven of
nine development performances. All 2,830 contacts outside these 21 groups
were identical. The other 53 contacts in those groups were also unchanged.
The browser worker matched every native digest and schedule across 47
requests. Each pair produced different stereo samples through the same
instrument. Nine other seeds matched all 855 parent contacts. These are
scope and playback checks. No independent listening set was available.
Pitch, voice placement, register and generalization remain open.

## Verify locally

Run from the repository root with the archived R175 player and the
private fit present. The synthetic tests use no listener inputs. The
build takes a reviewed parameter file and reproduces the sealed reader.
Use a fresh ignored output path. Never use this artifact for publication.

~~~sh
y=.venv/bin/python
"$y" -IB pretrain/round176/test_lasso.py
"$y" -IB pretrain/round176/seal.py --weights local/training/lasso175/fit176/approved.json --out local/round176-check
cmp local/round176/candidate.json local/round176-check/candidate.json
~~~

The local study directory keeps the original export separate from the
fit, the manually coded directions, the replay and mask audit, and the
private comparison page. See [preparation](../../dev/training/PREPARE.md)
before collecting new data. No listener database changes are needed for
these comparisons.
