# Can the hand keep its other fingers down?

A single octave fits a hand. The octave C–C held while D moves to E♭ poses a second question. The free fingers must reach between two occupied keys. In this model only the index can reach either interior pitch against the high C. A 16 ms lift between D and E♭ fails. A 29 ms lift works if the two attacks themselves are sufficiently far apart. Two feasible chords in isolation can still have no feasible connection.

## Evidence and assumptions

[Parncutt, Sloboda, Clarke, Raekallio and Desain, *An Ergonomic Model of Piano Fingering for Melodic Fragments* (1997), table 1, p. 346](https://static.uni-graz.at/fileadmin/_Persoenliche_Webseite/parncutt_richard/Pdfs/PaSlClRaDe97_FingeringModel.pdf#page=6) gives estimated practical and relaxed spans between finger pairs. The simultaneous screen uses their practical maxima in semitones with an additional project ceiling of one octave. A cost above the relaxed span helps choose between possible fingerings. The original article concerns piano melodies, acknowledges variation between hands and makes no historical claim. This project extends the span screen to held keyboard chords. These hand geometry assumptions contribute no performance timing samples.

Historical fingering varied even between keyboard sources close in time. See [Frederick Hammond, §§19.63–66](https://girolamofrescobaldi.com/19-the-performance-of-frescobaldis-keyboard-music/) and [*Touch in Early Music*, pp. 2–3](https://www.harpsichord-method.com/touch/touch.pdf#page=3). A released finger may pass another. For a sounding note this first model demands continuous contact by its original finger. A player using silent substitution could manage some rejected passages. Conversely a solver witness cannot measure a particular player's hand or the actual key widths and depths of an instrument.

## Contact rules

- The solver reads every actual attack and release. Tempo changes are integrated across a held key. In the exported MIDI, tracks 0 and 1 belong to the same left hand and track 2 to the right. The two hands stay in order. Overlapping contacts on one key fail.
- Thumb is 1 on both hands. Mirror the keyboard for the left hand. Each sounding key has one distinct finger, ordered from thumb to little finger. All simultaneous pairs must satisfy the span table. Index and little finger must be separated by at least two semitones.
- The cutoffs below are editorial engineering assumptions. A finger needs 120 ms between its own attacks and 24 ms after release plus 10 ms per white-key width travelled laterally. Raised keys are placed halfway between adjacent naturals. The separate key audit still checks the instrument's reset and repetition limits. These are different tests.
- Immediately after release, two distinct fingers may exceed the simultaneous reach by one semitone. They can also cross by two semitones, or by the thumb passage limit from the table when a thumb is involved. Each full 8 ms of additional lift buys another semitone of relative displacement. The rule applies across every relevant contact pair, including pairs separated by other fingers' intervening attacks.
- The search mildly prefers central fingers on raised keys, smaller stretches and less crossing. These costs resolve alternatives. They supply no label of authenticity for any school. There is no simulated wrist, force, tendon or key-depth model.

## Search and repair

The solver keeps every reachable assignment to fingers whose notes can affect a future contact. It merges equivalent histories and reconstructs one path by backtracking. Ties cannot acquire a new finger in the middle. A failure identifies the incoming attack and the nearby constraints where the path runs out. It is a diagnostic, not a minimal conflicting subset.

The optional release search minimizes the sum of musical time removed across earlier right-hand keys. For each pair of fingers the search computes the latest possible preceding lift. If more than one later note constrains the same release, only the extra time shaved counts. The state retains the finger and current endpoint until they can have no further effect. A release can never move before the cut, below a per-note duration of 45 ms, or past its supplied minimum tick. Existing shorter notes and explicitly protected endpoints are fixed. Attacks, pitches and hands are fixed. A collision between hands, duplicate sounding key or left-hand obstacle is outside this repair's scope. The caller must protect required harmony, suspension and cadence notes. Mechanical optimization alone can release an important voice much too early.

## Reproduction

Run from the directory containing the player. The solver itself needs only Python and the local MIDI reader.

~~~sh
python3 -B fingers15.py --test
python3 -B fingers15.py listening/*.mid > finger-witnesses.json
~~~

The test suite checks static grips, held-key transitions, order, key overlap, wide leaps, mirror images, real-time tempo changes, protected releases and altered witnesses. A separate direct checker inspects the assignment against every MIDI contact pair without the optimizer's state or cost functions. Forty-eight small cases compare search with exhaustive finger assignments. Eighty bounded examples compare the minimum release loss with exhaustive endpoint choices.

On the previous 21 V14 demonstration MIDI files, ten passed unchanged. Eleven had at least one right-hand conflict. At tick 1140 of the previous *Reprises*, the held G octave puts an index-finger demand on the B and A between it. The actual lift of nine ticks is too short. In the previous F ground, the A octave and B♭ one semitone above its bottom key conflict at tick 24364. Both had passed the earlier octave-width screen. These numbers describe the archived prior takes.

For integration, use `solve(notes, tempo, ppq)` with the three outputs of `keyaudit.decode`. It returns a pass flag, failures and a finger assignment for every attack on success. `verify(notes, tempo, ppq, assignments)` checks the saved witness. `releases(notes, tempo, ppq, protected, cut, minimum)` returns edits as (start, original end, pitch, track, new end) or None if unavailable. Protected keys and optional per-key minimum tick entries use (start, pitch, track). The original input stays unchanged.

## Optional silent substitution

[Substitution search](substitution15.py) tries the fixed-contact solver first. When a right-hand transition fails, the second search allows one adjacent-finger exchange on a key already sounding for a total duration greater than 350 ms. The key stays down throughout. No extra MIDI note is inserted. Early sources differ on finger substitution. [*Touch in Early Music*, pp. 2–3](https://www.harpsichord-method.com/touch/touch.pdf#page=3) contrasts early examples with Couperin's more extensive use of the practice. The following timing assumptions are engineering choices. They do not specify a historical school's technique.

- Each eligible note has one proposed exchange window, normally near its midpoint. When a wide interval lifts and the next attack crosses to the opposite side of a held note, the solver may put the exchange into that opening. It requires a gap of at least 115 ms for this alternative. 
- The incoming finger and original finger share the key for approximately 40 ms, allowing 35–45 ms after tick rounding. Both outside portions of the note must last at least 140 ms. The window has an additional 35 ms margin from other right-hand attacks. At most one exchange can be in progress at any time.
- For this window the key consumes two adjacent fingers. Every neighboring contact must be reachable against both. Each finger also needs its own travel and recovery time. The model assumes two adjacent fingertips can share the depth of the held key. Particular black keys, finger lengths and key depths can rule out such a move in practice. The single candidate window can also miss possible fingerings.
- The search gives exchanges a large penalty. On success `assignments` records the original attack finger. An optional `transfer` field gives the incoming finger's contact time in `start`, the outgoing finger's lift in `end` and the ordered pair in `fingers`. All times are in the original MIDI ticks.
- In a test derived from an evaded cadence, the right hand initially needs finger 5 on C♯5. Finger 4 takes the depressed key before the bar changes, letting 5 move to D5 at the resolution while the lower two voices take D4 and F4. In another fixture a D4 transfers from thumb to index after the upper octave lifts. The thumb can then reach B♭3. Both examples preserve all notes and releases.

Run `python3 -B substitution15.py --test` to check both exchanges, short-note and impossible-grip rejections, altered witnesses, an ordinary passage and a later conflict following a successful exchange. For the final MIDI, use `substitution15.solve(notes, tempo, ppq)`. On success check `substitution15.verify(notes, tempo, ppq, result['assignments'])`. An unsuccessful search returns `passed=False`, no assignments and the unresolved obstacle in `failures`. A later obstacle can emerge once a prior one is resolved. The fixed-contact release optimizer remains a separate method for proposing earlier lifts. Its proposed changes must pass the full check again after replay.
