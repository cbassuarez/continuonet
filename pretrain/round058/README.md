# R058 · A sweep within a performance

[Play locally](http://127.0.0.1:8806/labs/continuonet/) · [Second-generation assessment](STATUS.md) · [Previous player](../round056/README.md) · [Plan](PLAN.md) · [Verification](receipt.json)

A requested brush used to start from an earlier version of the performance. It could remove the long arpeggio that led into it and the flourish that followed, even when the hand declined the brush. R058 makes the ordinary performance first. The local request then gets that hand, with the earlier timing, the planned ending and the measured memory intact.

## Listen

**A minor, 6/8.** [Automatic playing](../../local/round058/continuonet-wave-ordinary.wav) · [With three sweeps](../../local/round058/continuonet-wave.wav) · [Score with sweeps](http://127.0.0.1:8806/listen/return-r058-wave)

The player chooses 54 attacks over A, D and G in just over seven seconds. Listen for the change of direction on C at **7.14 s**. The right hand brushes up, down and up with two full lifts. The last A enters at **12.11 s**. Eight more attacks follow before the chord rings. The [ordinary score](http://127.0.0.1:8806/listen/source-r058-wave) has the same initial wave and flourish. Only the brushes were requested.

**A minor, 4/4.** [Automatic playing](../../local/round058/continuonet-circle-ordinary.wav) · [With three sweeps](../../local/round058/continuonet-circle.wav) · [Score with sweeps](http://127.0.0.1:8806/listen/return-r058-circle)

Here the rising figure circles through three harmonies. A5 repeats across the first bass change at **2.59 s**. The first 72 strikes span 8.44 seconds. Hear the brushes at **11.49 s** and the spread over the last A at **17.92 s**. [Ordinary score](http://127.0.0.1:8806/listen/source-r058-circle)

Two shorter comparisons isolate different questions.

* [Brush before A♭–G in C minor](../../local/round058/continuonet-brush.wav). The same bass starts at 0.80 and 6.92 seconds. The second reading lifts all three upper keys twice, for 95 and 88 ms. [Source](http://127.0.0.1:8806/listen/source-r058-brush) · [Requested](http://127.0.0.1:8806/listen/return-r058-brush)
* [Restored closing spread](../../local/round058/continuonet-spread.wav). A declined brush on R056 and R058, with final bass at 0.80 and 5.24 seconds. The closing F♯4 enters about 69 ms after the D on R056 and 147 ms after on R058. The second reading exactly matches [ordinary playing](http://127.0.0.1:8806/listen/source-r058-ending) on the same seed. [Declined](http://127.0.0.1:8806/listen/return-r058-ending)

These are original exercises played through the [site sampler](audio.json). Fresh single-pass Play with the written bass and fixed seed alone [reproduced both automatic readings](fresh.json). The UI supplied gigue and toccata respectively. The two settings are different pieces and do not test style recognition. The two extended examples came from the only unrequested long rolls among 42 [R056 ordinary controls](../round056/trials/README.md). Both were selected after seeing the results. The short C-minor example followed the selection rule in the plan. There are no listener ratings here.

## Reader and checks

The [builder](build.py) starts with R056, keeps automatic rise timing inside full performance planning, then offers an explicit turn or stroke. An earlier automatic rise keeps its [verified record](order58.py) and remains protected. The original named studies, continuous roll requests and explicit closing plans retain their own controls. The ordinary site and Python callers share one reader. The R057 pulse trial did not pass. No new fit, production change or deployment is included. The inherited [source notices and noncommercial share-alike terms](../../player/SOURCES.md) apply.

* [The 400 regression jobs](regression.json) kept identical MIDI, clock, fingers, actions and written events, including 403 retained joins and 220 directed motions. [All 185 native readings and 220 adapter responses](accepted.json) matched R056 on the delivered seeds. A malformed figure still failed at note index one.
* [44 earlier exercises](panel-058.json) each received ten separate requests. All 44 off controls and 317 declines retained the ordinary performance. The 79 successes include seven alternating brushes and eleven lower turns. Each preserved the unrelated fingers and contacts. None of the 44 ordinary jobs changed. [R056](panel-056.json) used a different reference on 40 calls over four exercises. Four off controls, 24 declines and 12 successful requests differed in the repair. Nine other R056 checks failed because they lost the record of an automatic decline. [Replaying those nine](trace.json) confirmed unchanged MIDI. No observation was dropped.
* [All 24 fresh brush declines](brush/README.md) now keep their original performance, restoring six closing spreads. [The handoff study](handoff/README.md) had 54 playable settings and the same two refusals on short returns. All 158 off or declined variants kept the complete played hand. Fifteen gestures passed. Seven requests shared the ordinary refusals. Three subsequent readings after altered prefixes were unchanged. This verifies consistency without showing that a later decision ought to differ.
* [Browser worker](worker.json) reproduced all eight complete readings and the previous checkpoint's versions from their actual configurations. [Notation and scheduling](route.json) passed through each target event. [All 338 saved addresses](routes.json) resolved. The sampler used native note times for the WAVs. The replay links use the existing saved-take codec with at most 2.5 ms rounding.

## Reproduce

Use the existing R056 archive, R057 reference captures, local site checkout and Python environment. The large panels take several minutes. Follow the [brush regression](brush/README.md) and [handoff steps](handoff/README.md) as well.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round058
Y=.venv/bin/python
P=$($Y -IB "$D/build.py")
$Y -IB "$D/regression.py"
$Y -IB "$D/accepted.py"
for version in 056 058
do
    $Y -IB "$D/panel.py" "$version"
    $Y -IB "$D/auditions.py" "$version"
done
$Y -IB "$D/trace.py" 056
node pretrain/round024/pack.mjs "$P"
node "$D/links.mjs" "$P"
$Y -B dev/check_server.py "$P"
$Y -B dev/serve.py --whole --port 8806 --player "$P" --takes local/round058/links.json
~~~

With R056 running on port 8805, use another shell for the browser checks. Browser sampler output can vary by a few low bits. The verifier checks the stored recording against its own render receipt.

~~~sh
D=pretrain/round058
node "$D/worker.mjs" 8806 "$D" 8805
node "$D/routes.mjs" 8806
node pretrain/round054/route.mjs 8806 "$D"
node "$D/fresh.mjs" 8806
node "$D/audio.mjs" 8806
.venv/bin/python -IB "$D/verify.py"
~~~
