# R095 · Space within a short figure

[Ordinary local player](http://127.0.0.1:8825/labs/continuonet/) · [Hear just the opening](../../local/round095/continuonet-r095-opening.wav) · [Full pair](../../local/round095/continuonet-r095-hold-major.wav) · [Open the revised reading](http://127.0.0.1:8825/listen/source-r095-hold-major)

In the comparison, R089 plays first. Listen to the B♭ between the G and F in the middle of the first phrase. The B♭ to F interval grows from **38 to 120 ms**. G–F–G now takes 303 ms in place of 211. The bass and first G keep their attacks. The later hand still holds D across the bar and moves E–F–E–D. Its timing shifts slightly. The A bass moves 1.7 ms. Both the [major third](http://127.0.0.1:8825/listen/source-r095-hold-major) and [minor third](http://127.0.0.1:8825/listen/source-r095-hold-minor) have this opening.

* [A crowded opening in D minor](../../local/round095/continuonet-r095-pulse.wav) or [play it](http://127.0.0.1:8825/listen/source-r095-pulse). A 37 ms space becomes 96 ms. Earlier trials delayed a later bass by 264 ms. It now moves 2.8 ms.
* [A settled resolution](http://127.0.0.1:8825/listen/source-r095-settled) stays down under the moving finger. [The inner-voice comparison](../../local/round095/continuonet-r095-inner.wav) exposes a remaining effect on the final release.
* [One recovered slide](http://127.0.0.1:8825/listen/source-r095-slide) preserves the F under the last attack. [An already spaced chord](http://127.0.0.1:8825/listen/source-r095-spaced) plays identically in R089 and R095.

## What changed

[R092](../round092/README.md) estimated two short gaps from 164 recorded alternations. The decision to make room after a rolled note is a listening judgment. [R093](../round093/README.md) waits for the actual proposed chord on the keyboard and protects a separate opening slide. [R094](../round094/README.md) lets an earlier resolution stay down. [R095](build.py) limits added time using the [group-weighted upper quartile](span.json) of complete three-note spans, 360.156 ms before tick rounding. The estimate ranges from 333 to 389 ms when one player is left out. It never shortens a longer figure, and it leaves deliberate simultaneous groups, extended trills and arpeggiando alone.

The [archive count](parameters.json) is **36,244 fitted slots**, including controls, alternate fits and quantized coefficients counted once. The two interval estimates add two to the [R089 count](../round089/parameters.json). The empirical cap, lookup counts, instrument samples, executable rules and quantization scales are separate. Neither listening reference enters this work.

## Where the change reaches the keys

All totals below compare verified R095 with R089. Identical means byte-identical MIDI. Each panel has its own purpose. Do not add repeated configurations as independent musical evidence.

| Panel | Requests | Identical | Changed | Recovered | Largest paired bass onset shift |
|---|---:|---:|---:|---:|---:|
| Listening | 13 | 11 | 2 | 0 | 1.72 ms |
| Earlier two-bar | 384 | 384 | 0 | 0 | 0 |
| Other keys | 384 | 382 | 2 | 0 | 0.22 ms |
| Enriched for crowding | 2,592 | 2,580 | 11 | 1 | 12.75 ms |
| Inherited | 400 | 382 | 18 | 0 | 1.44 ms |
| Longer, six meters | 576 | 576 | 0 | 0 | 0 |

[Direct timing audit](audit95.json) · [Short returns and step tests](spacing92.json) · [Longer inputs](cross95.py) · [Playing checks](accepted.json) · [Rebuild proof](receipt.json)

The pressure set contains 72 short returns, 25 overlapping a spread. Of twelve under 60 ms, eleven opened. In 927628 an independent entry still comes between attacks, leaving 54 ms. There were no new refusals, changes to ordered pitches, lower key ticks or fingers, lost steps or altered ending choices. In the 400 inherited readings, two right-hand finger assignments and two preliminary ending timings changed. Neither preliminary difference exceeds a tick. In 927603, seven right-hand assignments change and the final bass releases 87.6 ms sooner despite unchanged ticks. The subsequent pulse responds to actual contacts. [The release probe](../round096/README.md) records why the alternative was declined.

All 13 listening cases match R093 exactly. The [site check](fresh.json) removes the saved playback from each link, runs the real worker, and matches all 212 contacts in twelve fresh readings to Python and the actual scheduler. [R089](fresh089.json) plays the eleven previously available readings with 196 contacts. The [500 links](routes.json) preserve each older fragment, with the same site UI, bridge and sampler. [Audio checks](sound.json) compare output at the same gains. This is a local research checkpoint. The public release is unchanged.

## Reproduce

Use the existing local licensed data and R089 player, sources and takes. One thread per numerical library suffices. The folder under local holds disposable raw receipts. Run from the repository root.

~~~sh
y=.venv/bin/python
d=pretrain/round092
s=pretrain/round095
$y -IB $d/contacts92.py
$y -IB $d/fit92.py fit
$y -IB $d/fit92.py check
$y -IB $d/requests92.py
$y -IB $s/span95.py
for v in 092 093 094 095
do
  $y -IB pretrain/round$v/build.py
done
for v in 089 092 093 094 095
do
  $y -IB $d/capture92.py $v listening early
  if test "$v" != 092
  then
    $y -IB $d/capture92.py $v later
  fi
  $y -IB $d/dense92.py $v
done
$y -IB $d/compare92.py 092 093 094 095
for v in 089 095
do
  $y -IB $s/cross95.py $v
done
for v in 093 095
do
  $y -IB pretrain/round078/regression.py $v
  $y -IB pretrain/round078/accepted.py $v
done
$y -IB pretrain/round089/count89.py 089 093 095
$y -IB $s/audit95.py 093 095
~~~

With R089 on port 8823 and the earlier R093 links already present, prepare the local examples. For R093 itself substitute 093 and port 8824. The shared harness is under R093.

~~~sh
h=pretrain/round093
for v in 089 095
do
  p=local/round095/$(jq -r .source pretrain/round$v/candidate.json)
  .venv/bin/python -IB $h/takes93.py $v 095
  node pretrain/round024/pack.mjs "$p"
done
node $h/links.mjs "$p" 095
.venv/bin/python -B dev/serve.py --whole --port 8825 --player "$p" --takes local/round095/links.json
~~~

In another terminal with the server running, use the local site checkout and Chromium.

~~~sh
h=pretrain/round093
node $h/audio.mjs 8825 095
node $h/routes.mjs 8825 095
node $h/fresh.mjs 8825 after 095
node $h/fresh.mjs 8823 before 095
.venv/bin/python -IB pretrain/round095/verify95.py
~~~
