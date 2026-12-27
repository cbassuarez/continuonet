# R022 · crossing a register

```text
I want the player to choose a reachable nearby position, a light distant grip,
a small lift before a distant entrance, or a full distant grip. Preserve the
written bass, required notes, hand solver and the preparation that makes the
landing intelligible. At 120 ms after the outgoing bass it can know the two
written events, the real upper contacts still down, and completed earlier joins.
Learn from the local ACoRD attacks and releases, including uneventful joins.
Against a geometry-only model and two prior joins on a different work, does
a longer sequence memory help? If either transfer or physical playback fails,
hold it. Show me a continuing phrase and a change of register at a new clause
and let me judge whether the player can move without breaking the line.
```

## Three possible decisions

* **How to cross registers.** A distant hand may release all keys briefly or enter with fewer fingers. MIDI exposes contacts. An octave doubling or an ornament in progress could masquerade as repositioning. The nearest available position or elapsed time alone may explain it.
* **Which key to keep.** In C minor, over A♭ going to G, G4 can remain physically down while C5 and F5 travel toward B4 (or B♭4) and D5. A correct pitch class on a new attack can fool a sustain metric. Nearest-common-key retention is an inexpensive rival. R013 already studied this.
* **When to answer a turn.** An older clause might invite a contrasting gesture. The same score locations can recur at the same meter. A beat-only predictor must be beaten before attributing that to memory.

Choose the first. An upper-hand gap is measurable and can change the sense of arrival. A required suspension keeps its exact key and has priority over movement. A gap can be left by articulation or a completed gesture without any deliberate preparation to move. These four mutually exclusive labels are physical proxies. They cannot identify a player's intention or supply a musicological definition of a clause.

## Observations fixed before training

Use the original ACoRD ZIP under the terms in [SOURCES](../../../player/SOURCES.md). Reproduce the existing aligner and use annotated bass links where available. Repeated takes and players are dependent. Keep works 1–3 for training, 4 for development, and 5 for one evaluation after freezing. The same seven players occur in all work groups. These partitions have been used by earlier research.

The decision for written event *i* observes the upper keys above the preceding bass still down 120 ms after that bass attack. ACoRD has no finger or hand labels. Remove matched bass attacks and retain upper contacts, with the same separation from the matched bass for generated actions. Exclude unclear/missing anchors, rest breaks, jumps across dropped events, intervals under 240 ms or over 4 s, absent grips, ambiguous duplicate contacts and oversized postures. Compare the midpoints of the extreme pitches of each grip at this 120 ms offset. The first upper entrance from 75 ms before to 120 ms after the target follows the latest upper release, with zero gap for overlap. A gap exceeding 250 ms is outside support. With no fresh entrance only a held grip is eligible. In order:

1. **near** if the absolute displacement is less than 5 semitones, including no change.
2. **breath** if the larger displacement follows a complete upper silence of 45–250 ms.
3. **thin** if the larger displacement ends with one or two upper keys.
4. **full** for remaining larger displacements to at least three keys.

Use downbeats as a separate *proxy stratum*. An explicit clause policy at playback must come from the surrounding player. Estimate elapsed clock only from completed intervals before the outgoing decision. Never use the target's performed onset or the continuation of any held contact for prediction. Censoring uses later timing only for assessing available outcomes. Feed only resolved earlier events into state. For unknown events, preserve the elapsed event count and mark missing observations.

## Budget and decision

1. Fix seed 22031. Split before all normalization. Fit performer/work/take-balanced categorical cross entropy on eligible joins. Use a train-prior constant, score/clock, current grip, recent (two earlier joins), and recent plus a recurrent memory of older completed observations. Train a negative control on permuted training labels. Check derivatives by central differences and a tiny fit. Shuffle only older observations as an additional diagnostic during evaluation.
2. Use up to 120 full-batch Adam updates, check every five, fixed width 12, at most two L2 penalties (0.0003, 0.003) per learned family. Choose the lowest development loss, breaking ties toward simpler arms. Compare post-training int8 weights against float. Trial blockwise int8 rounding of backward errors and gradients with full-precision accumulation and optimizer state. Report separately. Do not assume int8 kernels or throughput improvements.
3. Show all seven player-level changes, downbeat and large-move strata, calibration, source counts, class distribution and simple rivals. Require development and work-5 improvements over the best simpler model and at least five of seven evaluation players improving before suggesting a deeper model. For a memory claim require an advantage against altered older observations and preserved recent history. Require quantization loss within 0.001 nats/join of float on each evaluation split. Do not choose experiments by test results.
4. Reread packaged artifacts. Probe event-clock agreement on real generated R021 actions, intervening-history dependence, synthetic boundary cases, score mismatch and strictly causal observations. Never infer an audible change from different probabilities. Keep output changes, review and promotion separate. Retain failed runs. One short example and a repeated ground must survive entry checks without access to training files. The integrator owns realized comparisons and the unchanged R021 validator.

Do not use player-specific IDs, future labels, score occurrence indices or fitted inputs outside training works for learning.
