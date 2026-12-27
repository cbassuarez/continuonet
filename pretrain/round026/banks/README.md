# Upper gestures in keyboard scores

**Three questions are worth testing in the player.** Where is an upper attack likely to be marked? Does a voice move inside a pulse between two planned keys? If so, does it enter the next key by step from above, by step from below, in repetition or by leap? These decisions improved on a smaller bank, the clock and shuffled controls in both reserved Scarlatti groups and two Bach collections. The full predictor failed the same test for choosing a particular family, starting early within a pulse, the shape of the line and the direction of a grace into its host. Keep all seven estimates diagnostic.

[Plan](PLAN.md) · [Source inventory](inventory.json) · [Edition decisions](editions.json) · [Fits and reserved works](results.json) · [Additional controls](checks.json)

## What expanded

The earlier [V20 sign study](../../../local/work/signs20/README.md) had 20,140 first-staff attacks. Only 2,041 were from keyboard studies, with 137 marked. Ensemble upper parts accounted for the other 18,099. These keyboard studies remain external here. The earlier [R024 bass work](../../round024/bank/README.md) measured 49,889 single exposed upper attacks as a transfer source, 322 marked. Its filter rejected polyphony more broadly. Applying today's **same** voice-by-voice screen to the 80 R024 training editions retained after decontamination gives the first line of the table.

| Source retained for fitting | Groups | Files | Sign opportunities | Marked | Unmarked pulse paths |
| --- | ---: | ---: | ---: | ---: | ---: |
| R024 training editions | 80 | 80 | 67,753 | 375 | 14,968 |
| S01 MusicXML editions | 17 | 28 | 20,768 | 424 | 4,388 |
| Scarlatti and W. F. Bach | 23 | 29 | 15,965 | 521 | 3,904 |
| Additional PDMX numbers | 21 | 21 | 7,081 | 50 | 1,620 |
| **All training** | **141** | **158** | **111,567** | **1,370** | **24,880** |

The larger bank supplies **1.65× the sign opportunities and 3.65× the marked attacks** of the smaller R024 subset at the same measurement rules. The sign and path tasks overlap. A mark is counted once per host, regardless of the number of written graces. The two tasks must never be summed as independent musical examples.

The 21 additions are new admissions relative to S01 and R024. Thirteen of their individual edition files were already in the S01 cache. The eight with no such copy or matching edition in the checked bar, reentry and answer ledgers are BWV 549, 668, 691 and 773 and HWV 428, 434, 437 and 494. Those eight supply **2,366 eligible attacks, 50 marks and 503 paths**. The entire PDMX archive was already local. Prior use elsewhere, other editions and unlisted arrangements remain possible. There is no new player, timed performance or sampled instrument in this count.

The new training labels consist of 562 grace-only hosts, 551 broadly grouped trill signs, 136 mordents, 15 turns and 106 other or combined marks. Only 66 of 141 groups contribute marked examples. The small number of turns matters for the C. P. E. Bach test. Of 652 hosts with a before-grace and no after-grace, 505 approach from above by step and 132 from below. The other 15 repeat or leap. These attacks may also carry a sign.

Of the 24,880 eligible written pulse paths, 4,423 go directly and 20,457 have at least one interior strike. Of those moving paths, 803 alternate two pitches, 1,824 reverse by step, 3,459 run in one direction, 1,013 include a repetition among small steps, and 13,358 contain an interval wider than two semitones. There are 10,914 first strikes before the midpoint. Into the next written pulse, 5,710 move down by step, 6,353 move up by step, 1,210 repeat and 7,184 leap. The wide class dominates. A printed passage can be structural, and even a two-key return is no proof that an improviser supplied a trill.

## Extraction and controls

[Archive reader](scores.py) · [Deduplication and features](extract.py) · [Fitting](fit.py) · [Replay checks](check.py)

- The local PDMX catalogue has 254,077 records. 222,856 declare CC0 or public-domain status and an explicit false conflict flag. The filter selects 201 records by earlier admission or instrument and work number. It screens additional candidates for arrangements by title. The composer fields for BWV 549 and BWV 906 still indicate an arrangement. See the [later sensitivity check](../../round027/bass/README.md). Check the licence and source URL against the matching metadata member, then read selected members of the 1.8 GiB compressed MusicXML stream. Resolve no external entities. Export neither scores nor executable pitch sequences. Instrument names and composer attributions are catalogue evidence. A piano transcription can retain keyboard notation without giving historical hand assignment.
- The seven DCML archives are revision and digest checked. Verify each eligible first-staff MuseScore chord against its tables by measure, voice, pitch multiset, grace type and last articulation. Keep all ornament subtypes from the XML. Exclude movements with ambiguous trill spanners or a staff count other than two, including the Sweelinck source. Keep the eighth Couperin prelude excluded. Fold repeats and break links at changed meter, endings or uncertain bar transitions.
- Require a fresh single pitch within a voice. Exclude tied heads and continuations, unresolved grace attachments, simultaneous duplicate keys, chords in that voice and doubtful notation. A second voice may move at the same time. There are 24,887 training sign positions with another upper layer starting and 12,751 below the highest such head. The stored layer is a score voice. No anatomical finger, hand or lower-voice clearance follows from it. MusicXML inverted mordents and MuseScore short trills share a broad class. Preserve raw sign counts and separate compound signs.
- For motion, require uninterrupted notes in a single layer from one pulse attack to the next. Bar position and pulse are in exact written units. Use dotted pulses for compound meters. Suppress spans with any sign or grace, including endpoints. Exclude rests, ties, missing endpoints and ambiguous transitions. A complete direct pulse is the negative control. The first subdivision length would reveal the answer, so the feature is always the entire pulse. Only score context, preceding motion, host position among heads and a planned target are available. Upper chord tones and ornaments inside a single bass note with no corresponding pulse endpoints are outside this test.
- Reserve whole work numbers first. Group movements within suites, variations and numbered sonatas. Leave prior reserved work and edition IDs outside fitting. Compare the highest head at each written onset, reduced to pitch intervals and relative onset spacing. Ignore transposition and a global change of speed. Drop a full match and movements with at least 20% overlap in informative 17-attack signatures. Drop a training file on **any** matching signature against retained reserved files. Ten training files failed this check. Shared generic patterns can cause false rejections. Shorter copies, different reductions or substantially edited versions may remain. No transpositions, repeated renders or artificial opportunities were generated.

## What transferred

Fit a smoothed frequency table with work mass capped at 800 per task. Back off to an add-one pooled distribution through clock, previous motion and the planned destination. Clock sees notated pulse width, ternary grouping, phase and duration class. The previous and landing tables share the clock prior. Average the two and smooth their joint context toward that average. Prior strengths are fixed at 24, 48 and 64 effective observations respectively. The grouped shuffle permutes each task's labels within each training work, preserving the task's opportunities. The small control refits the identical model on retained R024 training editions alone. The additional ablation omits only the 21 new PDMX work numbers.

Numbers below are mean natural-log loss per work. Each cell gives clock / small / expanded. Lower is better.

| Question | Scarlatti development, 22 | Later Scarlatti, 23 | J. S. Bach, 12 | C. P. E. Bach, 33 |
| --- | --- | --- | --- | --- |
| Mark present | .101 / .101 / **.084** | .108 / .105 / **.088** | .092 / .090 / **.069** | .210 / .262 / **.194** |
| Interior movement | .499 / .418 / **.398** | .564 / .450 / **.426** | .408 / .313 / **.299** | .392 / .322 / **.317** |
| Last interval | 1.230 / 1.064 / **1.047** | 1.232 / 1.044 / **1.033** | 1.269 / 1.120 / **1.105** | 1.358 / 1.230 / **1.206** |

All three also pass the multiclass Brier check, the fitted shuffle comparison and pooled baseline. Mark prediction additionally improves loss on the marked events compared with clock and small. In a further control, re-estimate the tables without any Scarlatti for its two checks and without any Bach catalogue group for the other two. All three decisions still beat the equivalently reduced clock model in aggregate. Improvement is uneven. The Bach-excluded mark estimate wins on just 19 of 33 C. P. E. Bach groups.

**The 21 additions alone do not explain the gain.** Omitting them improves movement loss on all four sets. For the later sonatas it moves from .4258 to .4252. On C. P. E. Bach, average predicted mark probability is only 1.41% against 4.55% observed. Family loss there is 2.334, worse than the pooled 2.138. Early-onset loss on the suites is .680 against .544 on the clock. The one Couperin group also reverses the mark gain, .416 against .363. Buxtehude, Rameau, Handel and Couperin remain small diagnostics. These results argue for testing relative placement and interval scoring before any change to the player's absolute ornament rate, timing or family choice.

## Reproduce and inspect

Run in this checkout with the existing local source archives, S01 cache and R024 index. Files are processed one movement at a time. Local numeric feature shards and per-work losses remain under ignored `local/round026/banks/`. The extraction reported a peak resident size of about 137 MiB on this machine. All three commands run serially.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
D=pretrain/round026/banks
.venv/bin/python -B "$D/extract.py"
.venv/bin/python -B "$D/fit.py"
.venv/bin/python -B "$D/check.py"
```

[Predictor](law26.py) and [count tables](tables.json) need only Python's standard library. The tables hold 13,726 fitted class counts in 4,648 contexts, 7,874 nonzero. Every saved table was reloaded, independently rebuilt and compared exactly. The tests reject an attempted first-subdivision feature, confirm copy detection under scaling and transposition and exercise gaps, layers, ties, repeated notes and compound marks. **No value from this study has been wired into playback here.**

```python
from pretrain.round026.banks import law26
import json
from pathlib import Path
weights = json.loads(Path(law26.__file__).with_name("tables.json").read_bytes())
context = dict(bar=4, pulse=1, beat=1, prev_length=.5, prev=2, goal=-2, top=True)
movement = law26.predict(weights, 'move', **context)
join_if_moving = law26.predict(weights, 'join', **context)
```

Use written quarter units, zero-based bar offsets and directed semitones from previous to current and current to planned next. For `mark`, `family` and `grace_into`, supply the host's written `length`. The next pitch then refers to the next printed note of the voice. For `move`, `shape`, `begin` and `join`, it refers to the next pulse's key. A family is conditional on a mark. A shape, beginning and join are conditional on movement. These estimates are correlated and must not be multiplied as independent votes.

## Sources and rights

The [edition ledger](editions.json) identifies source members, their native metadata, prior uses and rejection reasons. The [archive ledger](inventory.json) records revisions, credit links and individual DCML DOIs. DCMLab's collections are credited to Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier, with each edition's own authors, annotators and reviewers in the pinned archive. See the [project credits](../../../player/SOURCES.md) and [S01 edition records](../../specials/left/sources.json). The README files state CC BY-NC-SA 4.0 and the citation files state CC BY-NC 4.0. Preserve attribution, noncommercial use, both notices and share-alike terms for these adaptations. The [PDMX release](https://doi.org/10.5281/zenodo.15571083) provides the separate catalogue and MusicXML data. The 129 admitted PDMX training files comprise 126 CC0 entries and three carrying the Public Domain Mark. These are archive declarations. No new rights determination is claimed. This work extracts statistical notation labels and fits conditional counts. The player, recordings and score archives remain untouched.
