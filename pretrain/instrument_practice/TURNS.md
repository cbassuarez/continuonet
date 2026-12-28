# Does an upper key come back?

Before inspecting the results, distinguish the small *return to the same pitch* from the much broader [renewal proxy](DIVISIONS.md). A moving voice can visit a nearby key and return under a single bass. The projected viol can physically play one version of this action. Christopher Simpson discusses preserving the air by quick returns in [The Division-Viol, part III](https://www.musicologie.org/ancien/1987/1310130127.pdf#page=40). This does not establish an occurrence rate or transfer a keyboard player's decisions to a viol hand.

Use the same pinned ACoRD 001–003 training works, two previously studied reserve works, the prior four quarters and 750 ms cold start, and the pretraining and controls from the renewal study. Reject cells containing a harmonic change. Keep silent and unmarked opportunities in the denominator. Look for three contacts above the bass in sequence, beginning in the first third, visiting a pitch one to four semitones away and returning to the exact first key. Require each sound to last at least 50 ms, at least 70 ms between consecutive onsets, and a 50 ms margin after the last onset before the next bass. Ignore lower voices, looking at keys at least three semitones above the bass and at least MIDI 48. The event is retrospective and may conflate voices. As a stricter check use only gestures with all three onsets on the highest initiated note at that instant and no intervening attacks in that upper region. Count thirds separately. Paired studies of contact order still cannot label intentional ornaments.

Do not choose thresholds on the held works. Train the preinitialized, scratch, shuffled and reduced models exactly once. Require both complete held works to improve on clock alone, notation alone, scratch, context, shuffled labels and constant rate for both definitions. Also check signs of the two length coefficients. Make no change to the mounted player in this study.

Estimate association within the same written event across performances by pairing an earlier-clock prediction with a later-clock prediction differing by at least 20 percent. Use every such pair and give each written position equal weight. For the opposite comparison match a longer written duration to a shorter one within a performed take, at the same pulse and downbeat status with preceding-clock estimates within 10 percent. Require a 1.5-fold written difference. Give each represented take equal weight. In each comparison report all pairs, discordant pairs, represented groups and the mean paired incidence difference. These comparisons are dependent and descriptive. Unsupported contrasts must remain empty.

## Result

[The fit](fit_turns.py) initialized from printed signs and adapted on 8,308 single-harmony intervals in works 001–003. Of these, 126 had an eligible return and 51 met the stricter screen. In works 004–005 there were 168 and 63 respectively among 6,444 intervals. These are rare observations at the **keyboard**. An intervention at maximum intensity on a fully eligible, carefully chosen bass is a different denominator.

The joint fit failed both checks. The unrestricted fit put a positive coefficient on both log written duration and predicted time. On the stricter target the coefficient on predicted time turned negative when written value was also present. The simplified clock fit was better on all four work-by-target comparisons. The rate rival also beat the joint fit in all four. Loss is negative log probability per interval. See [the full controls](turns.json).

| Screen and work | Written + clock | Written | Clock | Constant rate |
| --- | ---: | ---: | ---: | ---: |
| Return, 004 | .16636 | .16765 | .14042 | .14206 |
| Return, 005 | .09485 | .09523 | .09039 | .09322 |
| Exposed, 004 | .05984 | .05880 | .05573 | .05474 |
| Exposed, 005 | .05251 | .05205 | .05081 | .05120 |

The paired checks give a reason to be cautious about transfer. At the same written position across takes, longer predicted time had lower incidence in each training work (−1.17, −0.14 and −0.59 percentage points) and higher incidence in the two reserved works (+2.37 and +1.07 points). Player and tempo can vary together. Matching similar predicted duration in seconds within a take left very few informative written-value pairs. In 004 only five out of 1,011 pairs gave different labels and in 005 only eight out of 292 differed. All thirteen favored the longer written value. Eight pairs can involve the same passage or player repeatedly. The 11.57-point equal-take contrast for 005 is especially sensitive to small groups.

Keep this head out of the player. In particular, the matched exercise about duration in the [overview](README.md#duration-in-print-and-performance) measures an intended response under intervention. It cannot supply the missing generalization evidence. Run `.venv/bin/python -IB pretrain/instrument_practice/fit_turns.py` from the checkout. The existing ACoRD and DCMLab [credits and terms](README.md#research-credits) apply.
