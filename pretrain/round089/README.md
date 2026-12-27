# R089 · Carry a note through the change of bass and return to it

[Local player](http://127.0.0.1:8823/labs/continuonet/) · [Start it](../../dev/README.md) · [Sealed reader](candidate.json) · [Four further keys](../round090/README.md)

## Listen

Each recording compares the same ordinary request, first R079 and then R089. The new readings come from the public reader with the site controls. The sampler uses unrounded times. The local links address the second take.

| Passage | Comparison | What to follow |
|---|---|---|
| [D minor to A major](http://127.0.0.1:8823/listen/source-r089-hold-major) | [Both takes](../../local/round089/continuonet-r089-hold-major.wav) | The D pressed above G sounds on into the B♭ chord. E–F–E returns to D before A arrives. |
| [G minor to D minor](http://127.0.0.1:8823/listen/source-r089-twice-minor) | [Both takes](../../local/round089/continuonet-r089-twice-minor.wav) | The held G comes back twice. |
| [C minor to G major](http://127.0.0.1:8823/listen/source-r089-trill-major) | [Both takes](../../local/round089/continuonet-r089-trill-major.wav) | The earlier trill survives a change of upper grip over A♭. |
| [E minor with 7–6](http://127.0.0.1:8823/listen/source-r089-suspension) | [Both takes](../../local/round089/continuonet-r089-suspension.wav) | The key returns within a single bass sound. |

The D minor listening note concerns the shared G–F–G inside the preceding roll. The B♭ above it falls just 38 ms before F. The listener located it at the second chord of both takes. Its spacing is still open in this checkpoint. Keep the later turn.

## What changed

* R077–079 let a half cadence finish with a quiet chord, a spread, a neighbor or a flourish. R077 tests a transfer from tonic choices. The [score comparison](../round076/README.md) does not establish any general increase in the intensity of a half cadence. R078 recognizes an isolated sign on the third. R079 keeps an earlier pickup available when the landing is reconsidered.
* R080–085 reconsider an unwanted doubling of a simple descending sixth. Preserve the bass, obligatory notes, prepared resolutions and the earlier fingers. Try a different position or a shared key. Retain the chosen figure where possible. [Measurements](../round085/panel80.json) separate actual contact from a voicing label.
* R086–089 use the proposed lift of a held principal to test when it can be struck again. Check the earlier fingers before accepting it. A conflicting return can be withdrawn. Give a promised seventh and an explicit octave priority. An adjustment of timing after the hand proposal can still move a lift or attack. Use the final events for measurement.

The [400-request check](regression.json) retained 403 holds and 220 motions. Compared with R085, [27 files changed](changes89.json), all with a newly detected return. All 36 pickups survived. [185 accepted native requests and 220 site responses](accepted.json) passed. The 3.12 exercise had 40 outward steps over ten seeds. [Six-key development](inspect86.json) still found 93 doublings in 480 occurrences, 73 in repeated phrases. The [third audit](sound83.json) checks both an early instant and an ornament which temporarily leaves a correctly attacked third.

The [browser worker and scheduler](fresh.json) matched all 301 native contacts in the 13 fresh readings. The [earlier reader](fresh079.json) matched 303. [480 links](routes.json) resolved. The [audio report](sound.json) measures the real site sampler. These checks establish playback and do not imply musical acceptance or deployment.

## Reproduce locally

This repository stores source, fitted study data, test descriptions and reports. Large input archives, listening files, builds and raw logs are local. Use the pinned R088 archive for the build, the earlier R075, R079 and R085 runs for comparisons, and the existing site checkout for browser work. The inherited [credits](../../player/SOURCES.md) apply. Neither private listening reference is in this work.

~~~sh
D=pretrain/round089
Y=.venv/bin/python
$Y -IB "$D/build.py"
$Y -IB pretrain/round078/regression.py 089 > local/round089/regression.log
$Y -IB pretrain/round078/accepted.py 089
for name in controls 312 stop internal repeat
do
  $Y -IB pretrain/round080/panel80.py 089 "$name"
done
$Y -IB pretrain/round086/inspect86.py 089
$Y -IB "$D/changes89.py" 089
$Y -IB pretrain/round083/sound83.py 089
for v in 079 089
do
  $Y -IB "$D/takes89.py" "$v"
  node pretrain/round024/pack.mjs "local/round089/$(jq -r .source pretrain/round$v/candidate.json)"
done
node "$D/links.mjs" local/round089/player-b4283d6045db
~~~

Use the [loopback instructions](../../dev/README.md). With the two original readers available on 8822 and 8823, run `node pretrain/round089/fresh.mjs 8822 before`, then `fresh.mjs 8823`, `audio.mjs 8823` and `routes.mjs 8823` from the same directory with Node.
