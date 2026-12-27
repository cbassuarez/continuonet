# R044 on the exposed R043 panel

**At 92/28 the exact approach chord is established for 115.17 ms. It is absent when the final seventh returns.** The held E4 is present throughout the bass change into the new V. No evidence here measures how listeners connect the two appearances of the seventh.

This follow-up compares the pinned R043 and R044 transfer records. The four changed whole performances contain ten joins. The other 92 share their MIDI, contacts and clock. The [original R043 analysis](README.md) is unchanged. [Comparison code](exposure.py) and [results](exposure.json) include before and after measurements.

## What survives?

Use the longest uninterrupted overlap of the literal bass and three physically depressed right-hand keys during the approach. “Tied” requires the programmed register of every key and the very same contact that crosses the bass change. “Exact” allows a different strike on the seventh. “Harmony” also permits octave displacement of upper pitches. The last two columns for approach support exclude any intervening foreign pitch class on either hand. Each is evidence about one point in the approach. The separate physical crossing test still requires the assigned register.

| Case / slot | R043 tied | R044 tied | R044 exact | R044 harmony | R044 tied at arrival |
|---|---:|---:|---:|---:|---:|
| 72 / 8 | 2.95 | 0 | 0 | 169.00 | 487.23 |
| 72 / 18 | 0 | 120.44 | 120.44 | 120.44 | 503.03 |
| 74 / 8 | 116.52 | 116.52 | 116.52 | 116.52 | 116.16 |
| 74 / 18 | 414.41 | 133.73 | 133.73 | 133.73 | 653.71 |
| 90 / 8 | 619.27 | 619.27 | 619.27 | 619.27 | 819.76 |
| 90 / 18 | 153.11 | 153.11 | 153.11 | 153.11 | 709.27 |
| 90 / 28 | 775.90 | 776.83 | 776.83 | 776.83 | 691.63 |
| 92 / 8 | 48.95 | 48.95 | 210.59 | 210.59 | 805.49 |
| 92 / 18 | 192.31 | 647.54 | 647.54 | 647.54 | 725.25 |
| 92 / 28 | 368.71 | 0 | 115.17 | 115.17 | 866.78 |

Durations are milliseconds. Contact intervals include their start and exclude their end.

* **92/28.** F3, D4, E4 and A4 coincide on ticks 26880–27009. The E4 returns at 27703 after a 619.58 ms interruption filled by moving notes. A4 has already released 456.21 ms before the seam at 27840. The final E4 spans 122.31 ms before the seam and 896.67 ms after it. D4 continues until 21.43 ms before the change. E4 spends those 21.43 ms as the only key down. The required destination grip on E3 then sounds together for 866.78 ms.
* **72/8.** The four keys on ticks 7680–7909 are B♭2, D4, G4 and A4. D5 is the assigned third. Its first attack comes nine ticks after the initial A4 lifts. G4 leaves before the crossing A4 returns and the G4–E4 endpoint gap is 401.88 ms. The earlier D4 supports the pitch-class reading only. At 72/18 all four exact keys now coincide for the full short bass contact of 120.44 ms.
* **92/8.** The earlier F3, A4, D5 and E5 overlap for 210.59 ms, then E5 returns after a 219.82 ms gap. The 48.95 ms of strict overlap and subsequent passing step survive.

Across all 240 joins, 215 reach 80 ms of tied four-key support on both sides for both players. The count with zero tied approach overlap rises from 15 to 16. Allowing another strike in the exact register yields 235 approaches at 80 ms in each capture. Allowing upper octave equivalents yields 235 and 236. The four remaining approaches with no four-pitch-class overlap are 10/7, 73/18, 88/18 and 89/18. Over 80 ms touching only the crossing key at the seam falls from 21 cases to 20. These are separate diagnostics on previously exposed readings.

Run `.venv/bin/python -IB pretrain/round044/support/exposure.py` at the repository root. The script checks both captures against their hashes and shared frozen design, verifies each side against the independent contact calculation, and writes paired detail under `local/round044/support/exposure.json`. The compact report lists counts and changed-request joins only. It does not run the player.
