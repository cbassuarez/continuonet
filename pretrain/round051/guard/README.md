# R051 handoff boundaries

**The exact six-event return offered a correction at event 2. Merely writing the unplayed last chord explicitly removed the offer.** At seed 30102 the ordinary upper draw, all MIDI and the emitted handoff remained identical. This isolates recognition of the complete written statement. The draw did not switch in this example.

[Plan](PLAN.md) · [Current seal](1a7ca55fea43.json) · [Initial validation probe](425f2d658c6e.json) · [Tests](check.py)

## Played checks

The current seal passed 31 stream stages and 33 malformed handoff controls. Across stages the audit checked 846 retained contacts, counting repeated readings separately. The [R042 verifier](../../round042/guard/proof.py) reconstructs the observations and independently computes the recurrent correction. The wrapper also checks both physical stages together, including the 48 and 73 ms pauses. Clipped notes are sorted **after** clipping because distinct end times can become equal. All indices are zero-based.

- The first six events of the extended arc stop just before the appended finish. Width 6 is present. On the following pass keep only three events. The eligible event 2 has eight earlier observations. Changing event 5 from `A2*2` to `A2:53*2` leaves the candidate draw, MIDI and token unchanged but removes the offer. Changing only the previous statement also removes it. Keeping just two events leaves the candidate in preview and produces no offer. An older token with the optional width omitted remains playable without the new return.
- A cut inside a longer statement, a divided figure, a cut inside the ending or the second statement, and a projected rest in the previous statement all remove the width. They lead to no new offer at the next call. A bare bass preserves the measured observation, including absence of central upper movement, and the width. Committing two complete statements restores the six-event marker.
- The seven-event D minor organ example with a written 763 gives two offers at events 2 and 3 after a completed statement. On the next repetition both still qualify at the capped depth of 16. The intervening hands and obligations verify. In these selected six- and seven-event cases all eight new offers, including replay, retained the existing draw.
- In the R024 carry exercise, seed 24934, an explicit held upward stroke on the last retained event 5 changes the MIDI. The actual resulting handoff includes width 6 and is playable on the next call. The earlier R042 arc chain still accepts its legacy eight-back correction at event 1 on seed 320060. Each prior four-event job has no new width field.
- An exception injected while the ordinary gate is live restores the request state. Replay matches the complete evidence. Deleting the returned width after verification fails the evidence check.

## Validation and remaining limit

On `425f2d658c6e`, boundary validation followed the first draw. Of 33 targeted checks, 22 inconsistent tokens passed without an offer on a tiny cut, an edited or nonordinary request, or a history too short to supply a draw. On `1a7ca55fea43`, checking the boundary while decoding the history rejects all 33. These include invalid field types and widths, valid but incompatible widths, missing or interrupted observations, a mismatched local ordinal, a stale digest and a closed hand.

**Separate inherited type check.** With a recomputed body checksum, replacing the second history entry's integer local index 1 with Boolean true passes the numerical comparison in the boundary helper. Ordinary entry rejects it as malformed. A projected call or `anticipate=False` accepts this malformed history and preserves the Boolean through a one-event cut. The next ordinary call rejects it. Neither produced a false offer. These three probes appear separately as `boolean_local` in each report. Validate written-field types on every route that accepts prior state. A checksum detects accidental changes and does not authenticate the producer of supplied data.

The cases are deliberately exposed diagnostics. Initial scouting used the six-event variant at seeds 30101 through 30106, a short seven-event exercise and the earlier 763 example. Last-event stroke scouting on short lines met protected closing chords, so the successful stroke uses the exposed R024 carry exercise with the last three events designated as finish. No native reading, test panel outside this diagnostic, model or interface was changed.

```sh
D=pretrain/round051/guard
.venv/bin/python -IB "$D/check.py" local/round051/player-425f2d658c6e
.venv/bin/python -IB "$D/check.py" local/round051/player-1a7ca55fea43
```

Each invocation verifies the named archive and all manifest entries. The first seal runs only the prior-state probes and the initial hand needed to exercise them. The second also runs the complete paired stream checks.
