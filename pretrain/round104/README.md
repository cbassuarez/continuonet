# R104 · A small turn in the left hand

[Open the local player](http://127.0.0.1:8826/labs/continuonet/) · [Hear three pairs](../../local/round104/continuonet-r104-bass.wav) · [Earlier player](../round095/README.md)

Each short comparison plays the earlier reading first. Listen to the bass about 1.5 seconds into each half. The second pass touches a neighbor and returns. The other hand has exactly the same pitches, times and fingers.

| Full performance | Short comparison | Written event counting from one |
|---|---|---:|
| [Folia](http://127.0.0.1:8826/listen/source-r104-folia) | [F3, E3, F3](../../local/round104/continuonet-r104-folia.wav) | 5 |
| [Later Folia](http://127.0.0.1:8826/listen/source-r104-late) | [F3, G3, F3 after the spread](../../local/round104/continuonet-r104-late.wav) | 15 |
| [Passamezzo antico](http://127.0.0.1:8826/listen/source-r104-antico) | [A low return after the chord opens](../../local/round104/continuonet-r104-antico.wav) | 2 |
| [Italian ground](http://127.0.0.1:8826/listen/source-r104-italian) | [C3, D3, C3](../../local/round104/continuonet-r104-italian.wav) | 3 |
| [Romanesca](http://127.0.0.1:8826/listen/source-r104-romanesca) | [F3, E-flat3, F3](../../local/round104/continuonet-r104-romanesca.wav) | 2 |
| [Unchanged control](http://127.0.0.1:8826/listen/source-r104-plain) | Same Passamezzo seed at moderate | — |

## Frequency and limits

The [matched set](audit.json) compares both readers on the same 96 requests per intensity across eight grounds, including open and counted performances. In 840 written attacks per setting there were 0 turns at moderate, 9 at rich and 18 at florid. The rate is an editorial choice. The [R024 clock](../round024/bank/README.md) is based on a small performance sample. Its sign model can rank short lower hosts. Long hosts and the upper touch have no learned placement label. The default onset gaps are about 91 and 80 ms. A later entry waits 150 ms more and still has to fit in the first third of the host.

All 384 shared-adapter calls in each version completed. In 50 revised readings, there were **53 turns**, 25 below and 28 above, on 3,916 written bass positions before added endings or previews. The two sets of Folia requests and the three-pass controls have different exposures. These are repetitions of a small number of scores. Thirteen gestures needed another finger on their own principal. The approach and departure must remain playable, with a return of at least 310 ms and at least 55% of the old sounding length. The shortest observed return was 686 ms. The upper hand, written input and tempo map were unchanged across the paired runs.

The G-major chaconne still has no turn on these seeds. The low bass, a chromatic step and the two protected cadential positions rule out the interior hosts. The organ, declined explicit study, ordinary lower intensity, certified whole strokes, occupied fingers and the cut itself remain protected. The [projection checks](guard.json) remove part of a turn and require restoration of its whole principal. A different eligible event can be chosen where a rest or a light slot rules out the first.

## Delivery

The developer bridge now sends the existing school, amount and light positions directly to the same reader. Previously the site precomputed omissions and discarded the amount, so a moderate hand could look florid to subsequent decisions. No deployed site files changed. [Fresh browser results](fresh.json) match all 437 contacts in six scores. The five turns also match all 15 individual key calls at the keyboard. [Sampler checks](sound.json) remove each new contact separately in a diagnostic render to check that each changes the sound. This proves a signal change. Musical approval is open.

[Build](build.py) · [Study](PLAN.md) · [Inherited cases](regression.json) · [Earlier accepted requests](accepted.json) · [506 saved links](routes.json) · [Parameter count](parameters.json)

From the root, run the following with the pinned R095 bundle and local site available. The historical regression runner and accepted cases use their original adapters. The panel and fresh browser runs check the updated adapter.

```sh
v=.venv/bin/python
d=pretrain/round104
l=local/round104
$v -IB "$d/build.py"
$v -IB pretrain/round078/regression.py 104
$v -IB pretrain/round078/accepted.py 104
for r in 095 104
do
  $v -IB "$d/panel104.py" "$r"
  $v -IB "$d/takes104.py" "$r"
  node pretrain/round024/pack.mjs "$l/$(jq -r .source pretrain/round$r/candidate.json)"
done
$v -IB "$d/audit104.py"
$v -IB "$d/guard104.py"
p=$l/$(jq -r .source "$d/candidate.json")
node pretrain/round093/links.mjs "$p" 104
$v -B dev/check_server.py "$p"
$v -B dev/serve.py --whole --port 8826 --player "$p" --takes "$l/links.json"
```

While that server is running, use a second shell for the browser and evidence checks.

```sh
node pretrain/round093/fresh.mjs 8826 after 104
node pretrain/round104/audio.mjs 8826 104
node pretrain/round093/routes.mjs 8826 104
.venv/bin/python -IB pretrain/round104/verify104.py
```
