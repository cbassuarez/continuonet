# The same ground with a different upper entry

**Keep the source choice explicit.** On bar eight of the original exercise below, the last key of a three-key grip arrives 201 ms later with Pachelbel's chaconne statistics than with Bach's passacaglia statistics. Swapping just the dance labels while keeping each source fixed leaves both performances byte-identical. The evidence for an automatic rule fails.

## Play the result

In the unpacked R027 player, import its own `reader`. These are ordinary requests. The source supplies numerical preferences only.

~~~python
import reader
q = dict(text='C3*3 | E3:6*2 F3 | A2*3 | D3*2 G2', finish='C3*3',
         key='C', meter='3/4', bpm=78, passes=2, seed=28038,
         instrument='harpsichord', school='continuo', timing='micro')
a = reader.chains(**q, style='chaconne', upper='pachelbel-p43')
b = reader.chains(**q, style='passacaille', upper='bach-bwv582')
pair = [reader.verified27(v) for v in (a, b)]
s = reader.chains(**dict(q, meter='6/8', seed=28031),
                  style='sicilienne', upper='bach-bwv1031')
~~~

* On the return to D3, MIDI key 77 enters at 16.591 versus 16.390 seconds from MIDI start. The prefix, left-hand events, pitches, release ticks and clock through this note agree. Later the adaptive clock drifts by up to 1.086 ms and a subsequent upper onset shifts by one tick. The strict whole-performance clock control fails.
* With seed 28031 the same 3/4 comparison changes one onset in the opening chord by 198 ms. Later clock drift peaks at .668 ms.
* In the 6/8 example the opening attacks occur at 0, .5945 and .7927 seconds. The second attack falls halfway through a dotted quarter. Using `upper='meter'` gives 0, .0471 and 1.2757 seconds. Later notes and timing differ substantially. This comparison illustrates a possible subdivision, with no isolated title effect.

[Plan for the player](PLAY.md) · [All native comparisons](native.json) · [Replayed examples](audit.json)

The unmodified player verified all 216 requests across organ and harpsichord, with no retries. Changing only the labels changed zero of sixteen sets in each meter. The normalizer maps passacaille to unspecified. Explicit Lully sources changed five of sixteen upper parts, keyboard Pachelbel versus Bach changed eight, and BWV 1031 versus meter changed six. No changed pair kept the complete tempo map. The short moving-figure control yielded identical MIDI across all options in each meter and instrument. The two triple examples above were selected after inspecting the failures of the full clock control. All six follow-up replays matched the saved MIDI, and swapping only the label in each left its bytes unchanged.

## Can the title predict how the upper hand returns?

[Plan](PLAN.md) · [Score counts, credits and held losses](written.json)

Measure exact recurrence of upper attack positions four or eight bars apart in written order. Collapse simultaneous attacks. Discard empty endpoint bars, reject gaps in the intervening score and skip repeat signs without unfolding. Match by meter, lag and the earlier bar's attacks per pulse in three bands, through one, through two, and above two. Hold out the entire composer's work. Average within work, then within composer, then across composers. Each conditional estimate shrinks toward its parent by two composer equivalents. Both labels must have support. Lower log loss in nats is better.

| Meter and part | Held works | Scored pairs | Without title | With title | Swapped |
|---|---:|---:|---:|---:|---:|
| 3/4 keyboard chaconne | 3 | 630 | .499 | .499 | .491 |
| 3/4 keyboard passacaille | 2 | 98 | .595 | .599 | .576 |
| 3/4 all chaconnes | 9 | 2,252 | .525 | .529 | .540 |
| 3/4 all passacailles | 2 | 331 | .641 | .684 | .653 |
| 6/8 sicilienne | 2 | 25 | .384 | .270 | .409 |
| 6/8 gigue | 5 | 547 | .604 | .582 | .661 |

The keyboard chaconnes repeat their rhythm in 20.3% of eligible pairs against 14.8% at neighboring lags 3, 5, 7 and 9. The keyboard passacailles yield 33.2% against 22.2%. With a repeated lower downbeat pitch class the title helps only the passacailles. A low pitch class alone cannot identify a returning bass pattern. For organs the bottom staff observes pedal activity, with no substitution of manual bass notes during pedal rests.

In 6/8 the Purcell work contributes just three scored pairs. The two siciliennes overlap in the earlier catalog's fuzzy title grouping. Holding both out removes same-title support. The [anonymous families](../../round027/styles/SICILIANO.md) also split. One primary family improves from .343 to .260 and the other worsens from .515 to .538. The single 12/8 sicilienne has no held counterpart. No general transfer claim follows.

## A narrower possibility

[Exploratory selection](ENTRY.md) · [Controls](entry.json)

Given a fresh lower downbeat and some upper attack in the bar, examine the cases with a fresh upper entry on exactly one of beats one and two. Within 3/4 keyboard writing the three chaconnes favor beat one by 15 to 3, 19 to 7 and 9 to 5. The two passacailles favor beat two by 25 to 20 and 3 to 2. Adding the title reduces held loss from .640 to .602 and .775 to .685 respectively. This contrast was picked after seeing the counts.

Only 108 of 431 active bars qualify. Lully's keyboard part in the passacaille contributes five qualifying bars. Using the soprano instead reverses the passacaille improvement. Removing duplicate upper rhythms puts passacaille loss above a fair coin. Restricting to lower pitch returns raises chaconne loss from .802 to .906. In native MIDI the Pachelbel and Bach controls yield 58 to 12 and 60 to 12 first versus second entries. Both favor beat one. The current source control changes subdivision and density without reproducing this written distinction.

## Reproduce

Use the previous [R025 PDMX ledger](../../round025/dances/sources.json), [R027 supplemental ledger](../../round027/styles/siciliano.json) and pinned local MusicXML archive. The scan covered 27 CC0 and seven Public Domain Mark files. One 4/4 gigue is outside the comparison. Five anonymous entries represent at most two source families. No new works, recordings or independent listener evidence were added. The lower staff of the Visée edition duplicates the upper part and is excluded as bass. A second traverso is also excluded. The matched Lully comparison uses the last part's piano staves instead of the lead vocal. The local measurements contain no score excerpts.

From the checkout with the R027 zip and matching unpacked directory in `local/round027/`, run sequentially.

~~~sh
for script in collect28 compare entry native audit; do
    .venv/bin/python -IB "pretrain/round028/dance/$script.py" || exit 1
done
~~~
