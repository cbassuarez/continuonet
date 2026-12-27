# How long does a continuous roll take?

**Keep timing at a turn optional.** The recordings show convincing repeated and reversing sweeps in written keyboard figures. The separate toccata and recital screen was too sparse to establish a speed for free arpeggiation or a regular pause at reversals. The most useful paired passage is in the BWV 998 prelude. Two players each take about 230 ms between attacks, with very different degrees of variation.

[Original plan](PLAN.md) · [Settings fixed before Gibbons](LOCK.md) · [De Luca](train.json) · [Gibbons](held.json) · [Additional control](control.json) · [Same-work check](pair.json)

## Independent recordings

Use already licensed local recordings and previously measured harmonic peaks. The development set is Fernando De Luca's first twelve Frescobaldi toccatas, 63.6 minutes. All 21 John Gibbons recital tracks, 71.3 minutes, were held until the screen and acoustic checks were locked. These recordings were available to earlier project studies. Only these two artists entered the primary analysis. The subsequent Handel comparison below is separate.

| Source | Screened passages | Passed timing and harmonic checks | Passed stricter confidence test |
|---|---:|---:|---:|
| De Luca | 10 | 1 | 0 |
| Gibbons | 8 | 0 | 0 |

* **De Luca, Toccata seconda, 42.846–44.160 s.** Ten estimated attacks span three alternating sweeps. Median 152 ms, range 52–280 ms. Nine have broadband matches versus seven displaced by 36 ms. Four have strong competing fundamentals. The one long gap occurs away from a turn and the level trough is only 5.1 dB below the preceding attack. The high-strength screen also found the passage. Tightening the limit on rival peaks excludes it.
* **Gibbons, Les trois Mains, 212.667–213.746 s.** Six apparent attacks at a median 244 ms have six matching transients. The displaced timing control also matches all six. Excluded. No Gibbons passage passed any of the four settings. Rejection in a polyphonic passage cannot establish an absence of arpeggiation.

The shorter-window acoustic check corroborated 60 of 71 estimated attacks versus 41 displaced in De Luca, and 52 of 55 versus 42 displaced in Gibbons. Both tests share a recording. The displaced hit rate cautions against treating an apparent transient alone as the intended note.

## Additional written-motion controls

These are a separate [post hoc check](CHECK.md) on three new artists in two Bach works. It leaves the original result unchanged. Use the same detector settings and actual audio, dropping each stream's last 35 seconds for spoken credits.

* **Janine Johnson, Well-Tempered Clavier I in C major, 43.883–47.467 s.** Four rising sweeps through 16 attacks. Median 234 ms, range 194–308 ms. All 16 transients and all 16 top-two harmonic estimates agree. Five have strong competing fundamentals. The full track contains the prelude and fugue. Eight passages passed the timing test, including three with higher confidence. Every passage had repeated direction. The median difference of within-passage turn and other gaps was +9 ms, with four slower, three faster and one tied.
* **Kathleen McIntosh, BWV 998 prelude, 60.233–61.627 s.** A rise and fall over seven attacks. Median 233 ms, range 220–246 ms. All seven transients and six top-two harmonic estimates agree, without strong rival peaks. All five passing passages in this performance reverse direction. Two met the stricter confidence test. The median turn difference was +19 ms, with three slower and two faster.
* **Katherine Shao, same prelude, 61.248–62.594 s.** None of the independently detected passages passed at the primary setting. In a separate [paired alignment](PAIR.md) of the five McIntosh regions, this one corresponding passage passed. All seven peaks match in direction and register and have a broadband pluck. Median 228 ms, range 184–272 ms. The two alignment resolutions differ by a median 10 ms. Shifting by half a second matches two of seven in either direction. Two other regions had only partial harmonic matches, and two had further transients. This is one movement, and the target search used the source contour.

No interval in those 13 independently accepted written examples exceeds the local median by both 50% and 30 ms. Neither player in the paired passage shows an elongated gap at the turn. The detection window itself limits gaps to 48–320 ms, so longer pauses split the run and are outside this claim. These results do not license assigning a single speed to free sweeps. Attack direction is a pitch estimate. Key release, voicing, voice crossings and hand identity remain uncertain. No model was trained and no audio or note sequences were exported.

## Separate requested Handel comparison

The [original timing screen](../recordings/PLAN.md) accepted two passages from Stefano Ligoratti in HWV 430 and none from Simone Stella playing the same movement. This [follow-up](HANDEL.md) explicitly inspects the two specified passages across those performances. It cannot turn matching a known contour into an independent discovery. Neither passage qualifies in full.

* **19.069–20.564 s** maps to **11.075–12.525 s** in Stella. Nine of eleven expected fundamentals have compatible peaks versus three and two after shifting by half a second. All nine have a short acoustic transient nearby. Seven have a top-two pitch match. The separate bright-attack check detects intervening activity in three gaps. The only continuous sequence with three clean paired intervals is **19.352–19.988 s versus 11.242–11.932 s**, median 222.5 versus 215.0 ms and ranges 147.5–257.5 versus 187.5–292.5 ms. This describes a small portion of one shared movement.
* **103.939–104.379 s** gives just two of six peaks at 98.550–98.975 s versus two and zero displaced. That location is unstable. No usable intervals.

[Alignment results](handel.json) · [Prefix sensitivity](robust.json). Both source hashes and decoded lengths agree with the local catalogues. A full decode of Stella's MP3 reports a malformed packet late in the file. The first 110 seconds of both files decode with errors set to abort, without any warning on the error channel. Repeating the analysis on those prefixes reproduced the first pairing to within 5 ms at both step sizes, with median round-trip timing errors of 7.5 and 12.5 ms. The second pairing shifted several seconds and the round-trip errors exceeded 1.4 seconds. Truncation also changes the alignment endpoint, so the discrepancy cannot be attributed to the packet alone.

Only this follow-up uses [Stefano Ligoratti, Handel HWV 430](https://imslp.org/wiki/Suite_in_E_major%2C_HWV_430_%28Handel%2C_George_Frideric%29), [CC BY-NC 3.0](https://creativecommons.org/licenses/by-nc/3.0/), and [Simone Stella, OnClassical OC34B](https://archive.org/details/AOC34B), [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/). No change to the independent screen, models or training data.

## Credit and reproduction

The local catalogs retain titles, license, URLs, recording hashes and duration. Fernando De Luca, [Sala del Cembalo](https://www.saladelcembalo.org/hpd/a1.php?p=a2024_24), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). John Gibbons, [Rameau](https://archive.org/details/J_Gibbons_11_12_2009_) and [Bach](https://archive.org/details/J_Gibbons_11_12_2009_WTC_II), [CC0](https://creativecommons.org/publicdomain/zero/1.0/). [Janine Johnson](https://magnatune.com/artists/albums/jjohnson-bach/), [Kathleen McIntosh](https://magnatune.com/artists/albums/kmcintosh-bach/) and [Katherine Shao](https://magnatune.com/artists/albums/kshao-jsbach/) via Magnatune, [CC BY-NC-SA 1.0](https://creativecommons.org/licenses/by-nc-sa/1.0/). Analytic changes comprise peak grouping, transients, pitch contrast and time alignment only. No performer endorsement.

Run from the repository root with the original licensed archive, NumPy and ffmpeg available. The scripts check the recording hashes, locked sources and prior results. All audio processing is in memory. The last two commands also require the two existing local R060 recording screen summaries.

~~~sh
D=pretrain/round060/continuity
.venv/bin/python -IB "$D/report.py" train
.venv/bin/python -IB "$D/report.py" held
.venv/bin/python -IB "$D/control.py"
.venv/bin/python -IB "$D/pair.py"
.venv/bin/python -IB "$D/handel.py"
.venv/bin/python -IB "$D/robust.py"
~~~
