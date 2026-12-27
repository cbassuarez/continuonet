# Can the left hand decide when to ornament around a half cadence?

**Keep spontaneous bass turns off.** The strongest local source for this question is a keyboard score with both a lower-staff ornament sign and an editorial cadence. The common training split has **no marked attack** at the half or home arrival, on its immediately preceding bass, or one attack earlier. This is a lack of positive training examples. It says little about an improviser's choice.

[Inventory plan](PLAN.md) · [DCML work splits and counts](counts.json) · [Recording and additional keyboard counts](alternatives.json)

## Keyboard evidence

Join the [R027 exposed bass inventory](../../round027/bass/README.md) to the exact same editions' folded harmony tables. Use [S01's screen](../../specials/left/README.md) for a fresh, isolated bottom-staff attack with no tie, crossing or ambiguous notation. Require a unique harmony onset at that same rational quarter position and measure, a root-position major or minor triad without a pedal or applied root, and agreement between the written bass and the annotated root. HC means an editorial half cadence in the primary key on V or v. Home means PAC or IAC on I or i in that key. Keep a local authentic close on the global fifth separate. A descending semitone here means a contiguous bass drop of one MIDI step. It does not establish a particular sixth, retained seventh, or enharmonic spelling.

| Keyboard role | Work groups | Exposed attacks | HC | Home | HC by semitone | Groups with both in one file |
|---|---:|---:|---:|---:|---:|---:|
| Common training | 14 | 2,720 | 12 | 33 | 1 | 7 |
| Earlier cadence development only | 3 | 630 | 4 | 5 | 0 | 2 |
| Earlier cadence test only | 3 | 427 | 3 | 5 | 0 | 2 |
| Earlier transfer only | 3 | 1,721 | 7 | 17 | 0 | 2 |
| Bass development | 21 | 4,894 | 25 | 65 | 3 | 13 |
| Bass test | 69 | 34,661 | 149 | 295 | 8 | 45 |

Every aligned HC is major. In the common training split five minor arrivals are locally authentic on the fifth. They stay distinct from a minor HC. The only descending-semitone training HC lacks an unbroken chain to the earlier host. No independent training estimate for A♭ to G follows.

The common training set comprises 14 Scarlatti sonatas. Across all 2,720 attacks only five have a sign or grace, none a single mordent. Across HC and home opportunities, the counts of marked hosts are 0/8 and 0/20 two attacks before, 0/12 and 0/22 on the approach, 0/12 and 0/33 on arrival, then 0/9 and 1/18 on the next contiguous attack. These are per-role totals before matching movements or durations. A host can serve different roles near different cadences. Absence records the edition's silence about a sign.

For the R027 screen require at least MIDI 48, written duration 0.5 to 1.5 quarters and no adjacent known repeat or semitone. A stricter count requires both neighbors, all three in MIDI 35–64. Neither approach nor arrival of a contiguous falling semitone can pass either screen. The [requested pincé](../../round024/bank/turn24.py) also protects recognized obligations and uses the original [clearance rule](../../specials/bass_turn.py). It checks the auxiliary, competing attacks, sounding time and fingers. Preserve that separation.

**The strongest reserve for a later comparison is the earlier host.** With the strict screen and identical duration in one movement, bass test has 17 HC and 31 home opportunities in 13 groups. Just one of those groups contains a descending-semitone HC in this comparison. The common training split has one paired group. No held outcome was used to choose a model.

## Why the roles differ

The first aggregate check followed R027 bass roles. Cross-checking [S01 fifth roles](../../specials/fifth-checks.json) and [R023 transfer](../../round023/phrases/README.md) found six Scarlatti and three W. F. Bach groups that were ordinary bass training material but reserved in earlier cadence work. They contributed to the initial pooled bass-training inventory, so they should never be described as blind evidence. The final inventory quarantines these groups, retains every R027 development and test assignment and removes mark and grace information before counting their hosts. The parser still checks the engraving against tables to reproduce the original geometry. No test outcomes for the earlier bass partitions were measured. These are reused collections. There are zero newly acquired works.

## Other sources and limitations

* **Couperin concerts** give the best direct comparison for a written ensemble bass. In ten S01 training groups, early attacks carry 6/92 signs at HC versus 3/127 at home. On arrival it is 2/110 versus 10/170. Only three groups per position supply any differing outcome after within-file duration matching, and none do after the strict screen. Of nine explicit HC.PHR arrivals, four also have the contiguous descending semitone. Six HCs overall have that bass step. Keep the editorial and interval counts separate. Seven of 91 concert movements lack harmonic tables, three in development and four in test. An ensemble line cannot identify a keyboard hand.
* **R027 training MusicXML** gives a bounded target for manual harmonic annotation. Excluding the flagged BWV 906 leaves 49,511 attacks in 106 files and 95 groups. There are 64 marks in 11 groups and 17 single mordents in three. Under the strict screen, 12 marks and four single mordents survive, the latter in just two groups. This inventory lacks the matching DCML editorial labels. The [R026 screen](../../round026/banks/README.md) and known arrangement caveats still apply.
* **ACoRD 001–003** provides real timing. The [S01 detector](../../specials/fit_returns.py) found six lower turns at three positions in one work by one performer, none manually aligned. At the [previously named possible fifths and tonic controls](../../specials/divisions/performance/README.md), the only returns up to two written attacks before or on the site were two **upper-neighbor** returns at one early tonic-control site. Both possible fifth approaches had zero eligible spans. The first possible fifth arrival exceeded the pitch ceiling. The second yielded 34 eligible spans, all at one written site. Final attacks always lack the required next anchor. These are serious gaps in exposure. Neither fifth has a verified HC label. MIDI has no explicit hand identity. Works 004–005 and all their performances remain outside this count.

[R022](../../round022/cadence/README.md) and [R024](../../round024/ornament/README.md) measure upper-line movement. [R025](../../round025/pairs/README.md) measures openings on reused performances. The [R028 ground](../../round028/README.md), [R029 bridge](../../round029/edits/README.md) and [R030 memory](../../round030/README.md) checks can test whether the bass contacts stay present and unchanged in emitted schedules. They supply no independent choices by historical performers.

## Next experiment

1. Use the strict host **two bass attacks before** the arrival for an explicit-request, same-score placement test. Freeze register, pulse, duration, auxiliary clearance and hand verification. Compare the unaltered reading, current explicit selection and a feasible earlier site. Keep the immediate approach and arrival protected. Include refusals and verify remaining principal duration, upper attacks, bass line and held obligations.
2. For an independent learning target, annotate complete training movements with signs hidden, including plain positions. Record primary tonus, local region, cadence type and quality independently of bass ornament choice. The screened MusicXML pool is a small feasibility test. Add independent keyboard editions and hand-attributed performances with multiple performers, matched tempos and genuine choices both ways before fitting. The exposed-mask ceiling above is already too low for a placement policy.
3. Preserve the 69-group bass test pool and separate whole-work and performer exclusions. Freeze the outcome definition, duration and register matches, comparisons with plain and ordinary choices, and grouped calibration before opening reserved labels. Keep written-mark estimation separate from performed restraint, timing and clarity by ear.

## Reproduction

Run locally with the previously authorized inputs. The scripts produce only identifiers and aggregate measures. No fit, generated performance, downloaded material or archive change is involved.

~~~sh
D=pretrain/round031/evidence
.venv/bin/python -IB "$D/count.py" | cmp - "$D/counts.json"
.venv/bin/python -IB "$D/alternatives.py" | cmp - "$D/alternatives.json"
.venv/bin/python -IB "$D/check.py"
~~~

Retain [source manifests](../../specials/left/sources.json), [DCML and catalogue credits](../../round026/banks/inventory.json), [project credits](../../../player/SOURCES.md) and [ACoRD terms](../../../player/ACoRD-LICENSE.txt). DCML readmes specify CC BY-NC-SA 4.0. Preserve individual citation notices. ACoRD by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025) is used here through the project's aligned lower-contact statistics.
