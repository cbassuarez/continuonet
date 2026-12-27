# Two moving voices in the interrupted R034 cadences

The correct third sounded without its modal rival at **10/10** joins. The fifth sounded at **9/10**. Only case 243 passed both ranked line checks, and that was the one case where the fifth entered late. These are ten selected joins from six requests, four distinct MIDI files and one exercise.

The table follows the approach third C♯ and sixth F♯ into the arrival third B♯ or B and fifth D♯. Each cell gives the two paths in that order. Pitches are MIDI numbers (60 = B♯3 on this keyboard). Ranks L, M and H are the lower, middle and highest right-hand voices.

| Request and joins | Required by ground28.reserve | Actual same-rank guides | Last → first key of those same voices | Third and fifth at +384 ticks |
|---|---|---|---|---|
| 243 harpsichord V, first | M 73→72, H 78→75 | 73→72, 78→75 | 73→72, 80→75 | 72, absent |
| 255, 259, 261, 263 organ V, both | M 61→60, H 66→63 | 61→63, 66→68 | 61→63, 68→68 | 60 L, 63 M |
| 265 harpsichord v, first | L 61→59, M 66→63 | 61→63, 66→68 | 61→63, 66→68 | 71 H, 63 L |

- **243** has an intervening G♯5 above F♯5. D♯5 first enters at +480 ticks (299.19 ms), 59.84 ms after the probe. The exact F♯5 and D♯5 keys still cover 426 and 933 ticks in their respective slots, above the required 384 each.
- **Organ** has both exact target keys in lower ranks. The two structural guides rise a tone each. In the upper voice G♯4 intervenes, then reattacks. Pairing C♯4 with B♯3 and F♯4 with D♯4 merely by closest pitch would incorrectly award both steps.
- **265** has no B3. An extra C♯5 in H releases 17 ticks before the change and B4 enters 12 ticks after it. This is a real C♯→B step one octave above the reserved path, in a different voice. D♯4 occurs at the expected pitch in L.

Across full slots, 19/20 exact target keys have enough duration, counting each line separately. At the early probe 18/20 exact target keys are down. Only 2/20 meet the original rank and duration rules. Only the 73→72 in case 243 also connects the adjacent contacts in the required rank. The assigned voices describe the player's contact ledger. They cannot establish how a listener groups those notes.

## Reproduce

From the repository root with the original R034 archive, extracted player and local stress replay present, run

```sh
.venv/bin/python -IB pretrain/round035/line/probe.py | cmp - pretrain/round035/line/results.json
```

[probe.py](probe.py) pins the [R034 observations](../../round034/stress/gaps.json), reproduces each MIDI hash and geometry, verifies keys and fingering, and checks both guide links against the actual contacts. In [results.json](results.json), each edge gives the last pitch, first pitch, release offset and attack offset in ticks, in L/M/H order. Each slot lasts 1920 ticks. The early check uses the R022 third probe at one fifth of the arrival. The fifth at that instant is an additional diagnostic. The [separate G♯ continuity test](../../round034/stress/GAPS.md) stands unchanged. No contacts were merged or altered.
