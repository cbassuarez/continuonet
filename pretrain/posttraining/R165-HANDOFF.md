# R165 post-training evidence

**Keep the native reader and weights unchanged.** These offline experiments run on R165 `87834deebbb4`. No implementation, UI, port, data, model file or extra inference pass is required in the release. No participant ratings entered either study.

Each study froze its candidates before 48 fresh synthetic readings in 24 families. The comparison allowed two alternative trials at a long tonic chord, preserving the original when the proposal or its following hand failed. Positive totals mean less time with the third at least 12 dB below both the root and fifth in separate room renders. The mix column measures change versus native in lower-quartile contribution of the third when that pitch class is omitted from a second render.

| Study | Student vs native | Explicit balance rule vs native | Student vs projection-guided child | Mix dB, mean [95% family interval] |
| --- | ---: | ---: | ---: | ---: |
| 16 | +2,675 ms | +3,100 ms | 0 ms | −0.016 [−0.727, +0.689] |
| 17 | +2,200 ms | +2,600 ms | 0 ms | +0.142 [−0.123, +0.387] |

Study 16’s student and projection guides chose identical lessons. Study 17 varied the second lesson using the learned difference from projected balance. Nine lesson sets changed relative to inherited guidance, with no change to final delivery between those children. Seven edits left the third itself unchanged while the surrounding voices accounted for 1,175 ms of the measured gain. Neither study establishes a listening preference or a recursive improvement.

Ordering proposals that disturb incoming releases last reduced the rule’s actual reader calls from 87 to 83 and 84 to 81 with identical outputs. These are offline counts. No live latency benefit has been demonstrated. Keep the final verifier.

For feedback, preserve the heard take, reader, settings, scope and exact window. A mark on a measure describes that realization. A transition requires both hands through the following grip. An ending requires the terminal bass, directed voices and release. Keep unreviewed material unlabeled. Reserve disjoint families before fitting and collect an explicit comparison before using a pairwise target. Separate positive and negative single-take marks from ties and abstentions.

Run the adjacent `verify_r165.py` with Python 3.10 or later for aggregate arithmetic. Add `--archive local/posttraining` from the research checkout to verify pinned local records, recompute joint totals from stored frame levels, compare paired deliveries and check the observed calls. The isolated archive also verified 34 fitted parameter vectors, 1,031 labels, 8,160 evaluation records and 96 confirmation replays across both studies. Keep all exercises, models and audio local.
