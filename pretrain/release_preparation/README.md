# Prepared fourths in the frozen readers

Shadow experiment only, 27 December 2026. No checkout edits, fitting, site prompt evaluation, model promotion or published player. The only scores run here are fresh, short synthetic exercises. No source draw or scoring depends on a site fixture, complaint, existing practice score or personal data. One CPU thread, serial execution. Both archives gave identical per-case records.

## Diagnosis

The supplied compatibility log already shows the same rejected action hashes in R165 and R167. It stops inside an assertion on the counterpoint dictionary. On seven independent exercises the same class of failure is present **at the first structural grip sample**, before the hand or timing plan. The failure is detected later by legacy06._check → assess10.validate → verify.inspect at the unprepared/parallel assertion. In all 34 affected places, the initial and final missing preparations matched. This demonstrates a pre-existing structural failure mode, not proof of the exact triggering progression in the site fixture.

In a descending bass step from a 6/5 harmony to a 4–3, the stock upper shapes can hold the exact fourth in the same sounding register and rank, or avoid parallel perfect intervals. In these examples they cannot do both. graph.py enumerates every incoming pair in the first stock graph. Across the 34 obligations there were 228 same-rank holds and **zero** surviving the existing parallel check. decisions.constraint assigns a finite cost of 35 to an unprepared shift versus 80 to a parallel. Sampling another seed cannot add an absent legal edge. The same obstruction occurs after a 6–5 and across a repeat in this set.

A separate seventh-chord failure appears when a preceding *bass* class is eligible for preparation in sonority9._allowed but absent from the nominal upper classes in decisions.constraint and voices.audit. In these exercises the guide audit is clean and the later sounded-key audit rejects. A seventh with an implied fifth may already have a usable grip. With a completely figured 7/5/3, none in this example can double that root.

## Experiment

On a preparation refusal only, shadow.py conditions the existing weighted graph on exact entry, step down in the same rank, required motions and zero structural parallels. If this graph is disconnected, it additionally offers a narrow version of the physical support from support23. A single sounding fourth occupies two guide coordinates, leaving room for a sounding fifth. The resolver requires the same guide rank to prepare and resolve the fourth, and the fifth to carry over the third. The old exclusions, register, explicit figures, random seed and weighted forward/backward draw remain in effect. Existing validators are never replaced. The mask is exact for this conservative subset of paths. It does not claim to enumerate all keyboard realizations.

For example, the new F-major explicit exercise gave upper guides [65,69,70] → [65,65,67] → [64,67,72]. The actual right-hand key 65 started at tick 109, continued through 5760 and released into 64 at 7200. Key 67 crossed that resolution from 5760 through 11390. The doubled coordinate adds no strike. study.py independently checks final verified MIDI, including exact hold, no restrike, exact step onset and sustained fifth in each dyad. Other reader checks apply as usual.

## Fixed study

Twelve separate five-pass organ exercises at seeds 76930 through 76941, one matched draw per case, on each archive. Two passed initially and were returned untouched. Of ten preparation refusals, eight recovered with 39 proved holds, including all 34 structurally blocked fourths in seven cases and five ordinary holds in one seventh case. Two remained refused. One seventh case failed the existing physical preparation assertion, and the full 7/5/3 had no path. The result was 10/12 verified on both versions with identical MIDI hashes for every success. These cases were deliberately constructed to test the mechanism. Counts do not estimate population coverage, musical preference or browser acceptance.

Keep any integration refusal-only. The new draw changed 213 of 245 initial guide grips across the eight recoveries, so the method can change much more than the failing chord. For production, integrate a scoped fallback into the ordinary graph builder and protect stage and retain the final MIDI proof. Avoid global monkeypatches outside this standalone test. Test the frozen integration separately after locking the method.

## Replay

From this directory, use the local frozen archives at the location set in run.py. Each zip digest is checked against its candidate pin. The scripts use the adjacent unpacked source directories. Outputs are written here.

```sh
for version in 165 167
do
  ../../.venv/bin/python -B run.py "$version"
  ../../.venv/bin/python -B graph.py "$version"
  ../../.venv/bin/python -B study.py "$version"
done
```

dev*.json records the earlier 16 exploratory requests per version. explore.py, count.py and stage.py are extra exploratory probes at seeds 76916–76917, separate from the 12-case comparison. graph*.json counts legal stock edges and triples. study*.json retains the source setups, failure stages and paths, per-key witnesses, checks and hashes. The two libraries and seeds are paired, not independent replications.
