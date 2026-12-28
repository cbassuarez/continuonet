# What counts as a light hand?

[Question](PLAN.md) · [Stored parameters](parameters.json) · [Ordinary long notes](natural.json) · [Four styles](style.json) · [Reissue](issued166.py) · [Audit](count166.py)

At 120 ms I might hear just the top and bottom fingers of an arrival. The inner voice may be a little late. That is a different decision from playing the entire chord with two fingers. The distinction matters when we want the player to travel to another register and reduce the hand.

On R165, 27 of 37 distant arrivals labelled thin in the ten-bass study filled to three or four simultaneous voices later in that slot. Only one remained on the same two keys throughout. In the 576 style readings 134 of 205 filled in late, and again only one kept exactly those two keys. Other cases include moving two-part lines and a completely separate attack. The hand test requires two keys at the observation and no other pitch sounded over that slot. The earlier classifier measured size at one instant. The two measurements are useful for different questions.

In these two batches all 18,917 calls to the R022 movement probabilities ran as part of a trace on a proposed or performed reading. None called the model to pick among alternative arrivals. The archive also uses a prior for marked movement and a separate score on some difficult handoffs across independent jobs. These batches do not measure that use. In the 288 observed internal returns in the style study, 284 carried a near label and four a thin one. The trace alone cannot establish that the learned prior caused those results.

| Previously defined program | Calls | Keys | Bass transitions | Inside fingers held through the boundary and into the new observation | Silent transfers |
|---|---:|---:|---:|---:|---:|
| Ten new long-note basses, consecutive seeds | 160 | 12,745 | 1,264 | 148 | 54 |
| 144 conditions across four style settings | 576 | 51,597 | 6,720 | 1,557 | 351 |

Every reissue checked the earlier MIDI fingerprint, physical finger segments and 960-tick contact ledger. Key support can have several musical explanations. 96 and 766 voice assignments were ambiguous, respectively, and 220 and 796 unknown. These are development observations on generated performances. A repeat is part of the same performance. A variant or repeated seed provides no additional independent historical work.

## Scale

The R165 archive contains **44,621 stored fitted slots** on the [previous inventory](../round104/parameters.json) convention. I recovered 36,244 earlier coefficient and policy entries, 8,320 in the decoded shared pulse model and 57 in the exported activity law. This includes alternative fits. One individual decision uses fewer. The 8-bit matrices and floating biases and scales occupy 9,200 bytes in the pulse payload before text encoding. Additional lookup distributions give 310 metrical cells, 1,646 onset-proportion cells, 72 interval cells and 51 decay times. These are separate from coefficient counts. R165 adds no new neural weights for its sweep.

That is 1.67 times the [local release](../round053/scale/README.md) or 1.99 times R008. The tenfold goal remains open. A lookup, scale, simultaneous-key option, code line or transposition is not another learned parameter. Compare larger fits on work-held evidence and delivered music before increasing the shipped model. The [combined R108 fit](../round108/README.md) is one reason for the distinction.

## Sample coverage

The 100 authorized instrument samples, key map, room and rendering code match their [source audit](../round024/samples/README.md). Each layer has 25 unique recordings. All 51 supported pitches are within one semitone of the source. On the ten basses, 6,451 harpsichord attacks used the exact root and 6,294 a neighbour. For the release sound the counts were 6,520 and 6,225. All 25 source keys of both layers were exercised. Across styles, 21,723 of 43,910 harpsichord attacks and 3,964 of 7,687 organ attacks used the recorded root. Only the single 8′ registration occurred in these newer readings. The 4′ map passed its static check and needs separate double-register listening. Extra pitch shifters would not expand this bank.

Reproduce from the repository root with `.venv/bin/python -IB pretrain/round166/issued166.py natural`, repeat with `style`, then run `.venv/bin/python -IB pretrain/round166/count166.py`. The separate [live diagnostic capture](chaconne166.mjs) records the actual worker jobs for the user-reported D minor exercises on local ports. Run it with `node pretrain/round166/chaconne166.mjs 8845 6 chaconne` or `8845 4 passacaille`. The page supplies fresh seeds on each new playback. Keep those reports private and outside all fitting and selection.
