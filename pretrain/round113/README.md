# R113 · Letting a passaggio run through a change of bass

[Question](PLAN.md) · [Test design](TRIAL.md) · [Decision](passage113.py) · [Results](report.json) · [Next reader with both repairs](../round114/README.md)

The reader offers a *section* of moving divisions, with a new decision about continuation at every eligible bass. In a long ground it may choose the second half and leave the cadence alone. A long run can also subside before the end. The existing notation, meter, candidate bank and fingers do the work. A lead generated as optional support may give way to the moving part. Written suspensions, required pitches and promised landings retain their priority. The alternate motion has to survive hand assignment and the ledger.

The invitation, the exclusions, and preferences for a continuing pitch, voice, and timely next attack are performance choices. The [R112 fit](../round112/README.md) forecasts upper activity over the next bass from meter, bass and the last four completed upper spans. The player groups close attacks within 60 ms when interpreting a spread. It uses neither previous run shape nor any recording from the user. The four-span window restarts on a new request. Earlier committed statements can still influence the choice of texture via R106.

## How often does the line actually connect?

The [capture](capture113.py) checks issued tracks and fresh keys. The primary measure requires two successive moving divisions, at least two new keys and two nonzero steps each, at least one three-key scalar path, a join within two semitones and an interval no longer than 520 ms including the first new move. It counts adjacent bass events even when the bass repeats. The strict check also requires the same right-hand rank over a different bass pitch. The last two columns count at least three adjacent events. Parentheses indicate the strict check.

| Requests | Pairs R111 | Pairs without recent activity | Pairs R113 | Three R111 | Three R113 |
|---|---:|---:|---:|---:|---:|
| 34 selected for development | 3 (3) | 23 (22) | 21 (19) | 0 (0) | 8 (5) |
| 96 ordinary new readings | 5 (4) | 18 (18) | 17 (17) | 1 (1) | 10 (9) |
| 64 conditioned on the offer | 1 (1) | 40 (40) | 52 (52) | 0 (0) | 20 (19) |
| 80 intensity checks | 2 (2) | — | 23 (23) | 0 (0) | 10 (10) |

The new exercises comprise eight bass lines with different seeds. The 64 deliberately sampled offers do **not** estimate prevalence. The cold comparison removes only R112's four recent spans. Memory helped extend motion to three bass events on the ordinary panel (7 cold, 10 full), though the overall count of readings with a pair fell from 18 to 17. Much of the gain over R111 comes from the invitation and ranking themselves. All 32 readings at zero or .35 intensity matched R111 exactly.

In the ordinary 96, 21 MIDI files changed. Twelve also changed a grip. Eight of 168 arrivals changed their number of fresh right-hand attacks. Their cadential destinations were preserved. All five earlier connected readings survived. Of 45 joins, 44 kept rank and changed bass pitch. In 12 readings, at least one such pair had no internal wait over 750 ms. In 11, another pair had a longer interval. These sets overlap. A held key can sound through such an interval. The long wait in the middle of the [Passamezzo example](../../local/round113/continuonet-r113-second-voice.wav) illustrates the limitation.

## Two regressions

The 274 comparisons passed. The wider panel caught the marked A♯–B moving down an octave across a B minor return. A separate looping test rejected the fingering of a held C after the cut moved its calculated midpoint. The [R114 audit](../round114/receipt.json) preserves both findings. R113 is a diagnostic archive. Use R114 for playback.

The [R114 server](http://127.0.0.1:8831/labs/continuonet/) retains the four saved R113 examples. [Bergamasca](http://127.0.0.1:8831/listen/source-r113-low) carries a lower right-hand part. [Passamezzo](http://127.0.0.1:8831/listen/source-r113-second) waits for the second half. [Folia](http://127.0.0.1:8831/listen/source-r113-return) takes up the line after the return and [Chaconne](http://127.0.0.1:8831/listen/source-r113-treble) moves high over a recurring G. The examples were selected by inspection. No listening scores were collected.
