# R107 · Keep one finger down

[Earlier and current Folia](../../local/round107/continuonet-r107-folia.wav) · [Chaconne](../../local/round107/continuonet-r107-chaconne.wav) · [Shorter entry](../../local/round107/continuonet-r107-step.wav) · [Full Folia](http://127.0.0.1:8828/listen/source-r107-folia) · [Player](http://127.0.0.1:8828/labs/continuonet/)

In the second Folia reading the right hand holds C♯ with the fourth finger between ticks 2,880 and 5,760. A broken chord continues around that note for 15 more attacks. The hand returns to its original keys in time for the small turn. At the next harmony the leading note resolves. In the chaconne the hand moves around a held F♯. The [sound comparison](sound.json) includes a separate render without the moving keys and another without the held contact. The short pair in each file includes the same approach to the chord. The following motion can change as the player responds to the new contacts.

[Plan](PLAN.md) · [Motor](inside107.py) · [Search](search107.py) · [Reader changes](build.py)

The player takes time from inside existing free contacts in a previously decided section. It preserves their initial attacks and the readiness of the keys at the intended release. The moving part can include the octave of a free root or fifth. Incoming and departing resolutions, carried pitches and named destinations remain occupied. Admission uses actual time, the keyed layout and the same substitution solver as other playing. A second check matches the printed pitches, motion and release bounds to delivered notes, including the history on a continued reading. A moving passage can still fall back to a full grip. This is a physical extension using the existing elapsed-time model, with editorial eligibility and contour choices. No additional learned slots.

## What changed

[Hand comparisons](hands.json) · [Whole sections](sections.json) · [Memory control](history.json)

| Paired requests | Sustained in R106 | Sustained in R107 | Inner passages | Extra attacks inside grips |
|---|---:|---:|---:|---:|
| Development, 160 | 13 | 13 | 5 | 52 |
| Fresh, 96 | 11 | 11 | 1 | 22 |
| Conditioned draws, 72 | 48 | 49 | 12 | 159 |
| Lower intensity, 36 | 0 | 0 | 0 | 0 |

Fifteen of the 18 inner passages have at least one contact held throughout. Each of the 72 earlier successes still rolls. All 36 quieter controls retained the same MIDI. A written sixth with its own doubling obligations can no longer enter by mistake merely because the previous interpretation bound a note there. A prior count missed the voice-specific diminution tags and now uses the realized rank and attacks. The same 16-chord memory test passes after correcting it.

The earlier three-pass trial could spend 30 attempts on one unreachable texture. The automatic repair list now has at most three rolling tries for a multi-pass request and five for a single. Endings and explicit studies have separate checks. A long passage can still take seconds to solve. In development the logged failures on roll requests fell from 134 to 38. Panel counts describe generated behavior on repeated material.

[400 regression cases](regression.json), [185 native and 220 adapter cases](accepted.json), [four fresh browser readings](fresh.json) with 708 scheduled contacts and 30 checked individual key calls, [514 listening paths](routes.json). These checks establish what the player delivered. Listener preference remains open.

## Recheck

With the earlier local archives, site and environment, use the [R106 procedure](../round106/README.md) with the following substitutions.

* Run `pretrain/round107/build.py`, then both R078 panels with version 107.
* Run `pretrain/round107/hands107.py 107 GROUP` for each of dev, fresh, draw and off. Then run it with just 107. Run `pretrain/round106/history106.py 107`.
* Use `pretrain/round107/takes107.py` for 106 and 107, then the shared packer and R093 link builder targeting 107. Use port 8828, the R107 audio check, then R093 routes and fresh checks on 107.
