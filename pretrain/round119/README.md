# R119 · A hand can answer the pulse

[Plan and sources](PLAN.md) · [Shared forecast](../round118/README.md) · [Reader](dance119.py) · [Player on 8835](http://127.0.0.1:8835/labs/continuonet/)

At a suitable point in a triple or compound bar a free finger can stay on a shared key, lift for the next chord or answer inside the present one. A third option is to favor an existing division which has that rhythm. The local hand checks run before the note is accepted. The tempo, history, obligations and final audit belong to the existing reader.

The chaconne favors several fingers together, the passacaille a single continuing part and the sicilienne an answer two thirds of the way through a dotted beat. These are playing directions. The written evidence supports forecasting **how the hand enters from what the hand just did**. It did poorly at learning character from a title. 3/2 uses the 3/4 forecast over three longer pulses and 12/8 reuses 6/8 by half-bar.

## What changed

In the 576 [development readings](styles.json), 34 of 48 chaconne / passacaille pairs in triple meter changed and 28 of 48 air / sicilienne pairs in compound meter changed. Neither contrast reached the [previous player](base.json) in those meters. One unrelated 12/8 mismatch between the triple titles was already present.

[Further examples](responses.json) use four new basses and twelve settings per bass. All 120 requests played. The 48 air controls were byte-identical. There were 18 distinct chaconne / passacaille pairs of 24. Compared with R117, 17 chaconnes, 19 passacailles and 20 siciliennes changed. Stripping out the shared forecast while retaining the directions changed 11 of 72 dances. The player gave the chaconnes 16 group responses and two solos, the passacailles 23 solos and six answers, and the siciliennes 41 solos plus one group and one answer. Responses are counted at the keys. A vote or a proposed carry alone does not qualify.

Written figures and cadence types matched. [The principal bass](hands.json) kept every pitch and attack tick. In 26 of 72 dances its release changed somewhere. Auxiliary lower attacks changed in six and their pitch inventory in one. Upper activity at least 300 ticks into the final slot never decreased. Five earlier approaches lost activity by this measure and three gained some. The same printed speed permits different timing in seconds. A changed file does not imply that listeners could identify its dance.

[Controls](controls.json) cover zero, two kinds of full omission, partial masking, organ and incompatible meter, six cases each. They also cover 150 pickup layouts and nine streamed readings with actual pulse history. The [400 general cases](regression.json) and the [185 native and 220 bridge readings](accepted.json) matched R117. Seven fresh browser readings through the existing interface gave [332 matching contacts](fresh.json), including all 22 new strikes, and [544 linked studies](routes.json).

## Listen locally

* Same G bass at 116, [chaconne](http://127.0.0.1:8835/listen/source-r119-g-group) then [passacaille](http://127.0.0.1:8835/listen/source-r119-g-line). [Pair WAV](../../local/round119/continuonet-r119-g.wav).
* Same D minor at 81, [chaconne](http://127.0.0.1:8835/listen/source-r119-d-group) and [passacaille](http://127.0.0.1:8835/listen/source-r119-d-line). [Pair WAV](../../local/round119/continuonet-r119-d.wav).
* Sicilienne, R117 then R119 in [A minor](../../local/round119/continuonet-r119-a-sway.wav) and [F](../../local/round119/continuonet-r119-f-sway.wav). The [A minor air](http://127.0.0.1:8835/listen/source-r119-control) is the unchanged control.

## Repeat locally

Use the repository Python with `-IB`. Rebuild with `build.py`. Exercise `panel119.py 117 native`, `panel119.py 119 native` and `panel119.py 119 uniform`. Run `controls119.py` for both versions and `controls119.py 119 check`. The broad comparison uses the existing R095 cross and R097 comparison through `compare119.py 119`. [Hands](../round120/hands120.py) compares 117 and 119. With the local archives, playback files and comparisons present, `verify119.py` rebuilds the candidate and checks the saved evidence.
