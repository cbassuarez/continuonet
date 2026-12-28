# Reversing the bow on a sounding string

In *Gaillarde* at 75.901 s, the hair reverses on two strings at once. The practice sampler replays both isolated attacks after the scheduled 25 ms turn. On the upper string the combined sound briefly drops 21.4 dB below its preceding level. Both strokes use the same recording.

The [candidate](../../dev/practice/bow_contact.js) starts farther into that recording’s attack when the bow reverses on the same course and key within 35 ms. The incoming note must last at least 240 ms. A slur retains the moving-bow entry already chosen by the sampler. The offset advances at most 150 ms or 30% of the note, whichever is shorter. A return stroke enters slightly earlier in the recorded attack than a push. These limits and the directional difference are trial settings. The recordings carry no verified bow-direction labels.

The playing times, pitch, gain, file, loop points and damping policy stay fixed. Changing the offset changes which part of the body plays and can change the phase chosen for the release. The existing release level adjustment remains active. The helper stores only the key, direction tag and end time in a weak map keyed by the contact node. The sampler already supplies the previous contact from the same bus and course.

## What changed

The R115 practice bridge issued 1,757 contacts across 16 dances and three composed examples at seed 71102. The evidence uses Kristina Wolfe’s recorded [Orchidea bass viol bank](viol_bank.md) and [fingerboard strokes](TASTO.md), credited under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [audit](bow_contact.py) runs the real selector and source scheduler against locally decoded FLACs. It reconstructs each course dry at 44.1 kHz. It sums the retiring and incoming stroke with the contact mute applied. It leaves out other courses and room processing.

| Close reversals | Contacts | Median trough before | Trial | Below −12 dB before | Trial |
| --- | ---: | ---: | ---: | ---: | ---: |
| Inside one grip | 48 | −16.1 dB | −9.4 dB | 43 | 11 |
| Between grips | 53 | −14.9 dB | −9.0 dB | 44 | 6 |
| Total | 101 | −15.2 dB | −9.1 dB | 87 | 17 |

The reference is the 60 ms ending 55 ms before release. The trough is the quietest 20 ms RMS window, stepped every 5 ms from 20 ms before the new onset through 100 ms after it. The −12 dB cutoff is diagnostic. In 67 cases the first 100 ms of successive attacks had normalized zero-lag correlation above .99999. None did after adjustment. A different offset still uses the same recorded bow.

All 1,656 other contacts kept their own source offsets and curves. The preceding sound can affect the next transition. Two later relative troughs deepened by more than 2 dB, in *Pavane* at 30.935 s and *Marche* at 82.945 s. Their absolute minima fell by 0.45 and 0.35 dB respectively. The preceding reference had grown louder.

In a dry mono comparison the *Gaillarde* reversal was still articulated, with less of a break. Its two troughs changed from −13.3 and −21.4 to −5.3 and −9.3 dB. Leonarda’s opening reversals at 2.315 and 4.558 s sounded subtler.

The [browser comparison](../../dev/practice/bow_test.mjs) replayed those fixed R115 contacts on R120 practice sessions `dd29387057ca` and `d7a1417a0519`. This isolates the sampler from any changes in inference. Offline Web Audio reproduced the dry measurements within 0.034 dB for the 101 reversals and 30 controls. All 30 controls matched sample for sample. Through the stereo room, the *Gaillarde* double stop dipped by 14.0 dB before adjustment and 5.9 dB after. Both Leonarda turns and both *Siciliana* turns had shallower dips too, though the shared recorded tone remained audible. Whole-excerpt RMS changed by at most 0.11 dB. The [report](../../local/instrument_practice/bow_contact/browser.json) lists each pair with control first, a 650 ms pause and the trial at unchanged gain.

## Reproduce

~~~sh
CONTINUONET_ROUND=115 .venv/bin/python -IB pretrain/instrument_practice/bow_contact.py
node dev/practice/bow_test.mjs 8856 8857
node dev/practice/bow_test.mjs --inspect
~~~

Pass `--capture` to refresh the [issued notes](../../local/instrument_practice/bow_contact/issued.json) from the unmodified R115 practice sampler. The [measurements](../../local/instrument_practice/bow_contact/contact.json) record session `71d0b7f6cf6b`, control module `be3acb3856c2` and candidate `cf207b704f9a`. The five in-memory edits in `WORKER` show the integration point after the R115 release adjustment. They expose the prior course contact to the new function just before the first voice starts.

The browser command expects two R120 practice previews, with `CONTINUONET_SPEAK=1` only on the second. The [preview patch](../../dev/practice/bow_patch.py) runs after the release adjustment. With saved pairs, `--inspect` alone checks the WAV hashes and recomputes the room measurements offline.
