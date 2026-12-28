# A strain, its return and the next strain

Choose a dance and leave the number of passes at one. The two strains of a binary dance each sound twice. The rondeau has a refrain and two different couplets, with the refrain returning after each. During a fresh performance the line above the staff identifies the strain. Setting two passes asks for two complete forms. The grounds retain their own repeating bass and closing note.

## Written score and sound

The [catalog](presets.js) stores each strain once and declares the order. The full written-out order goes into the staff, editor and address so each return has its own cursor positions. The [page](form.js) recognizes an exact match after reopening a link. A pitch, figure or duration edit that breaks the match leaves an ordinary editable linear score. A take retains the notes actually scheduled on that reading.

The [worker bridge](form_bridge.py) calls the existing R106 `reader.chains` once per strain, with the ordinary retry allowance. Each new call previews the actual next two bass events. The final call closes without a preview. Only the committed portion can sound or contribute to the next history. The cut and pause follow the verified hand. A failed strain returns an error before the form is scheduled.

Each hand, voice and pulse comes from the immediate predecessor. The bridge also keeps a separate R106 summary of up to eight realized statements for each strain. After a couplet, the next A receives the preceding A's statement history and the couplet's physical context. In the last strain the score planner accounts for final alterations. For example, the last B in an Italian minor dance can end with a major third even when the first B ended in minor. Removing that distinction originally caused four dances to lose recognition of B.

R106 uses this history in its existing free-roll decision on eligible harpsichord passages. A return has its own seed and can remain plain. The [bass viol](../../pretrain/instrument_practice/RETURN.md) receives the whole keyboard proposal and its timing. The R106 observation describes that proposal. The viol separately remembers its bowed contacts.

In the diagnostic export, `trace.sections` gives each strain's label, half-open bass range, seed, preceding statement count, R106 observation, pause in milliseconds and individual reader MIDI digest. The combined digest describes the scheduled events. The [installer](form_patch.py) changes only the opt-in snapshot.

## Organ color at the return

The [organ response](organ_return.py) is an editorial rule for a pair of prepared manuals. The left hand stays on the 8′ sound. Where a previous statement left room for a brighter answer, the right hand can move to a manual with both the recorded 8′ and the recorded 4′ pipes for one phrase. This adds an octave of pipe sound without requiring another finger. It leaves the native registration alone on a first statement, when a 4′ rank is already present, or on a section with a rest or a prescribed hand instruction.

The preceding statement of this same strain supplies its mean upper pitch, rolled span, divided span and bass movement. A moving bass or at least an eighth of the strain occupied by either type of ornament leaves the return plain unless the reader already selected color. After a mean upper pitch above C5, an answer must lie at least a fourth lower. Among available groups the rule favors exposed held notes in a lower register. It requires three distinct pitches, 1.25 seconds of phrase and 0.6 accumulated seconds of held sound beyond the initial 280 ms of each attack. These thresholds and the response are working judgments. The reader has no learned registration labels for them.

The [bridge](form_bridge.py) imports `organ_return`. The [installer](form_patch.py) provides the same source to the worker at `/player/organ_return.py`. Before the reader consumes the request, preserve `protected = bool(part.get('hands') or part.get('silent'))`. After appending the issued notes of an organ strain, before advancing the clock, call

~~~python
trace[-1]['organ'] = organ_return.register(
    notes[issued:], join, part['continuation']['after'], elapsed, protected=protected)
~~~

The function matches every scheduled pitch, onset and release to R106's committed assignments. It can set bit zero of the fourth element of a right-hand note. It leaves the key times, held contacts, fingers, bass and original MIDI digests intact. The overall schedule fingerprint includes the actual rank bits. The section trace reports the earlier observation, added pipe count and any entrance and exit times, or a reason for leaving the schedule alone.

A new manual needs a gap of at least 73 ms after every sounding right-hand key has lifted. R106's own `cadence11._register` uses 68 ms. The additional 5 ms allows for rounding in a saved take. A tied note keeps the entire group on the same manual. Returning to the original manual takes another such gap before a subsequent right-hand attack. The last group of a closed performance can end on the new manual. Open transport cuts always leave it on the original manual. This models clearance of keys, without measuring a real player's reach between manuals. Pipe releases and room reflections are free to overlap. The rank bit affects fresh attacks only.

## Checks

Run from the ContinuoNet checkout with the local R106 archive and sibling site present.

~~~sh
v=.venv/bin/python
t=dev/practice/form_test.py
"$v" -IB "$t"
"$v" -IB "$t" --control 71186
"$v" -IB "$t" --control 71155
"$v" -IB "$t" --catalog
"$v" -IB "$t" --seed 71222 --catalog
"$v" -IB "$t" --instrument organ --catalog
"$v" -IB "$t" --instrument organ --seed 71222 --catalog
"$v" -IB dev/practice/organ_return_test.py
"$v" -IB "$t" --instrument viol --catalog
~~~

The [native tests](form_test.py) include an original ABACA exercise. At its first return, deleting only the remembered refrain from the reader input leaves the previous hand, voice, pulse, score and seed fixed. In a selected example with initial seed 71222, the returning A used seed 87060 and issued 97 notes with the memory and 43 without it. The two earlier probes had equal schedules by note count and identical MIDI digests, with 72 and 52 notes respectively. This is an existence check. It does not measure how often a listener would notice or prefer the difference.

A second exercise crosses two full binary forms, with preceding statement counts of 0, 1, 0, 1 and then 2, 3, 2, 3. It rejects damaged history and a changed written return. A third keeps four explicit rests silent and four tasto solo passages down to one bass note each. Two unstructured controls, a harpsichord reading and a continuing organ reading with a rest and solo, returned the same JSON bytes as the original local bridge.

Each catalog run covers 15 binary dances and one rondeau, 65 strains and 1,185 written bass positions. All 64 keyboard schedules completed across harpsichord and organ at seeds 71102 and 71222. On the first harpsichord run the Menuet issued 74, 65, 67 and 65 notes in AABB order. The Rondeau issued 35, 74, 53, 82 and 38 in ABACA order. Both returns of the refrain had a different pitch sequence. Each call also received a fresh seed, so the counts alone cannot establish a memory effect.

[JavaScript checks](form_test.mjs) exercise address recognition, the actual `Performance.add` schedule without a live clock, and the preview snapshot's take encoder and decoder. They check instrument selection after reopening an address, each pitch and gesture tag, and the 5 ms quantization of note and bass times. Keyboard takes use version 1. The bass viol uses version 2, or version 3 if any note requests sul tasto with bit 256. An organ address rejects both detailed versions. At seed 71102 all 16 viol schedules passed with a verified bank mounted. Across 1,617 notes, six sul tasto requests gave six version 3 takes.

Across the 32 returns in one pass of the dance catalog, the added manual sounded in six returns at seed 71102 (134 additional 4′ attacks) and five at 71222 (149 attacks). In the other returns the registration chosen by R106 stood.

The revised dances changed the available right-hand lifts. The Rondeau now has a ten-event refrain and couplets of 13 and 20 bass events. The Bourrée now leads back with a pickup at the end of A. The earlier test readings of Rondeau at seed 71102 and Bourrée at 71222 no longer offered a suitable group between lifts or after the last lift. Both remain in the tests as unchanged controls. The next Rondeau seed, 71103, offered a closing group at the preset’s inferred 92 bpm and 0.25 ornament setting. The revised Siciliana and the Corrente cover interior changes on a B and an A respectively. The registration rule stayed fixed.

The [organ control](organ_return_test.py) replaces the prior divided span with 250 parts per thousand and regenerates each reading. It fixes the number of statements, seed, immediate predecessor and score. Both passes have identical R106 MIDI digests, physical assignments, pitches, onsets, releases, bass times and length. The table counts extra 4′ pipes in the original reading. The substituted history suppresses those additions. A saved take passes through the preview's `Keyboard.note` with a test double observing the selected pipe rows.

| Dance and seed | Answer | Additional 4′ attacks | Entrance lift | Exit lift | 4′ versus 8′ median |
|---|---|---:|---:|---:|---:|
| Rondeau 71102 | unchanged | 0 | — | — | — |
| Rondeau 71103 | final A | 19 | 149 ms | close | −5.18 dB |
| Pavane 71102 | repeated B | 41 | 99 ms | close | −5.46 dB |
| Siciliana 71102 | repeated B | 25 | 75 ms | 172 ms | −5.68 dB |
| Bourrée 71222 | unchanged | 0 | — | — | — |
| Corrente 71222 | repeated A | 17 | 74 ms | 89 ms | −5.30 dB |

The sample check decodes all 50 distinct pipe MP3s behind the 51 playable keyboard keys with FFmpeg. For attacks lasting at least 520 ms it compares the stereo RMS of each isolated rank over 100–390 ms with the map's rate and gain. The measurements cover 11 Rondeau attacks, 20 Pavane attacks, 17 Siciliana attacks and 13 Corrente attacks. They precede the release splice, shared reflections and master compression. These checks establish differences in the scheduled pipes and isolated signal energy. The [Rondeau excerpt](README.md#four-matched-phrases) also passes through the full browser signal chain. Listener preference remains open.
