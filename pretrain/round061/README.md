# R061 · Returning strokes and cadential support

[Play the held-note example](http://127.0.0.1:8809/listen/return-r061-held) · [Play the full wave](http://127.0.0.1:8809/listen/return-r061-wave) · [Instrument](http://127.0.0.1:8809/labs/continuonet/) · [Prior version](../round060/README.md) · [Verification](receipt.json)

Two fingers can sweep back across the same keys while another keeps the top voice sounding. A hand with all three keys free can make a single return in a shorter space. For an approach to a half cadence, the player checks whether the complete harmony sounds under the very key that will stay down. These decisions belong to the same reader that plays the rest of the passage. The release change can occur in ordinary playing. The extra strokes are still requested explicitly.

## Listen

Each comparison has 650 ms of silence between readings. These are original model exercises played through the site's harpsichord at the same gain. The first three compare the ordinary reading to a requested alternate on this checkpoint. The fourth compares checkpoints. The fifth changes the written third of the arrival.

| Comparison | What to follow | Second clip begins | Score |
|---|---|---:|---|
| [D held above two moving notes](../../local/round061/continuonet-held.wav) | F and B♭ rise, fall and rise again beneath the unbroken D. Listen 0.68 s into each clip. | 3.62 s | [Ordinary](http://127.0.0.1:8809/listen/source-r061-held) · [Return at 5.05 s](http://127.0.0.1:8809/listen/return-r061-held) |
| [Three moving keys](../../local/round061/continuonet-short.wav) | The opening G chord spreads and comes back in less than half a second. | 3.05 s | [Return at the opening](http://127.0.0.1:8809/listen/return-r061-short) |
| [G held above two moving notes](../../local/round061/continuonet-brush.wav) | D and B♭ go both ways in a short window. The second pass is less clear here. | 3.05 s | [Return at 2.50 s](http://127.0.0.1:8809/listen/return-r061-brush) |
| [Bass release](../../local/round061/continuonet-bass.wav) | First R060, then R061. Listen under the moving upper part as E♭ lasts another 1.385 s and still lifts before D. | 5.47 s | [E♭–D](http://127.0.0.1:8809/listen/source-r061-bass) |
| [Two destinations in C minor](../../local/round061/continuonet-thirds.wav) | G–C–F over A♭2 moves to G–B♮–D or G–B♭–D over G2. G4 stays down. The first G bass enters 2.08 s into each clip. | 4.12 s | [Major](http://127.0.0.1:8809/listen/source-r061-major) · [Minor](http://127.0.0.1:8809/listen/source-r061-minor) |

[Full held-note reading](../../local/round061/continuonet-held-full.wav) · [Short exercise](../../local/round061/continuonet-short-full.wav) · [Continuous arpeggiation with alternating strokes and final flourish](../../local/round061/continuonet-wave-full.wav). This last performance is unchanged from R060. The long motion runs across two bass changes. The explicit strokes enter around 8.24 s.

[Measured acoustic changes](acoustic.json) use short spectral windows centered near each restrike. All four extra attacks in the held-note reading and all three in the short exercise were stronger than both the same time in the ordinary reading and the preceding midpoint. The shorter pair surpassed the midpoint twice and the ordinary reference once. [Audio evidence](audio.json) also compares the underlying waveform under the prolonged E♭. These checks establish a changed signal. Musical preference remains open.

## What the evidence permits

* [Recorded arpeggiando](sound/README.md) includes 2,671 screened single sweeps on 549 contributing recordings. Five fully corroborated shared pivots survived a second search. A repeated three-key reversal with six consecutive attacks never passed. The separate [recorded key contacts](attack/README.md) gave seven reversals in 137 consecutive spreads. An upper voice held over unchanged repeating keys proved especially hard to establish. Neither result supports estimating how often to play a rasgueado-like stroke.
* [Keyboard motion](physical/README.md) tests the actual releases and transfers of the new explicitly composed movements. Nine previously successful full gestures remain. Of 59 earlier declines, 25 now play and 34 still decline. Six of those gains came from two of six additional bass designs. On all 68 requests, both ordinary and explicit-off performances are unchanged from R060. Seven approaches on this panel still lack the 80 ms target.
* [Bass articulation](bass/README.md) uses the measured 5th–95th percentile range of 356 long descents to limit a bass repair. A simple running summary outpredicted a recurrent network on two previously exposed test works, even after excluding the target musician. The recurrent fits, quantization experiments and returning-stroke timing fits remain outside playback.
* [Approaching V and v](arrival/README.md) requires actual overlap with the retained seventh on each side of the bass step. All four exposed misses improved, with two more improvements in a prior panel of 18 difficult requests. Of 48 joins on that panel, 16 remain short. The 96 fresh joins already passed and stayed unchanged. The 80 ms minimum is a design choice. Four [6/8 controls](arrival/player-15f7a68cc400-order.json) additionally verify the exact requested order with G3 on the right thumb for both qualities on both instruments.
* [Longer passages](long.json) preserved every existing roll, link and ending across 240 calls. Forty of 60 occurrences had the target support before and 60 after. These gains repeat two development cases across ten conditions each. There were 6,736 moving strikes with median spacing 84.8 ms, 120 seams and 16 shakes at the end with median interior spacing 84.8 ms. [Tempo changes](clock061.json) across two meters and four speeds moved the first eight elapsed attack gaps by at most 1.01 ms each. [Stress checks](stress.json) cover 5,760 synthetic transitions on the performance clock.

The [400 comparison calls](regression.json) kept 403 required holds and 220 directed motions. Three readings changed, each with one extended upper release and no new attack. [Accepted figures](accepted.json) also passed 185 native calls and 220 bridge replies. The [browser worker](worker.json) reproduced native MIDI and the complete schedules of 11 current takes and reproduced the prior MIDI from the same 11 requests. [Playback checks](route.json) observed the scheduled portion through each named gesture and the moving notation. [Fresh Play](fresh.json) returned all seven ordinary readings. The three single-pass requests matched their fixed seeds. The four multi-pass requests drew new seeds as designed and matched their own worker replies. [All 369 links](routes.json) resolve, including the previous 358. Packed timing error is at most 2.5 ms. There is one local model entry point, reader.chains. No production changes.

## Reproduce

From the repository root, use the existing R060 archive, V15 and ACoRD research files, development site, and local Pyodide runtime. The [recording](sound/README.md), [contact](attack/README.md), [learning](bass/README.md), [arrival](arrival/README.md) and [hand](physical/README.md) studies have individual reproduction steps. The bass inventory supplies the build range. Preserve the earlier server on port 8808 for paired checks. The recorded receipt covers one run. Timings, random multi-pass performances and browser renders can differ between runs.

~~~sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
Y=.venv/bin/python
D=pretrain/round061
L=local/round061
P=$L/player-15f7a68cc400
$Y -IB "$D/build.py"
$Y -IB "$D/regression.py"
$Y -IB "$D/accepted.py"
$Y -IB "$D/long.py"
$Y -IB "$D/clock.py" 061
$Y -IB "$D/stress.py"
$Y -IB "$D/auditions.py" 060
$Y -IB "$D/auditions.py" 061
node pretrain/round024/pack.mjs "$P"
node "$D/links.mjs" "$P"
$Y -B dev/check_server.py "$P"
$Y -B dev/serve.py --whole --port 8809 --player "$P" --takes "$L/links.json"
~~~

In another terminal run the browser checks and render the listening files.

~~~sh
D=pretrain/round061
node "$D/worker.mjs" 8809 "$D" 8808
node "$D/routes.mjs" 8809
node pretrain/round054/route.mjs 8809 "$D"
node "$D/fresh.mjs" 8809
node "$D/audio.mjs" 8809
.venv/bin/python -IB "$D/acoustic.py"
.venv/bin/python -IB "$D/verify.py" --check
~~~
