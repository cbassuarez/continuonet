# R043 first candidate on ordinary whole performances

**All 13 missed retained sevenths were corrected. Three earlier resolutions into the final tonic disappeared.** Both results come from the same sealed capture. Only the first result is a test of the prespecified join criterion. The second is a diagnosis of what else changed.

The panel contains 12 fresh interval designs in A, C, D and G minor across 2/4, 3/4, 4/4 and 6/8. Six have two passes and six have three. Every line uses the same two seeds, both keyboards, both local third qualities and a separate tonic finish. All 96 ordinary requests ran once per reader without a continuation or override. The misses were concentrated in four designs. Each line contributes eight paired conditions, so the 96 trials represent twelve distinct bass patterns.

| Measure | R042 9dbbd899f0ff | R043 5e8929a885f9 |
| --- | ---: | ---: |
| Verified physical performances | 96 / 96 | 96 / 96 |
| Whole readings with all required joins | 87 / 96 | 96 / 96 |
| Earlier returns | 139 / 144 | 144 / 144 |
| Last approach before tonic | 88 / 96 | 96 / 96 |
| Major local V | 113 / 120 | 120 / 120 |
| Minor local v | 114 / 120 | 120 / 120 |
| Single continuous note in the required register | 234 / 240 | 240 / 240 |
| Correct joins with 80 ms of both full grips | 205 / 240 | 215 / 240 |
| Every join in the take reaches 80 ms | 71 / 96 | 77 / 96 |
| Right-hand attacks | 10,860 | 10,816 |

The written panel specifies all 240 approaches independently of the player. The native `join29.complete` verdict and an independent test agreed on each one. The test checks bass attacks, exact directed three-rank motion, a single note crossing at the required pitch, at least one fifth coverage of each moving rank and only the intended third quality at the one-fifth probe. The 80 ms diagnostic additionally requires the same crossing key to overlap the full upper grip and literal bass on each side. It takes the longest continuous overlap per side using the recorded tempo. Eleven newly correct joins reached 80 ms. At case 72 slot 8 and case 75 slot 18 the shorter side measured only 2.952 and 1.469 ms. A previously correct join at case 92 slot 8 dropped from 181.030 to 48.952 ms.

## Costs of the nine replacements

The 87 previously complete performances retained their entire MIDI, structure, registration and assignment schedule. The nine replacements used eight reserve decisions and one clarification. The full clock and lower assignments survived in six, registration in all nine. The other three changed both the clock and lower assignments. Before the first missed approach seven preserved the clock, eight the lower assignments and four every right-hand attack. All nine changed at least one earlier contact when its full release was included. These are fresh whole-performance replans.

| Panel index | Pinned | Upper attacks removed / added | Earlier attacks removed / added | Net |
| ---: | --- | ---: | ---: | ---: |
| 17 | no | 35 / 23 | 25 / 19 | −12 |
| 34 | yes | 47 / 52 | 41 / 40 | +5 |
| 72 | no | 36 / 36 | 0 / 0 | 0 |
| 74 | yes | 39 / 35 | 32 / 28 | −4 |
| 75 | no | 41 / 33 | 37 / 28 | −8 |
| 90 | yes | 59 / 50 | 0 / 0 | −9 |
| 91 | yes | 96 / 80 | 0 / 0 | −16 |
| 92 | yes | 56 / 68 | 34 / 45 | +12 |
| 95 | yes | 53 / 41 | 0 / 0 | −12 |

Right-hand attacks matched on tick and pitch totalled 1,114 before and 1,070 after. A shifted onset counts once removed and once added. There were 462 removals and 418 additions, of which 169 and 160 preceded the first miss. Including release ticks gives 552 removals and 508 additions, with 215 and 206 earlier. Of the 22 joins in these nine performances, six gained a continuous seventh. All 16 existing ties retained pitch, 15 changed boundaries and eight changed finger or transfer data. Eight of the nine formerly correct ties changed boundaries.

## Secondary check of earlier cadence commitments

All marked motions sounded at their exact seams in both captures. The set of marks changed from 116 to 112. Internal motions remained 16, turnaround motions fell from 62 to 61, terminal motions from 38 to 35. Cases 74, 90 and 92 lost an upper leading-tone resolution at the tonic. Case 72 moved a turnaround cantizans down an octave. Case 92 replaced one turnaround cantizans with a tenorizans and removed a second. At case 59 the final upper grip lacked MIDI 70 at the one-fifth probe on both readers.

Case 74 uses D minor, harpsichord, 2/4 and seed 431027. Both readings have E3:6 [64,67,72] then B♭2:763 [62,67,69]. R042 reached A2:85#3 [64,69,73] then D3 [65,69,74], with 73 releasing and 74 starting at tick 19200. R043 reaches [61,64,69] then [65,74,77]. The seventh is correct, but 61 releases at tick 19145 and 74 enters at 19238. A future check should compare the original marked rank and exact pitches across each retained cadence and verify the performed release and attack. Recomputing only the new marks cannot detect lost obligations.

## Reproduce

From the repository root with both extracted archives and zip files present, run the following commands. Reruns check the frozen input and raw captures against existing bytes. The compact per-player, paired and collateral JSON files pin the full local records under `local/round043/transfer`. The collateral analysis only reads those captures. No human listening or deployment check is included.

```sh
t=pretrain/round043/transfer
.venv/bin/python -IB "$t/freeze.py"
for player in local/round042/player-9dbbd899f0ff local/round043/player-5e8929a885f9
do
  .venv/bin/python -IB "$t/capture.py" "$player"
  .venv/bin/python -IB "$t/audit.py" "$player"
done
.venv/bin/python -IB "$t/compare.py" local/round043/player-5e8929a885f9
.venv/bin/python -IB "$t/collateral.py" local/round043/player-5e8929a885f9
```
