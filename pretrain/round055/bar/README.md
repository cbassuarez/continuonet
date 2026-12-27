# Timing a single repeated key across a changing bar

**Keep the explicit R054 timing.** Only six observations in the estimation works fit the current timing screen. Two of three fitted cells each depend on one musician, and work 004 contains no matching example. The preceding host check below leaves one training example with the required context. This evidence cannot justify a new automatic sampler, a claim that independent timing is stylistically preferred or a change to the 260 ms limit.

## What was measured

The [plan](PLAN.md) uses the [R054 descriptors](../../round054/seams/README.md). The upper key attacks P ms before the new bass, lifts G−D ms before it and strikes again D ms after it. Its earlier press lasts P+D−G ms. The current setting (120, 62, 99) gives an 83 ms press and 99 ms reset. The only modeled timing is that pair.

Start with one same-key quick pair per changing interior barline where at least one attack has no other upper attack within 32 ms. Remove three joins with a possible neighbor return. Among 81 remaining pairs, 67 exceed 260 ms separation and 26 lift on or after the bass. These counts overlap. Require 145–260 ms between strikes, ≥49 ms reset, ≥45 ms first press, earlier release strictly before the bass, new strike strictly after it and ≥240 ms new press. The wider diagnostic changes only the ceiling to 450 ms. Both screens retain the source's ≤120 ms reset and ≤240 ms post-bass attack limits. No claim about the player's intent follows from this contact pattern.

Divide weighted spacing into thirds and keep each third's joint mean P,D,G. Give equal weight in order to work, musician, take and observation. The current screen's training mean is (190.1, 5.5, 82.3) ms and coordinate median (181.6, 2.3, 91.9) ms. The independent control combines all 27 combinations of the three choices per coordinate. This control has the same marginal timing distribution as the matched law when considered one coordinate at a time.

## Previously exposed held works

Energy score in ms equals the expected Euclidean distance to an observation minus half the expected distance between two independent draws. Lower scores indicate closer predictions. Work 004 has no eligible observation at 260 ms. These works were held out from fitting and previously studied.

| Ceiling | Work | Pairs | Musicians | Matched | Fixed | Mean | Median | Independent | Matched / independent excluding musician |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 260 | 005 | 3 | 2 | 36.13 | 105.26 | 42.92 | 46.05 | 33.36 | 42.72 / 40.42 |
| 450 | 004 | 4 | 2 | 35.02 | 190.95 | 47.55 | 41.50 | 32.66 | 33.74 / 31.76 |
| 450 | 005 | 20 | 4 | 72.91 | 208.26 | 94.17 | 90.27 | 70.78 | 75.21 / 72.60 |

Within each row the matched timing beats all fixed predictions for every musician. Independent recombination beats matched timing for every musician, also after excluding each test musician from all training works. Omitting the new key's 240 ms minimum leaves work 004 empty on the primary screen and preserves the aggregate ordering of matched versus independent in all observed rows. Repeated observations of a musician or site are dependent. The wider arm's 27 training pairs span five musicians and three works, yet one work contributes 87–93% of each cell's mass. The law gives two thirds of its mass to timings beyond the current ceiling.

## Secondary checks

All three current cells pass the unmodified R054 key scanner and timing limits under 19,881 ordered local tempo pairs per cell (40–180 integer quarter beats per minute at 960 PPQ). Realized intervals range from 178.13 to 224.02 ms, minimum reset 66.59 ms and minimum first press 85.60 ms. The shortest post-bass delay is just 1.08 ms. These are mechanical checks of the repeated pair. They do not verify a two-handed score or guarantee perceptible separation.

A post-hoc reconstruction checked the preceding key on the same pitch within the previous bass interval. All nine current pairs have no other upper attack between the 32 ms endpoint clusters. None is alone at both endpoints. One training case and two work 005 cases have a preceding host held ≥240 ms and released ≥48 ms before the earlier strike. Requiring both written spans ≥0.75 quarters, a bass and two other upper keys sounding for 32 ms at the second strike leaves one training case and one work 005 case. The wider comparison leaves three training cases, zero in 004 and one in 005. These screens cannot establish voice rank, harmonic correctness or fingering.

## Reproduction

From the repository root run `.venv/bin/python -IB pretrain/round055/bar/fit.py` then `.venv/bin/python -IB pretrain/round055/bar/check.py`. The [aggregate results](results.json) include script and scanner hashes, counts, concentration, timing checks, musician exclusions and coordinate errors. No new player code or recordings were produced.

Derived from ACoRD by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025). See the [source credits](../../../player/SOURCES.md) and [CC BY-NC-SA 4.0 terms](../../../player/ACoRD-LICENSE.txt).
