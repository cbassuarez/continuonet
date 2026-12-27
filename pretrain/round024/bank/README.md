# The bass can decline a turn

**Allow an explicit request for one short pincé. Keep automatic placement off.** The new model ranks sites when the player has room. It does poorly at estimating the prevalence of written signs across editions. In the audio control the hand returns to D3 with the same finger, after briefly playing C3. Every other pitch and release agrees with the original.

[Plain](http://127.0.0.1:8773/listen/bass-plain) · [Pincé](http://127.0.0.1:8773/listen/bass-pince) · [Physical results](turns.json) · [Placement evaluation](metrics.json)

## What the score bank contributed

Use the [S01 exposed-attack rule and credits](../../specials/left/README.md), the existing [source manifest](../../specials/left/sources.json) and the local PDMX catalogue and MusicXML tarball from R010 and R011. PDMX members here require cc-zero or publicdomain metadata and an explicit false license-conflict flag. The [collector](collect.py) checks the pinned sizes and catalogue MD5 values, streams entries without extracting paths, and stores only derived private data and a local source index. DCMLab Scarlatti sonatas use the same S01 revision and research terms. Keep the studies local.

Before looking at signs, select 338 titled or numbered editions and 23 additional DCMLab sonatas. A 16-transition interval and relative-duration comparison rejects transposed or tempo-scaled copies. The overlap threshold is one fifth of either retained staff, against earlier selected material. Reject any qualifying lower match to S01. The longest usable candidate comes first within an allocation. This procedure can discard different editions sharing material and miss short or substantially edited duplicates. A catalogue number is a grouping unit, with no independent performer claim.

[Inventory](inventory.json) includes all 361 decisions. Of 143 retained files, 84 numbered training groups contribute 50,653 exposed bass attacks and 49,889 upper attacks. Mirror only the pitch geometry for upper clearance. Recover the original intervals before fitting. Keep the remaining groups separate for evaluation. The prior 19,595 keyboard training attacks become **70,248** lower opportunities in 129 groups. Only 20 of the added bass attacks have any mark, four of them single mordents. The original count of 17 single mordents rises to 21. The upper part has 322 marks. The editions include many unmarked passages. A plain written note does not establish that a player would omit decoration.

## What transferred

[Training](learn.py) uses the original feature inventory and capped group mass. Estimate a separate mark probability and conditional family. For upper pretraining center the lower ridge prior on the upper rhythm and interval slopes. Re-estimate the base rate and register from the bass. Compare file-shuffled labels and a separate intercept adjustment based only on earlier training rows. The numerical controls remain available in [weights](weights.json).

| Collection | Groups | Marked | S01 full | S01 clock | New lower | Upper to lower | Adjusted lower |
|---|---:|---:|---:|---:|---:|---:|---:|
| Scarlatti development | 21 | 39 | .02577 | .03584 | .02381 | .02386 | .02270 |
| Bach suites | 12 | 133 | .02969 | .03612 | .02965 | .02907 | .02779 |
| C. P. E. Bach | 32 | 51 | .02415 | .02409 | .01918 | .01948 | .02237 |
| Couperin studies | 1 | 30 | .28646 | .25662 | .32803 | .33327 | .27016 |
| Additional Scarlatti | 23 | 6 | .02834 | .02580 | .02290 | .02245 | .02718 |
| Rameau | 2 | 25 | .06488 | .06943 | .07092 | .07174 | .06346 |
| Buxtehude | 2 | 14 | .07492 | .06689 | .07986 | .08086 | .07085 |

Loss is group-balanced binary log loss. Lower is better. The expanded lower model assigns **less probability to the actual marks** on every collection, including fresh Scarlatti. The ten-percent placement budget recovers a larger share of signs on the suites and the development sonatas. On the additional sonatas this share is unchanged at .1875. Gains in predicting absence alone cannot justify a new default.

## A request at the keyboard

Use `pince={}` on the same reader. The optional fields are `rank` (lower, lower_clock or transfer) and `event` (a zero-based bass event). The [implementation](turn24.py) reuses the original S01 clearance rules and [timing estimate](../../specials/returns.json). The latter derives from only six returns across three sites in one player's first work. The ordinary reader has no spontaneous new bass turns.

The hand needs an independent principal on harpsichord, an exposed note at C3 or above, a lower neighbor clear of the neighboring written bass and no competing attack, split resolution, protected step or local cadence. Keep at least 310 ms and 55 percent of the bass for the return before rounding. Pin every existing finger, allow only a different adjacent finger or another legal available finger on the auxiliary, and return the original finger to the principal. Recheck actual MIDI, score, releases, harmony, register, tuning, substitutions and hearing. The final 64 source calls all played. Each ranker inserted nine turns. The chosen event sometimes differs between rankers. All eight low, fast, suspension, retained-seventh and rising-sixth cases per category stayed unaltered. This fixed panel cannot estimate prevalence or perceived bass clarity.

~~~sh
.venv/bin/python -IB pretrain/round024/bank/collect.py
.venv/bin/python -IB pretrain/round024/bank/learn.py
.venv/bin/python -IB pretrain/round024/check_turn.py "$player"
~~~
