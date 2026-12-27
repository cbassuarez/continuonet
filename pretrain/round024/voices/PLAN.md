# R024 · Which line did that hand play?

```text
Given a completed R023 reading, can I follow one upper part through
ornaments and a new grip? Which physically held key prepared a
suspension, changed its function, and actually resolved? Keep G held
over A-flat and G while C and F move independently. Show a conflict,
split role or unknown line when the keyboard and guide disagree.
Never change a note, the bass, or the primary tonus.
```

## Runtime contract

Portable single file `voices24.py`, import as `from r024.voices.voices24 import annotate`. `annotate(p)` returns one JSON-safe dictionary per emitted contact in the exact order of `p['actions']`. Every dictionary has `voice` (one of `bass`, `v0`, `v1`, `v2` or null), `voices` (all evidenced candidates), `role` (primary function), `roles` (including held or overlapping functions), `status` (assigned, ambiguous or unknown), `evidence`, `holds` (subsequent slot indices) and `links` (motion records pointing to action indices). The upper IDs are the player's three ordered guide ranks from the low end. They can diverge from independent part identity at unisons or handoffs. No state, site imports, revoicing, pitch correction or performance changes. `audit(p)` adds aggregate counts, unresolved obligations and ambiguous links.

## Evidence and stop rule

Use integer 960-PPQ depressions and releases. Distinguish a common pitch class, the same key reattacked, and an actual key that stays depressed. Treat the player's clipped voice log as an observed assignment only where it overlaps the same physical key. Cross-check explicit ornament ranks, structural grip, scored bass, suspension and resolution degrees and destination register. A claimed voice conflict stays visible. A left-hand doubling or extra support is not automatically a structural upper voice. Compare with always choosing the nearest structural pitch, count assignments and contradictions, and remove the log to test observability. No supervised fit or blind review. This establishes evidence to be used by future fits.

The development panel includes both A♭–G thirds at seed 71102, the short 3.12, a repeat and the existing G minor 4–3 ground at seed 230571. Validate on the long R023 5.1c, 3.12, a fresh original two-pass exercise in D minor and an original one in F with a 4–3 before the tonic, using seeds 240410 and 240411, organ and harpsichord respectively. Reserve those four evaluations until after the attribution code is fixed. Repetitions, adversarial edits, transpositions and seeds do not count as new works. Retain rejected seeds. Test a split unison, stale logged voice or note, octave substitution, missing resolution, a same-tick reattack, an altered grip and reversed action order. Stop if any attributed resolution is missing a real pitch step or any asserted hold crosses a release. Report failures and unassigned keys. Leave the production player unchanged.

## Frozen verification inputs

The first five development controls exposed an actual bound onset on the next grip, a held principal at the beginning of a diminution, a G that crosses more than one guide position and an added cadence octave. Account for these in the evidence before freezing. Hold the runtime fixed for the following verification. Pin the R023 ZIP and compare against its recorded MIDI hashes for the common panel. Preserve the scores as ordinary user-supplied exercises and two original probes.

* Default R023 presets 51c and 312, one seed each.
* D minor, organ, 82 bpm, 4/4, seed 240410, two passes through `D3:53*2 A2:5#3*2 | Bb2:6*2 G2:53*2 | A2:4-#*4` with a final `D3:53*4`.
* F major, harpsichord, 91 bpm, 3/4, seed 240411, Couperin practice, `F2*3 | A2:6*2 D3 | Bb2:53*3 | C3:4-3*3 | F2*3`.
* Additional stress controls include the R023 shift, thin, breath, up, down and rasgueado modes. A re-timed contact may disagree with its earlier voice log. Account for these stale matches separately.

Measure every retained interval against decoded notes. Measure every resolution against actual contiguous key changes in register and the structural degrees. Nearest-rank and log-removal comparisons are checks of dependence on the available evidence. They cannot measure a true independent performer identity.

The first development replay stopped on the G minor control before the reserved runs. Two keys G and B♭ had attacked together. After B♭ was released, the guide assigned its upper rank to the already held G. The initial version showed a guide link to an earlier attack. Record that change only in the held key's path, with no new attack link. Freeze again before reserved checks.

## Supplement after the reserved run

The original D minor organ request failed the player's minimum coverage test. Keep that rejection. With unchanged observer hash `ae535f52b67fd1150a1947f82791224a549d39ec76c859c3fbcace697c72579a`, add one separate organ request in F with simultaneous seventh and ninth, 4/4, 77 bpm, seed 240416, `F2*4 | Bb2:6*4 | C3:53*4 | F2:97-86*4`. Record it separately even on a native decline. Add the two independent steps as a mechanical control as well.
