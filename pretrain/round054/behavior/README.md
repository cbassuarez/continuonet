# R053 dance names on a counted score and a shared incoming hand

**The R033 pulse study rarely preserves the ordinary performance.** In 48 counted readings, enabling it for the same title changed 40 schedules, including 37 bass tracks and 28 finishing upper or lower contact sets. It removed a net 318 right-hand strikes. None of the 40 changes was confined to upper attack times. The archive is the [R053 receipt](../../round053/receipt.json) build. All 216 native calls played and passed key, substitution and committed-hand tests without seed changes.

| Route and contrast | Title pairs | Ordinary changed | Pulse study changed | Upper onset changes alone in study |
| --- | ---: | ---: | ---: | ---: |
| Fixed 3/4 chaconne vs passacaille | 12 | 0 | 2 | 1 |
| Fixed 6/8 sicilienne vs gigue | 12 | 0 | 8 | 5 |
| Returning 3/4 chaconne vs passacaille | 12 | 0 | 0 | 0 |
| Returning 6/8 sicilienne vs gigue | 12 | 0 | 0 | 0 |

The [locked design](PLAN.md) uses six fresh lines, each on both instruments. For the two-statement comparison the R033 test sets every quarter to 750,000 µs before generation. For return calls an ordinary predecessor supplies the identical hand to all arms, and each request uses 80 BPM with natural adaptation. They differ in both clock policy and history. Upper attack and release times allow at most 58.3% and 83.3% correct on the two fixed study contrasts, and 50% on returning pairs, even given perfect recognition of every distinct schedule. This is a ceiling, with no listener or historical inference. All 48 retained-seventh joins in either policy passed the literal checks and sustained both full harmonies for at least 80 ms each.

## Why the distinction disappears

* [Source path](../../round033/music33.py#L65) supplies a preliminary three-key grip on a long downbeat. The R053 play.py lines 154–159 commit it before the later line planner. Of 63 counted pulse records, 60 came through that branch and 40 occurred at the opening. Even the eight confirmed compact long offers changed all eight original grips, reducing 88 upper attacks to 24. Across both routes five proposed contact sets kept attack times but lost exact release identity. [Measured outcomes](result.json) keep them unconfirmed.
* At return, 48 pulse readings yielded two confirmed openings, both triple meter. Each title shared the same written bass, incoming notes and literal resolutions. In a [post-panel replay](entry.json) we changed only continuation.after to null for the first title of every pair. With the actual hand, all 24 final observed entrances had required notes in e.enter. Zero logged a pulse at event zero. Without it, no e.enter was present and 21 logged a first pulse. The replay with the hand recovered every complete record. The guard protects genuine obligations. R033 prior also resets to −1 inside a new job before one complete pulse has elapsed.
* In [a separate screen](compact.json) on identical ordinary title outputs, 11 interiors or openings cleared an approximate base-action, pulse, protection, two- or three-fresh-key and no-carry screen. Only four also had every upper key within 60 ms of the bass. None of the 11 frozen same-uniform draws differed by title. No physical retiming gain can be inferred from these sites.

Enabling the study also suppresses ordinary title placement, stand-alone rehearsal, automatic return memory, arrival restoration and R052 timing. To isolate timing, preserve the ordinary path and the incoming obligations, then test a bounded local operation on existing attacks. Measure prior activity and releases on the actual committed hand. Evidence for increased coverage under those restrictions remains open.

## Rerun from the repository root

```sh
for script in design54 read54 entry report54 compact; do
    .venv/bin/python -IB "pretrain/round054/behavior/$script.py" || exit 1
done
```

[Each comparison](pairs.csv) uses the same labels and seeds within its route. Full ledgers stay under local/round054/behavior. The entry and compact screens are exploratory.
