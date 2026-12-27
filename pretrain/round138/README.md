# Keep a prepared voice when a phrase returns

[Harpsichord division](http://127.0.0.1:8839/listen/source-r138-division) · [Promised note](http://127.0.0.1:8839/listen/source-r138-promise) · [Thinner organ entry](http://127.0.0.1:8839/listen/source-r138-thin) · [Preparation](http://127.0.0.1:8839/listen/source-r138-prepare) · [Evaded cadence](http://127.0.0.1:8839/listen/source-r138-evaded)

[Five short excerpts in that order](../../local/round138/continuonet-r138-returns.wav) · [G major](http://127.0.0.1:8839/listen/source-r138-major) · [G minor](http://127.0.0.1:8839/listen/source-r138-minor) · [Half cadence pair](../../local/round138/continuonet-r138-halves.wav)

This is a local checkpoint, 8575abb6b0a3. The five joined examples play the exact two-part schedules with discarded preview notes removed. Starting a new single reading of the same bass need not reproduce a cut. The two half cadences are ordinary one-pass controls. They keep G under G–B–D or G–B♭–D after A♭ under G–C–F. At this seed both last chords are plain.

## The hand and the obligation

In the reported Sarabanda the next preparation begins on the first chord. Choosing just the first two grips can leave the third unable to resolve the ninth. With the signed previous hand and the first requested seed 94885, finger 2 now holds B4 through the change until tick 3840. Finger 1 takes A4 at that tick. The four previously refused seeds have 48, 0, 0 and 0 ms between the phrases. The separate practice team found the initial three-grip example. Its adapter, extra harmonies, string practice and raw request stay outside the reader.

* [R129](../round129/entrance129.py) lets the ordinary closer, thinner and breathing options finish first. A refusal can reopen the third grip inside a single figured event. It must still connect to the fixed fourth grip. An actual held pitch and its directed step have to be present in the hand.
* [R130](../round130/PLAN.md) tests how much later the free upper hand can arrive with the bass remaining on time. This first trial bought only one more return in the first two panels. [R131](../round131/PLAN.md) checks when an apparent resolution is also the preparation of a future dissonance. [R132](../round132/PLAN.md) and [R133](../round133/PLAN.md) commit to the opening time of a division before trying it. All its actual onset ticks must agree. No incoming promise may be delayed.
* [R134](../round134/PLAN.md) can reconsider a refused entrance at the point where the initial grip is being prepared. [R135](../round135/debt135.py) can move a fourth grip to connect a debt to a fixed fifth. [R136](../round136/PLAN.md) permits a legal preparation in the two forecast events at the end of a first reading. Only played contacts enter the next state. Preview timing, pulse and form memory are checked at the cut.
* [R137](../round137/arrive137.py) prices additional inversions from the positions of the fingers at the actual release. [R138](evaded138.py) recognizes a leading note still due over an evaded arrival across the cut. It restores the existing vocabulary with the doubled third only where the actual preceding key, owed rank, harmonic degrees and cadence classification agree. The new pitch must sound on the boundary in that voice. All changes use the same reader and existing fitted models.

## What changed at fixed input seeds

| Set | Earlier | Current | Unit |
|---|---:|---:|---|
| Sarabanda | 0/4 | 4/4 | Same previous hand |
| [Five synthetic panels](../round129/check129.py) | 916/1,120 | 1,120/1,120 | R128 → R138 |
| [16 other bass lines](../round137/new137.py) | 98/128 | 128/128 | R128 → R138, R137 had 121 |
| [Cadence crossings](crossing138.py) | 50/96 | 96/96 | R137 → R138 in eight keys |

The five panels reuse 56 lead and entrance combinations when grouped across variants. They are repeated regression tests. Of 204 gains, 185 kept the same incoming hand and 19 needed a first reading that could plan the next preparation. Every old success kept the same prior, MIDI, final hand digest and measured trace. In these panels 193 returns proved the physical preparation and step, 29 delayed an upper entry, six needed additional positions and five used the extra connecting grip. These counts overlap. The 42,861 contacts count the returns only. All seven R137 misses in the 16-line panel came from one 6/8 bass. That finding motivated R138. The separate crossing test gave 25 gains in major and 21 in minor. It also rejected 138 changes to the obligation, harmony or hand evidence. These results say nothing about a universal completion rate. An outer caller that advances to a new seed after a refusal may now stop on an earlier seed.

## Time to find the hand

[Native timing](latency138.py) covers the second call of the 128 examples in the 16-line panel. Each reader first plays its own predecessor and must supply the matching digest. A first run timed each version in one block. It showed a median 36 ms CPU increase even among unchanged returns, while background load was rising. The second run alternates which reader goes first on consecutive variants in every family, with one call active at a time. Among unchanged returns the median paired CPU difference was −0.08 ms and the 90th percentile was +19 ms. On the 30 previously declined returns the median was +192 ms and the 90th percentile +525 ms. The median paired elapsed increase for those recoveries was 217 ms, with a maximum of 1.30 seconds. Browser and sampler setup are outside this interval. Timings are observations from a shared machine, and both sets are retained.

## Playback and reproduction

[Proof](proof.json) checks the pinned parent chain, ordinary controls, 400 regression calls per round, earlier section and timing interventions, hand proofs and replay. The 29 four-statement tests still have 12 responses to removing prior performance. The 364 section requests keep all 72 section gestures. The [style comparisons](styles.json) and [dance controls](responses.json) concern actual MIDI and timing differences. They do not establish listener identification.

The existing local UI retains 558 earlier links. All 485 notes in the seven new saved examples were observed in the scheduler, with time errors below 2.501 ms from the saved representation. Both ordinary half-cadence readings were also regenerated through Play with the same 44 events and 12 sampled witnesses. The complete instrument renders and the listening excerpts have separate file hashes. No blind study was used.

Run from the repository root with the existing archives, native observations, site and local listening evidence available. Each reader needs a fresh Python process. The version lists by panel and the design hashes are in [proof.json](proof.json). The raw reported hand remains private.

```sh
.venv/bin/python -IB pretrain/round129/check129.py 138 fresh
.venv/bin/python -IB pretrain/round137/new137.py 138
.venv/bin/python -IB pretrain/round138/crossing138.py 138
.venv/bin/python -IB pretrain/round138/verify138.py
```
