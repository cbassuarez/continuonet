# Where can the bass take one turn?

**Keep the pincé explicitly requested. The proposed ranking failed.** The added upper-part information did little to locate a written mordent where the player could use it. Among 13 original readings with more than one playable site, the new order moved the turn ten times. Average clearance was unchanged and the principal lost 32 ms of sustain after its return. No player default changed.

[Predeclared test](PLAN.md) · [Extraction](inventory.json) · [All comparisons](results.json) · [Sensitivity checks](sensitivity.json) · [Verified player panel](playing.json)

## Written evidence

[Reopen](collect27.py) only the [screened R026 editions](../../round026/banks/editions.json). Retain the local research terms and [archive credits](../../round026/banks/inventory.json), [S01 manifests](../../specials/left/sources.json) and [R024 selection](../../round024/bank/README.md). DCMLab keyboard archives carry CC BY-NC-SA 4.0 in their READMEs. PDMX members have CC0 or public-domain metadata and passed the R026 conflict check. Catalogue labels can miss arrangements. No downloaded material, generated variants or concert bass lines enter this study. All source attacks and replay details stay private.

Verify prior lower labels and features against the pinned S01 and R024 attack banks. Require an exposed single bass attack. Reject another sounding lower note, ties, crossings, ambiguous entries and unclear meter under [the original parser](../../specials/left/extract.py). Count new upper heads on the bass attack and inside its opening half-quarter, upper notes already sounding or tied, and nearest pitch clearance. Use a half-open interval truncated at the bass release. Tied heads count only toward occupancy. There is no grace timing or performed duration in these features.

Of 407 editions, five give no clean attacks. Exclude BWV 974 from fitting for sharing an informative 16-transition bass phrase with reserved material after transposition and duration normalization. R026 already screened upper phrases. Short or differently edited overlaps may remain. The remaining **103,003 lower attacks in 401 files and 233 groups** include 55,183 training attacks in 119 groups. Only 19 training groups have matched contrasts. The 106 training marks with contrasts include 20 single mordents. Only six of those mordents meet the placement screen. Handel and the additional R026 editions are reserved alongside the earlier held works. These scores have previous project exposure.

## Conditional ranking

[Fit](learn27.py) one ridge logistic comparison per marked host against plain alternatives within the **same file and exact written duration**. Each mark has unit mass, capped at ten units per work. Train on all lower sign families. At evaluation, give alternatives equal shares within a mark, then average marks within each work and works within each collection. Give each held collection with contrasts one vote. Half credit for ties. Scarlatti development stays separate. No result estimates the probability of adding an unsolicited turn. The plain label records absence of a written sign.

The placement screen requires MIDI 48 or higher, 0.5 to 1.5 quarters and no known contiguous repeat or semitone entering or leaving. It lacks sounding-hand, cadence, auxiliary and timing checks. Five held collections supplied 46 matched single mordents across ten groups. Twenty-two come from two C. P. E. Bach groups. Couperin contributes one mark, yet has the same weight as the five Bach suites with matches.

| Order | Matched accuracy | Pair loss | Brier |
| --- | ---: | ---: | ---: |
| Chance | .500 | .693 | .250 |
| Lower evidence only | .514 | .734 | .269 |
| Upper activity only | .593 | .671 | .239 |
| Both parts | .396 | .747 | .276 |
| R024 live rank | .746 | .572 | .194 |
| R024 refit on the same training files | .686 | .625 | .217 |

The joint model assigns .634 mean confidence to its preferred alternative. Shuffling training marks within file and duration gives .536 accuracy. A fixed [quiet upper heuristic](space27.py) gets .486. None of four training-source exclusions rescues the joint ranking. Even across all sign families on this screen, the joint estimate trails the bass-only comparison, .570 versus .593. The planned gate required better single-mordent ranking and loss improvements in three held collections with at least ten matched marks. Only two collections have that support. Neither improves in loss.

[Additional checks](sensitivity27.py) expose two risks.

- Requiring both adjacent lower notes to be known reduces support to 19 held mordents in seven groups. R024 live accuracy falls to .339, the clean refit to .338, the joint comparator to .393. The upper-only ablation reaches .613. One Buxtehude mark carries a third of this source average. Equal group weighting gives .384, .380, .428 and .574 respectively. The candidate sets changed along with the neighboring information.
- The R026 title screen admitted two scores with an arranger credit in the composer field. BWV 549 supplies all six additional held mordents, three in the placement comparison. Omitting it and refitting without BWV 906 gives .430 joint accuracy versus .529 for bass-only on 43 remaining marks. Restricting the known neighbors and target to the player's MIDI range 35–64 still leaves just 19 marks. One Buxtehude site changes its alternatives enough to move the overall result sharply. No automatic policy follows.

## What could actually play?

[Request one turn](play27.py) on the sealed R026 reader. Five original lines plus one school change, eight seeds each, give 48 ordinary trials. A further 15 controls cover a low line, rapid tempo, zero ornaments, organ, and all-light events. All 63 source readings played. Every negative control declined. The player screened 654 slots and found 49 possible turns in 32 readings. All 49 passed individual insertion and verification. The other slots include 82 crowded or competing upper attacks and 14 chromatic collisions. Every tested insertion preserved the clock, other MIDI notes, old fingers and voice obligations. The original principal finger returned after the auxiliary. Minimum subsequent sustain was 349 ms, or at least 67% of the original duration across the panel.

Reorder only those already verified sites whose written duration matches the default choice. Use the completed right hand on the same 960-tick clock. This post-solve comparison could never authorize a turn the existing guards declined. Only 13 trials have any choice.

| Placement | Changes from default | Closest upper interval in semitones | Right attacks near turn | Principal sustain in ms |
| --- | ---: | ---: | ---: | ---: |
| R024 default | 0 | 16.15 | 1.54 | 647 |
| First available | 11 | 17.15 | 1.69 | 609 |
| Quiet upper | 8 | 17.23 | 1.23 | 633 |
| Both parts | 10 | 16.15 | 1.54 | 615 |
| Upper only, exploratory | 8 | 17.15 | 1.38 | 619 |

Means span the 13 readings. Count right-hand contacts from the first bass strike to 65 ms after its return. Measure nearest sounding upper pitch relative to the principal in that window. These are mechanical proxies. Neither bass audibility nor listener preference has been established. The frozen timing prior itself comes from [six lower returns in one player's first work](../../specials/returns.json).

## Reproduce

From the checkout with the pinned local archives and reader, run one process at a time.

~~~sh
.venv/bin/python -IB pretrain/round027/bass/collect27.py
.venv/bin/python -IB pretrain/round027/bass/learn27.py
.venv/bin/python -IB pretrain/round027/bass/sensitivity27.py
.venv/bin/python -IB pretrain/round027/bass/play27.py
.venv/bin/python -IB pretrain/round027/bass/test27.py
~~~
