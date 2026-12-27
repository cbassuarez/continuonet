# How many fingers enter with a new bass?

A lower attack helps distinguish single keys from joined attacks. Evidence for choosing between two and three fingers is weaker. The player uses the change in odds at the bass and keeps the existing interior law.

[Screen](PLAN.md) · [Sources and exclusions](../../round062/written/inventory.json) · [Written counts](written.json) · [Performed counts](live.json) · [Locked comparison](LOCK.md) · [Fits](trained.json) · [Held losses](results.json) · [Transfer](transfer.json)

## Observations

The 153 eligible public-domain and CC0 editions yield 33,614 training attacks in 88 groups. A change of written duration is allowed. The upper staff can also be playing a melody. The other 18 groups contribute 8,225 attacks and the four external groups contribute 2,475. The performance study uses 175 ACoRD takes by seven players. At 24 ms tolerance, 4,133 training opportunities remain after requiring a valid predecessor. Anticipations, ambiguous groups, long gaps and late first groups break the history. Works 004 and 005 supply 2,188 and 2,602 tests. The two private recordings are absent from all these banks.

The three training works have 1,392 entries. Of those, 99 follow a previous attack by 77–236 ms. These divide into 59 single keys, 31 dyads and nine triples. The nine triples occur at five positions played by two musicians on 002 and four positions played by three musicians on 003. The narrower transfer subset with three or more prior groups has only 48 training cases. Several musicians realize the same bass. Counting those observations as independent works would overstate coverage.

## Pretraining and fine-tuning

Fit the binary decision to join and the conditional decision to add a third key independently. Combine the probabilities for the three possible outcomes. Report joint negative log likelihood in nats, with work means equally weighted and equal weights per musician in a work. Lower is better. Values below use signed-byte coefficients.

| Written training | Other works | Other composers |
|---|---:|---:|
| Constant | .2494 | .5629 |
| Bass onset | .2345 | .5411 |
| Onset and last group | .1176 | .2070 |
| Onset and up to eight groups | .1149 | .1926 |

Only the last-group model passed the complete written comparison. In the longer model, rounding reversed the entry-only comparison on catalogue works. Applying that written last-group fit directly to the two performance tests gave .7513 and 1.0629.

| Performance model | 004 | 005 | 004 player excluded | 005 player excluded |
|---|---:|---:|---:|---:|
| Constant | .7531 | .7698 | .7584 | .7878 |
| Bass onset alone | .5702 | .7038 | .5759 | .7117 |
| Onset plus last group | .5260 | .7086 | .5272 | .7203 |
| Onset plus eight groups | .5209 | .6997 | .5227 | .7126 |
| Onset after adaptation from written fit | .5683 | .7081 | .5745 | .7155 |

Longer history loses a small amount on 005 with musicians held out. Adaptation gives mixed results. Keep [the performance onset fit](onset65.json), estimated directly from the training musicians. Its joint Brier scores improve from .415 to .317 and .430 to .377. Its join losses improve from .577 to .409 and from .589 to .507. Conditional on a join, the triple loss improves on 004 (.676 to .623) and **worsens on 005** (.679 to .724). Inverting the lower attack cue gives joint losses of 1.315 and 1.202. This has not established a general rule for how often to play triads.

## Applying the result to a roll

The broad fit assigns .622 to joined groups at entries, too high after rapid attacks in both tests. The [transfer diagnostic](TRANSFER.md) uses its odds ratio at a change of bass in the existing stream of strokes. Nothing was refitted. In a long run of moving single keys a proposal for at least two rises from .0105 to .1284. Three keys get .0623 of that total probability mass. A failed grip may still become a smaller group.

On rapid entries with at least three earlier groups there are 17 decisions by four players on 004 and 22 by five on 005. With the previous top note assumed to have moved, using the relative change improves loss from 1.638 to .980 and from 2.247 to 1.277 over simply continuing the interior probability. Assuming the same top note gives gains on both as well. Against the broad prior the result improves on 004 and worsens on 005. These are very small, reused subsets. Only prior sizes were retained here. At the keyboard the actual preceding top notes are available. The movement and timing tests in the [played study](../README.md) remain separate.

Performance counts and coefficients are derived from ACoRD by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025). [Source credits](../../../player/SOURCES.md) · [CC BY-NC-SA 4.0](../../../player/ACoRD-LICENSE.txt).
