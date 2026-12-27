# Re-striking a key across a change of bass

**A quick repetition reached across the barline in 137 of 5,241 measured changes.** In 84 of those 137 the two attacks were not both part of simultaneous chord attacks. The [three timing choices](seam54.py) describe that narrower case. Keep selection explicit. The timing comparison reverses on one held work, and crossing neighbors remain sparse.

[Plan](PLAN.md) · [Counts and timing quartiles](results.json) · [Timing fit](timing.json) · [Checks](checks.json)

## How often?

| Join | Available | Earlier key held | Same key newly struck | Quick | Quick outside paired chord attacks | A–B–A |
|---|---:|---:|---:|---:|---:|---:|
| Bass changes at bar | 5,241 | 2,162 | 1,427 | 137 | 84 | 11 |
| Bass changes within bar | 8,634 | 5,325 | 1,411 | 139 | 99 | 56 |
| Bass repeats within bar | 951 | 715 | 88 | 12 | 4 | 1 |
| Final tonic | 162 | 84 | 48 | 0 | 0 | 0 |

The table counts joins. Different keys can satisfy different predicates on one join. No measured barline repeated the same bass key. The 162 final tonics have an immediately preceding measured interval. The [ending study](../terminal/README.md) also counts the 11 anchored final basses without that interval and measures activity started within the closing chord. A new strike of an upper key used on the approach differs from repeating that key after the final chord has arrived.

The comparison used 884 matched groups covering 3,681 bar and 5,258 inside-bar joins. Match work, player, take, both written durations and absolute bass-step category. Average the matched cell rates equally by musician within work, then work. Quick repeats occurred at 2.80% versus 1.30%, with the same direction in all five works. Removing paired chord attacks gave 1.57% versus .98%, reversing on works 003 and 005. A–B–A returns were .20% versus .37%. This comparison does not identify a preference for ornamental crossing. Common tones, voicing, articulation and harmony may differ.

## What reaches the boundary?

A quick repeat uses a fresh attack of the same pitch within 240 ms of the bass, 50–450 ms between strikes, a release gap of 8–120 ms and at least 20 ms duration each. Both attacks are part of a chord if another upper key starts within 32 ms at each. On the 84 remaining barline cases, the median prior attack was 283 ms before the bass. The previous release led the next strike by 91 ms, the strike came 50 ms after the bass and 0.4 ms after the first new upper key. These are separate medians.

The first post-boundary strike found another upper key held across the bass by ≥32 ms on both sides in 27/84. At that strike 52/84 had at least one other upper key sounding for 32 ms, and 21/84 had the bass plus two other upper keys throughout those 32 ms. Those 21 include nine with no such earlier carry. These checks do not verify harmony, hands, assigned fingers or voice obligations.

A neighboring return crosses from an earlier principal via a one- or two-semitone auxiliary to the same key. The [plan](PLAN.md) fixes gap and release linkage. Of 11 strict barline cases at eight positions by four musicians, nine had the auxiliary on the earlier side. Two included it on or after the new bass. Five maintained bass and two other keys for 32 ms from the new-side attack. Two showed overlap into that attack from the preceding different key. Allowing a simultaneous upper attack on the auxiliary increases the count to 13. The scarcity and uncertain voice assignment rule out a calibrated neighbor choice here.

## Learned timing, separate from placement

The [portable law](seam54.py) uses 46 earlier noncluster repetitions from 32 sites, 27 takes, five musicians, works 001–003. Two of these joins also contained a neighbor, one on the selected key. Equalize work, musician, take and observation in that order. Divide the weighted post-bass offset distribution into thirds and retain each bin's joint weighted means. The overall mean offset is +41.10 ms (SD 43.11), mean release lead 73.89 ms (SD 27.96). The first upper key arrives at mean +23.66 ms, leaving 17.43 ms on average to the new strike. Training measures differ from the pooled medians above.

| Mass | Strike after bass (ms) | Release before strike (ms) | Earlier release relative to bass (ms) |
|---:|---:|---:|---:|
| ⅓ | 7.405 | 81.838 | −74.433 |
| ⅓ | 21.927 | 70.761 | −48.834 |
| ⅓ | 93.955 | 69.061 | +24.894 |

The preceding attack is outside the fit. Only 3/46 training cases and 2/38 held cases began between −160 and −80 ms. At −120 ms these cells leave 45.6, 71.2 and 144.9 ms for the earlier key press. They supply no exemption from release, overlap, physical movement or harmonic duties.

Joint energy score in milliseconds, lower is closer to the two-dimensional observations. For each held observation use mean Euclidean distance to model draws minus half the expected distance between independent draws.

| Held work | Cases | Barline cells | Training mean | Inside-bar cells | Editorial +62 / 99 ms |
|---|---:|---:|---:|---:|---:|
| 004 | 9 | 85.28 | 98.13 | 61.35 | 84.71 |
| 005 | 29 | 35.74 | 48.83 | 36.14 | 50.37 |

The compact law improves over the single training mean on each held work. Inside-bar timing wins on 004, and the editorial value predicts individual release clearance better on both works. Three musicians supplied 004 and four supplied 005. These works were exposed during earlier studies. Timing results concern measured repetitions only.

## Evidence and reproduction

Recover 66,967 distinct contacts from existing alignment groups. Check every bass index and time against 16,122 MR05 measured intervals. Remove 1,134 without a following measured interval, apart from the terminal cases. Locate the barline by the next written quarter offset being zero. A prior held bass traversed a barline before 449 offbeat changes. Excluding those leaves 135 quick repeats and 55 neighbors across 8,185 inside-bar changes. Manually anchored changes supply 28 quick repeats in 1,044 barline changes and 24 in 1,723 inside-bar changes.

Run `.venv/bin/python -IB` on [measure.py](measure.py), [fit.py](fit.py), then [check.py](check.py) in this directory. The checks include 13 constructed controls and exact regeneration of the portable values. The scripts read existing local timing records only. They write aggregates and the three cells.

Derived from ACoRD by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025). See the [source credits](../../../player/SOURCES.md) and [CC BY-NC-SA 4.0 terms](../../../player/ACoRD-LICENSE.txt).
