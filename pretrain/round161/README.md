# R161 · Keep the fingers that played the turn

[Open the player](http://127.0.0.1:8844/labs/continuonet/) · [Earlier player](http://127.0.0.1:8843/labs/continuonet/) · [Plan](PLAN.md) · [Archive](candidate.json) · [Proof](proof.json)

I want the hand to let an earlier key ring just long enough to gather the harmony around it. In [R160](../round160/README.md) I could sometimes do that at the cost of displacing a finger. [This change](reach161.py) requires the old fingering to make the newly simultaneous reach comfortably, leaves any substitution alone and checks the completed hand again before accepting it. It only applies to a moving answer already chosen in R158. The keyboard still uses one reader for all amounts and styles.

## Hear the length of a key

[Compare the dip, chain and octave, each played twice](../../local/round161/continuonet-r161-lengths.wav). Each pair plays R158 first. Follow the older key as the new one arrives. The change is subtle. The fresh Play links use the ordinary local UI.

| Shape | What to follow |
| --- | --- |
| [Dip](http://127.0.0.1:8844/listen/source-r161-dip) | The staggered lifts near the start |
| [Chain](http://127.0.0.1:8844/listen/source-r161-chain) | Two changed releases in the third grip |
| [Circle](http://127.0.0.1:8844/listen/source-r161-circle) | Eight changed releases in the selected grip |
| [Fan](http://127.0.0.1:8844/listen/source-r161-fan) | A return partway through a spread |
| [Arc](http://127.0.0.1:8844/listen/source-r161-arc) | The wider sweep |
| [Octave](http://127.0.0.1:8844/listen/source-r161-octave) | Two extensions over a long bass |
| [Existing brush](http://127.0.0.1:8844/listen/source-r161-wave) | Nine unchanged attacks |

## Same hand, longer contact

The [development comparison](exposure.json) uses 108 readings of the earlier R153 exercises, with 280 measured grips and 11,200 upper strikes. The reach check removed 35 of the 425 earlier proposals before trying a hand. All 390 remaining extensions played across 186 grips in 68 readings. The previous solution and new one never exchange finger assignments. Median extension 52.95 ms. The number of three-key overlaps rose from 710 to 1,100. The dry support estimate rose 11.975 s in 960.575 s.

The [room check](room-first.json) uses actual registered strikes and releases with the instrument's reverberation. For 124 grips the complete inputs matched the R160 render and were reused by equality. The remaining 62 were separately rendered. Across 666.350 s of changed positions the gain with the third and fifth within 12 dB of the strongest member was 900 ms. Twenty readings gained and two lost. Over the left-hand bass alone the fifth gained 1.075 s above the threshold. Against all root octaves it lost 125 ms above it. It never exceeded both the root and third by 12 dB. [Definitions and rendering details](../round160/README.md).

## Other passages

The [transfer design](TRANSFER.md) kept ten new original basses apart from decision-making. The two players gave 340 paired readings with 34,850 contacts on each side. No failures. Every attack pitch, time, register, seed, section choice, lower note, finger and transfer survived. The [complete comparison](exposure-others.json) includes one declined new fingering. Its earlier reading was retained intact.

| How chosen | Requests | Rolls played | Takes with longer notes | Extensions |
| --- | ---: | ---: | ---: | ---: |
| Initial draw by motion | 80 | 52 | 36 | 252 |
| Ordinary consecutive seeds | 200 | 14 | 5 | 34 |
| Named requests and controls | 60 | 18 | 12 | 53 |

None of the wave, zero or organ controls changed. Of the 339 new holds, 111 prolong the root, 115 the third and 113 the fifth. The dry joint gain was 11.275 s. In the [room](room-other.json), 604.175 s grew to 604.975 s over 629.200 s in 150 changed positions. Sixteen readings gained, two lost 25 ms each. At 8 dB the gain was 4.875 s and at 16 dB just 50 ms. The fifth spent 1.375 s longer above the low bass and 200 ms less above the root class at 12 dB. This is a small and threshold-sensitive change. Isolated renders and full-mix differences do not establish listener preference.

## Verification

`.venv/bin/python -IB pretrain/round161/verify161.py` rechecks both archives, comparisons and local captures. The [negative suite](proof161.py) rejected altered plans, duplicate indices, illegal lengths, stale gates, reorderings and changed fingers or transfers. Six forced declines recovered R158 and the wave remained identical. The earlier section checks still have 72 accepted in 364 requests, 19 with crossings and ten changed MIDI outputs. The [style checks](styles.json) have 36 changed releases in eight of 576 calls. Five of the 636 arrival tests differ in the prefix alone. The same divisions, returns, cuts, hand history and retry checks ran again.

The [fresh browser runs](fresh.json) and [seven saved takes](replay.json) matched all 1,642 contacts, with 45 extended keys including 24 in the measured listening windows. All saved timings are within 2.501 ms. The [stereo proof](sound.json) compares the full mix and the same performance with the specific lengths restored. The nine-strike brush is a control. All 601 example links resolved. Use `.venv/bin/python -B dev/serve.py --whole --port 8844 --player local/round161/player-b1cf39b7f205 --takes local/round161/links.json` to remount from local files. No public change or listening vote.
