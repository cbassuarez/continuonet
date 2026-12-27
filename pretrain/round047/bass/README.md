# Left-hand evidence before R047

**Keep the turn explicit.** A decision between plain and one verified turn has much wider application than ranking eligible positions. Neither has independent training support for spontaneous use. The existing lower-hand labels answer different questions.

## How often would there be a choice?

The [R045 inventory](../../round045/inventory.py) verifies 384 paired R039 drafts and ordinary readings captured in [R040](../../round040/intent/README.md). Across 6,644 bass attacks, 130 readings added a left key. Every addition was a final octave, 76 above and 54 below. No left neighbor returns occurred. While 272 MIDI files changed between draft and delivery, every left attack, release, finger assignment and tempo map stayed unchanged. Count each pair once.

On the delivered readings, the R046 static pincé screen admitted **67 event positions across 39 of 192 harpsichord jobs**. The other 192 jobs used organ. These are preliminary opportunities, before insertion, fingering, acoustic checks or transport. The screen does not run the reader. It applies the existing protection and omission masks followed by the original opportunity function, with scoring disabled. Exposure to later right-hand notes makes this suitable only after planning.

| Panel | Harpsichord jobs | Admitted events | Jobs with ≥1 | Jobs with ≥2 | Jobs spanning different positions in the ground |
|---|---:|---:|---:|---:|---:|
| R028 | 48 | 11 | 10 | 1 | 0 |
| R035 | 48 | 10 | 8 | 2 | 0 |
| R038 | 48 | 3 | 3 | 0 | 0 |
| R039 | 48 | 43 | 18 | 15 | 4 |

The panels cover 34 first-cycle bass shapes after normalizing by starting pitch modulo 12 and ignoring rhythm. Only 11 shapes yield options across 13 distinct shape/position pairs. Of 504 harpsichord positions two events before a logged approach's destination, 27 passed across five shape/position pairs. Neither immediate approach nor arrival passed. These purpose-built grounds share designs and repeated motives. Do not treat seed, school, instrumentation or successive passes as independent works.

## What can be learned?

The [R027 metadata](../../round027/bass/README.md) record notation in exposed lower parts. Only its training partition enters this audit. Apply [R031's cadence exclusions](../../round031/evidence/README.md) and exclude the flagged BWV 906 arrangement. Then require known neighbors, all three bass pitches in MIDI 35–64, principal ≥48, duration 0.5–1.5 quarters and neither adjacent motion a unison or semitone. Finally test a written space proxy with ≥9 semitones to the nearest upper pitch if present and no fresh upper attack strictly inside the opening half-quarter. This last proxy lacks performed timing, auxiliary clearance, hand attribution and harmonic duties.

| Screen | Hosts | Groups | Single mordents | Positive groups | Distinct plain hosts in the same file and duration |
|---|---:|---:|---:|---:|---:|
| R027 train | 55,183 | 119 | 20 | 4 | 669 |
| After exclusions | 52,231 | 109 | 17 | 3 | 603 |
| Known neighbors and bass conditions | 7,661 | 107 | 4 | 2 | 48 |
| Plus written space | 3,159 | 90 | 2 | 1 | 6 |

Both final signs come from the same Lully keyboard arrangement. Excluding that one group leaves zero positives. The other two strict signs occur in BWV 827 under moving upper parts. Absence of a sign labels an unmarked host. It gives no verdict about a player's restraint or a listener's impression of clarity.

* [Specials](../../specials/left/README.md) and [R024](../../round024/bank/README.md) gave written placement and an explicit gesture. [R022](../../round022/README.md) protected the bass. [R023](../../round023/bass/README.md) and [R029](../../round029/breath/README.md) studied release and waiting. Their outcomes cannot label an ornament choice. The [timing sample](../../specials/returns.json) has six lower returns at three sites in one performer/work, none manually aligned.
* R027's matched ranking failed. [R031's adaptive model](../../round031/mark/README.md) lost to adapted clock/register, and the [common cadence evidence](../../round031/evidence/README.md) contains zero positive training signs at either arrival, approach or earlier host. [Verified physical examples](../../round031/physical/README.md) demonstrate feasibility only. [R032](../../round032/README.md) found no admissible fixed cut meeting the release test. The later upper-hand and continuity experiments reuse generated exercises. The R046 lower route still requires an explicit request.
* For a mechanical comparison, keep one earlier site fixed and compare plain against the requested turn. Include every refusal. Hold clock, registration, right hand, other keys and fingers fixed. Verify all three attacks after projection and the next principal, using [R031's committed-hand checks](../../round031/README.md). Keep crowded attacks, chromatic conflicts, obligatory moves, low bass, organ, discarded previews and ornament-off as negative controls. Measure next-bass masking separately from physical survival.
* For a musical gate, collect complete eligible plain and turned observations with hand attribution, performer, work, tempo, instrument and independently annotated cadence. Hold out whole works and performers. Compare with always plain, matched-rate random, clock/register and within-work duration-shuffled labels. Require grouped calibration before allowing automatic use. Forced successes, missing signs, unavailable notes and the player's own unchanged choices are unsuitable as human negatives.

## Reproduce

Run from the repository root with existing local metadata, R040 pairs and sealed R046 files. Only aggregate counts and work IDs are reported. Preserve the [source credits and research terms](../../round026/banks/inventory.json) and [original manifests](../../specials/left/sources.json). No new scores or recordings were accessed.

```sh
.venv/bin/python -IB pretrain/round047/bass/audit.py | cmp - pretrain/round047/bass/counts.json
```

In [counts.json](counts.json), written counts are [hosts, groups]. Plain alternatives are deduplicated across positives. Rejections count the first failed test only.
