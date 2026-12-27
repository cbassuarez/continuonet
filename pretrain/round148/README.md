# A longer life for the internal fifth

In C minor the G above A-flat continues over the bass change to G. C can move to B natural or B flat, and F falls to D. A seventh carried in the same finger gives the voices somewhere to go. Once the sound of the G has died away, the player can touch G again without disturbing the arrival. R148 keeps a previously successful tie if the optional return makes the complete performance fail.

## Listening

Use the local [major](http://127.0.0.1:8841/listen/source-r148-held-major) and [minor](http://127.0.0.1:8841/listen/source-r148-held-minor) readings and the R146 [major](http://127.0.0.1:8840/listen/source-r146-held-major) and [minor](http://127.0.0.1:8840/listen/source-r146-held-minor) comparisons. The bass changes at 21.516 seconds. In each R148 example G3 comes back around 3.86, 5.39, 8.38 and 11.89 seconds after that. The two stages have the same attack times throughout the arrival. I hear a clearer return to the bass note and still hear a regular alternation.

The separate [step](http://127.0.0.1:8840/listen/source-r146-sixth-major), [spread](http://127.0.0.1:8840/listen/source-r146-spread), [neighbour](http://127.0.0.1:8840/listen/source-r146-neighbor) and [flourish](http://127.0.0.1:8840/listen/source-r146-flourish-major) illustrate different decisions. The latter three are unchanged controls. The R146 and R148 examples are selected, nonblind illustrations. The installed sampler produced local WAVs under local/round146 and local/round148. Both fresh Play and saved replay matched all 1,315 scheduled contacts across fifteen runs. The last column in [proof.json](proof.json) for each browser includes a separate count of sampled focus contacts. No production changes.

## Whole performances

A complete connection has the prescribed three ranks, one physically continuing root, a third still down a fifth of the way through the arrival and no opposite third. Both moving ranks must sound for at least a fifth of their respective positions and the bass must attack at the change. Count successes over all requests, including arrivals already played correctly. An evaded arrival can intentionally fail the strict test.

| Reader | Original 96 | Next 144 | Four further families, 96 |
| --- | ---: | ---: | ---: |
| R142 before reservation | 36 | 57 | 31 |
| R143 rejected early comparison | 64 | | |
| R144 complete comparison | 45 | 67 | |
| R145 timed release | 48 | 69 | |
| R146 moving voices | 48 | 69 | |
| R147 delayed root | 48 | 68 | |
| R148 protected retry | 48 | 69 | 33 |

The last two gains were one G minor phrase with two different thirds. Transfer remains limited. No R148 change in 108 controls. The 26 changes against R142 on the three positive panels preserve the earlier notes, bass, tempo, directed obligations and gesture classes. Every previous success remains. These repeated realizations and transpositions share musical families and cannot count as independent works.

All stages use one reader. The ordinary performance can invite an internal same-seed rehearsal, with the identical request and full hand checks. No learnable parameters changed here. The earlier [coverage study](../round142/README.md) and the present pairing use direct-key lifetime as a diagnostic. Neither measures how foreground, room and ensemble alter our sense of the harmony.

## Reproduction

From the checkout with the pinned local archives, samples and captured study packets, run the following.

```sh
.venv/bin/python -IB pretrain/round148/verify148.py
```

It rebuilds and hashes all ten stages, reconciles native, bridge, regression and focused checks and verifies the browser recordings by digest. Use the corresponding build.py in ascending order to regenerate any archive from its parent. [study142.py](../round142/study142.py) lists the early capture sets for [listen139.py](../round139/listen139.py). [compare148.py](compare148.py) lists the later pairs of round number and set name to pass to [retained143.py](../round143/retained143.py). Pass 138, 146, 148 and then check separately to [context148.py](context148.py). Regenerate proof.json with --write only after the captures. The large raw readings and playback audio stay local.

In the 364 section checks, all 72 played sections and 19 joined gestures survived. Five schedules differed from R138, all through 49 extra half-cadence retakes. Reconnecting those lifts restored the original exact hands and clocks. R146 and R148 agreed throughout this test. All 274 division calls succeeded. The R148 repeat test issued 8,138 contacts in 116 stages with ten multiple-return controls. These are behavioral and playback checks. The separate listening studies remain open.
