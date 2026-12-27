# R106 · A figure through a strain

[Two returns with the same lead-in](../../local/round106/continuonet-r106-return.wav) · [First statement in motion](http://127.0.0.1:8827/listen/source-r106-early) · [Fourth in motion](http://127.0.0.1:8827/listen/source-r106-late) · [Folia](http://127.0.0.1:8827/listen/source-r106-folia) · [Italian ground](http://127.0.0.1:8827/listen/source-r106-italian)

## What the player heard

[Two ordinary histories](history.json) start differently. One opens with an 85-attack wave, the other with a lighter texture. Two identical eight-chord statements follow. Their MIDI digests, scheduled keys, pauses, assignments and the 16-event context at the return agree. Only the older observation of the first statement differs in the body of the continuation. At the fourth entry with seed 790008 the first player holds back. The second rolls through six chords, 87 attacks over about 7.7 seconds. In [the deletion control](history106.py), withholding that oldest observation makes both contexts and both results agree. The [sound check](sound.json) includes 90 shared contacts and about 20 seconds of shared sampled sound aligned from the first common attack. The short comparison starts at the penultimate bass before each return. The full takes stop at the fourth cut.

This pair is a selected demonstration. The memory stores a compact record of eight complete statements. The last three affect the current probability, the older count can raise it during a long lull. This is an editorial response to an actual played event. There was no new fit. A declined attempt cannot put a roll in the history. The underlying pulse and formation memories remain available. The summarized past excludes previews. Only verified complete statements before the cut can be carried to the next call.

## How it works

[Plan](PLAN.md) · [Written structure and observed contacts](form106.py) · [Selection](section106.py) · [Pinned integration](build.py)

Identify a repeated passage by meter, relative bass intervals, lengths and figures. Look for the recovery of a substantial opening at a cadence, or a balanced interior half close. A free figure can own the entire statement or a section of it. The current reader offers one such design per request. It can span several runs separated by written obligations. Each run uses the same basic motion. The player must realize every proposed event. At least two harmonies, 2.7 seconds and 40% of the written section are required. Changes in actual tempo can give a slightly different fraction in seconds. Revisit occupied fingers on the newly chosen route. Preserve earlier promises outside the route, including between runs. The original elapsed-time motor, physical and counterpoint checks, isolated elisions, explicit studies and ending solver still apply. The chance, eligibility and thresholds are priors.

## Evidence

[Measurements](sections.json) cover the 160 [development readings](../round105/README.md), six [new grounds](trials106.py) with 96 fresh ordinary seeds, a separate set of 72 draws conditioned on passing a probability threshold, and 36 lower-intensity controls. All 364 completed. In the ordinary new sample 11 of 14 proposals played, with 1,316 right-hand attacks. Median gap was 84.4 ms, median span 9.28 s and longest consecutive run ten harmonies. Nine covered 60% or more of their statement in elapsed time. These observations concern generated behavior on a small number of scores.

The first panel yielded only 13 of 30, compared with 12 of 30 earlier. Five carried a repeat or neighbor through a bar. In a three-pass example the reader tried 30 unsuccessful alternatives. The opening Folia figure still falls away abruptly before a longer run. Investigate moving the free fingers around held voices and bounding retries before promotion.

[400 regression requests](regression.json) preserved the 403 holds and 220 directional marks in the comparison. [185 native and 220 adapter requests](accepted.json) passed. [Two fresh browser checks](fresh.json) matched 345 scheduled notes including eight individual sampler calls. [510 local paths](routes.json) include all earlier takes. No production files changed.

## Recheck

With the local archives, pinned site and Python environment available, run the following from the repository root.

```sh
v=.venv/bin/python
d=pretrain/round106
l=local/round106
$v -IB "$d/build.py"
$v -IB pretrain/round078/regression.py 106
$v -IB pretrain/round078/accepted.py 106
for g in dev fresh draw off
do
  $v -IB "$d/sections106.py" 106 "$g"
done
$v -IB "$d/summary106.py" 106
$v -IB "$d/history106.py" 106
for r in 104 106
do
  $v -IB "$d/takes106.py" "$r"
  p="$l/$(jq -r .source pretrain/round$r/candidate.json)"
  node pretrain/round024/pack.mjs "$p"
done
node pretrain/round093/links.mjs "$p" 106
$v -Bu dev/serve.py --whole --port 8827 --player "$p" --takes "$l/links.json"
```

In another shell run `node pretrain/round106/audio.mjs 8827 106`, then `node pretrain/round093/routes.mjs 8827 106` and `node pretrain/round093/fresh.mjs 8827 after 106`.
