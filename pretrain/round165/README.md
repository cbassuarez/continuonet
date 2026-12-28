# R165 · A return inside arpeggiando

[Plan](PLAN.md) · [Transfer design](TRANSFER.md) · [Controls and hands](measurements.json) · [Verification](proof.json) · [Audio windows](sound.json) · [Source identity](candidate.json)

The ordinary player may gather a three-key chord in the middle of a long wave and reverse direction, or sweep the other way after lifting the hand clear. A later grip may answer the first. The choice starts with a section the player has already decided to play. The lower hand, all six or nine individual key depressions, the first and last attack time, the next harmony and its position remain in place. In the gathered version, three of the original nine strikes occur at once, so there are seven separate onsets.

The two strokes retain uneven spacing from the earlier free brush. The middle chord has three distinct fingers. The edges of the gesture stay at least four earlier attacks and eight later attacks from the ends of the slot. An earlier R069 brush or a second answer requires at least two bass positions and 3.5 s of separation. A shorter, active spread, a substituted finger, a held connection, the sampled voices and the earlier lower clock can each preclude the gesture. Every accepted hand must retain all finger assignments outside the changed interval. A refusal returns to the earlier hand at the same seed.

The [new computation](heard165.py) hears the gathered chord when estimating the following five groupings. The earlier draws retain their original time positions. No altered grouping is allowed to displace a later decision. [R164](../round164/README.md) had two such conflicts among 30 subsequent forecasts. Here all 45 in development and 115 on new basses agreed with the eventual single strikes. This is a physical realization of a musical suggestion, with earlier learned group and release checks. No new performance entered a fit. Frequency and aesthetic preference remain open.

## First comparison and transfer

| Requests | Number | Waves | Changed readings | Two strokes | With a chord | Answered later |
|---|---:|---:|---:|---:|---:|---:|
| First twelve basses | 144 | 27 | 10 | 3 | 9 | 2 |
| Ten new basses, balanced draws | 160 | 33 | 17 | 2 | 15 | 0 |
| Same ten, consecutive seeds | 160 | 8 | 5 | 1 | 6 | 2 |
| Same ten, controls | 50 | 9 | 2 | 0 | 2 | 0 |

Only the two explicitly requested multi-bass waves changed among controls. All single gestures, fan requests, organ and zero controls held. This comparison covers 370 new requests on ten exercises. In the consecutive draws the median distances inside a stroke and to the next direction were 82 and 172 ms. The fingers rang together for a median 72 ms, then all came clear for 81 ms. On balanced draws the smallest observed overlap was 39.8 ms and smallest intervening clear space 67.5 ms. Nine earlier brush gestures across the first and first two transfer sets survived alongside new ones. The expectation of a later answer should remain modest. Only two of the eight ordinary waves received one.

[Independent reconstruction](measure165.py) checks actual MIDI and assigned fingers, the complete earlier grip, reversal contour, waiting and contact intervals, following group probabilities, outside fingers, lower notes, roll and timing. [Withdrawal and altered evidence](proof165.py) restores all 27 earlier waves without the new option and also restores all ten changed ones under forced failure. Edited releases, contacts, finger transfers, history and random draws were rejected.

Among 576 older style requests eight performances changed in two groups, each across four labels. All four styles in one group shared a changed opportunity. No new style discrimination is inferred. Of 364 earlier sections six changed in the same selected motion. Of 636 retained-voice requests, one minor example changed after its departure, with the entire arrival window preserved. [Reissue all fifteen differences](other165.py) to see them under the same contact checks. Late gesture changes do not imply a change of cadence rule. The older 16-event history test, repeated form comparisons, 274 division readings, 400 regression calls, 185 native and 220 adapter checks remain in the verification program.

## Listening on the same player

Run [the earlier turn](http://127.0.0.1:8845/listen/source-r165-turn), [gather a chord](http://127.0.0.1:8845/listen/source-r165-gather), [answer later](http://127.0.0.1:8845/listen/source-r165-reply), [change direction in the long section](http://127.0.0.1:8845/listen/source-r165-return), [lift on a passacaille](http://127.0.0.1:8845/listen/source-r165-lift), or [hear the unchanged brush](http://127.0.0.1:8845/listen/source-r165-hold). Five examples change and the last is a control. Local stereo excerpts in `local/round165/continuonet-r165-strokes.wav` use the same sampler, gain and acoustic lead-in. The three pairs are turn, gathered chord and later return, R161 first in each. `reply-phrase` and `return-phrase` under the same prefix include the moving passage from its beginning. The sound test checks a changed waveform in each marked interval and a matching lead-in. It supplies no listener votes.

The source is `local/round165/player-87834deebbb4.zip`. Use the existing `reader.chains` entry, model and dependency bundle. All 607 earlier and new listening routes were checked, including six new real Play requests without a saved performance, all 63 marked contacts at the sampler and all 1,350 contacts through saved-take replay. The app and worker interface are unchanged. These are local checks. No publication is implied.

## Reproduction

Use the project interpreter from the repository root with the earlier archives and study payloads available. The player itself needs none of those study inputs.

```sh
y=.venv/bin/python
d=pretrain/round165
l=local/round165
p=$l/player-87834deebbb4
for v in 164 165; do
  $y -IB pretrain/round$v/build.py
  $y -IB pretrain/round163/capture163.py $v first
done
$y -IB $d/studies165.py 164 ordinary
$y -IB $d/studies165.py 165
for v in 161 165; do
  $y -IB $d/transfer165.py $v
  $y -IB $d/other165.py $v
  $y -IB $d/takes165.py $v
done
node pretrain/round024/pack.mjs $p
node pretrain/round093/links.mjs $p 165
$y -B dev/serve.py --whole --port 8845 --player $p --takes $l/links.json
```

While the local server is running, in a second shell from the repository root, run the following commands.

```sh
node pretrain/round165/audio.mjs 8845 165
node pretrain/round093/routes.mjs 8845 165
node pretrain/round093/fresh.mjs 8845 after 165
node pretrain/round138/replay.mjs 8845 165
.venv/bin/python -IB pretrain/round165/verify165.py
```
