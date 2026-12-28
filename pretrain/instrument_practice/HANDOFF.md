# Hearing the third at the next bass

I want to know whether a fresh fifth over a repeated bass can make a
held triad lose its third. I will try letting the third join that one
attack when the key has already faded. I will use the hand's existing
voicing and retain the other held finger. I will leave the next tap in
place. I want one accompanying chord there, without adding a moving line.

I compare against 46c02730bdfe4975e0b6fbb6c465d5de31597a8a9df07fcaca6e06e05c26387d
on the mounted R120 reader. I use a direct calibration from the installed
isolated key recordings. I estimate each key 140 ms into the new attack.
I will test a 12 dB disadvantage to both new keys and require room to lift
and hold the key again. I compare the table to fixed age and lifetime
estimates using the same isolated sounds. This is a test of measurement
error within this instrument. I have no independent preference labels.

I will check the original B-flat exercise 73152 and a separate transfer
panel 73321–38. I keep the reported 71111 five-D case for diagnosis after
freezing the choice, across off and all four active levels. I exclude
listening examples, the other sessions' banks and seeds 841000–849999
from fitting and selection. I will measure both missing thirds and missing
fifths, clock, supporting hand, exit and repeated circuits. I reject a
change that needs a new bass attack, trades away the fifth, breaks a finger
assignment, touches explicit duties or alters the clock or exit. If the
played result loses the proposed change I will report that. I will check
the actual player with the room and listen for a single connected chord,
a competing melody or a clipped beat. I reserve judgment of musical
preference for the listener. There is no change to the shared player.

## What to hear

In the [Florid pair](../../local/instrument_practice/handoff/listen/8855/pedal-100-pair.wav), listen for the low D in the middle of each excerpt. The second excerpt starts at 5.6 seconds. I hear more of the minor chord in that attack. The right hand has one more F. A and F start together, with D4 still down. The following F remains where the player put it. The change is confined to bar four.

[Rich](../../local/instrument_practice/handoff/listen/8855/pedal-75-pair.wav) has a similar change. In [B-flat major](../../local/instrument_practice/handoff/listen/8855/bb-100-pair.wav) listen for the D within the new F attack. All pairs have equal gain and the same order. These labelled diagnostics are separate from the pending blind reviews.

## Which key the hand can renew

The earlier [literal reading](OUTLINE.md) already removed an unwanted harmonic substitution. A separate problem remained. On a repeated chord, the opening policy could lift one common key early. When that key was the fifth, two fresh attacks could cover a third held from the previous bar. Finger occupancy alone could count that note as present long after its attack had faded.

The [new proposal](handoff.py) applies to a harpsichord playing an unchanged unmarked or explicit 5/3. It needs a new bass, a single returning fifth and two held upper keys in the same grip. The octave stays down. The other finger can lift at or after the boundary. The lift lasts roughly 55–76 ms, with the third no more than 56 ms behind the fifth. At least 420 ms must remain before its planned release. Explicit preparations, resolutions, caller masks, continuations, sectional forms and other instruments keep their earlier treatment.

The [direct calibration](../../dev/practice/handoff_acoustics.py) measures 51 keys from 25 verified isolated recordings. It retains the early rise and the different decay of each key after pitch and gain mapping. On 379 key pairs at 161 ages, predicting a 12 dB deficit against one fresh companion in the 40–240 ms window gave balanced agreement of .500 from grip membership, .880 from age, .928 from the 30 dB lifetime, .970 from the 20 dB lifetime and .991 from interpolating the 100 ms envelope at the window center. These are comparisons with the same recordings. The runtime checks the third against **both** fresh notes and uses the quieter one. No preference or historical rate was fitted.

| Amount on 71111 | Age of F4 at A3 | Estimated deficit to quieter key | Upper attacks before → after | Outcome |
| --- | ---: | ---: | ---: | --- |
| Off | — | — | 7 → 7 | Bypass |
| Sparse | 1.668 s | 17.0 dB | 22 → 22 | Later hand changed, keep original |
| Moderate | .816 s | 10.0 dB | 28 → 28 | F still near, only .397 s left |
| Rich | 1.533 s | 16.0 dB | 34 → 35 | F4 at 12.463 s |
| Florid | 2.020 s | 19.5 dB | 40 → 41 | F4 at 12.464 s |

## Keep the rest of the phrase

The first trial changed tempo in three C-major tests. In the B-flat exercise at half intensity it moved the following bar by about 231 ms. An extra contact changes the observed history and can change the reader's next gesture. The final trial plans the second hand under the original native clock via `clock33` before committing any keys. The observation and feedback come from the new contacts. The solver runs a second time only if the first reading offers a candidate. The cost can approach two readings.

A complete comparison requires the same seed, structure, clock, bass and registration. Every original assignment must match, except for a nominated split of a held third with the same finger and end. A declined proposal, failed hand or changed downstream contact keeps the original reading at its seed. A follow-up hardened the refusal path and required the split on both passes. Injected retry errors on the optional solve retained the original MIDI in each of six error classes.

* [Native five-D checks](../../local/instrument_practice/handoff/bd7d67e0fbf3/native.json) cover 12 seeds and five settings, 5,777 assignments. Across 48 active readings, 20 had proposals. Fifteen readings gained 16 strikes. Sparse changed 0/12, Moderate 2/12, Rich 6/12 and Florid 7/12. The dry time with the third at least 12 dB under both other notes averaged 2.101 → 1.902 seconds. The estimate of weak fifth time stayed 6.855 seconds. One pre-existing three-key circuit remained. All 12 off cases were identical.
* [Separate exercises](../../local/instrument_practice/handoff/panel/paired-bd7d67e0fbf3.json) cover 65 requests on 18 seeds. Three changed, all on one C-major opening. Each added E4 with finger 2 to a fresh G4. The final clock, earlier and later onsets, unrelated releases and exit hand matched. All 213 explicit interval checks passed. In a further B-flat exercise one of five settings changed. These checks give limited evidence of transfer.
* [Preset and join checks](../../local/instrument_practice/handoff/bd7d67e0fbf3/catalog.json) preserved 16 Leonarda and 16 Strozzi readings. Four joined passes still issue 399 verified contacts. The first three passes repeat the same reading. That behavior remains open on this practice pin.
* [Harpsichord](../../local/instrument_practice/handoff/bd7d67e0fbf3/harpsichord-forms.log), [organ](../../local/instrument_practice/handoff/bd7d67e0fbf3/organ-forms.log) and [bass viol](../../local/instrument_practice/handoff/bd7d67e0fbf3/viol-forms.log) each scheduled and reloaded 17 forms with 69 sections and 34 returns. The browser check on 8855 found 39 source links across the menu, exercised edit, undo and recovery of a take and checked layout at 16 widths.

## The played result

[Seven paired Play requests](../../local/instrument_practice/handoff/listen/urls-8855.md) include the actual worker request, full scheduled contacts, loaded samples and rates. The test rendered those sounds through the mounted keyboard's Web Audio room and compressor. The original and final clocks match and all requested seeds survived. On four identical schedules the stereo renders differed by at most one 16-bit sample step. The two trial builds produced identical contact lists. Their Florid full renders also show a small residual near 24.97 s, peaking at 14 sample steps with −109 dBFS RMS across the post-pedal part. That residual also occurs when the notes are identical.

The [stereo check](../../dev/practice/handoff_mix.py) uses a 25 ms hop. The F4 fundamental band in the mix rose by about 15.7 dB on Florid and 12.2 dB on Rich in the 150–550 ms after the fourth D. In B-flat major, D4 gained about 8.8 dB over the third bass. The third harmonic of B♭2 overlaps F4, so the three-way test below omits that exercise.

| Longest time F is 12 dB below D and A | Earlier | New |
| --- | ---: | ---: |
| Rich, fundamentals, 100 ms window | .025 s | .025 s |
| Rich, including selected overtones | .100 s | .100 s |
| Florid, fundamentals, 100 ms window | .075 s | .075 s |
| Florid, including selected overtones | .650 s | .100 s |

The Florid result with overtones also holds in 150 ms windows. The total time, including shorter stretches, falls from 1.175 to .525 s with the 100 ms window. The strongest evidence is a new F at the intended time and extra energy around that pitch in the actual mix. A listener may still hear the wrong chord elsewhere. This small trial leaves questions about quieter settings and other fingerings open. See the [recordings and hashes](../../local/instrument_practice/handoff/listen/manifest-8855.json) and [all measurements](../../local/instrument_practice/handoff/bd7d67e0fbf3/room.json).

## Replay

The R120 player is 4f134d4cd3f6. The [original browser control](http://127.0.0.1:8850/labs/continuonet/) is 150e45ecdf36, the [first matched-clock build](http://127.0.0.1:8853/labs/continuonet/) is a69eb74ee5e7 and the [final preview](http://127.0.0.1:8855/labs/continuonet/) is bd7d67e0fbf3. The baseline session identifier changes when another lane commits. The native test checks the digests of all 332 control resources, excluding the checkout metadata. All scheduled MIDI hashes for the seven playback checks match the corresponding native readings.

Use the recorded [practice setup](../../dev/practice/README.md). These commands run from the checkout. The first two rebuild local acoustic measurements from the installed bank. The test checks one reader with and without the new decision. The transfer panel mounts its own flags. The catalog tests include the constraints on the written Sonata and the air.

~~~sh
export CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2 CONTINUONET_ENTRANCE=2
export CONTINUONET_BOW_RHYTHM=1 CONTINUONET_SLUR=1 CONTINUONET_FIGURE=1
export CONTINUONET_INSIDE=1 CONTINUONET_SECOND=1 CONTINUONET_UNISSON=1 CONTINUONET_HANDOFF=1
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
.venv/bin/python -IB dev/practice/handoff_acoustics.py
.venv/bin/python -IB dev/practice/handoff_levels.py
.venv/bin/python -IB dev/practice/handoff_test.py
.venv/bin/python -IB dev/practice/handoff_catalog.py
.venv/bin/python -IB dev/practice/handoff_panel.py trial
for instrument in harpsichord organ viol
do
    .venv/bin/python -IB dev/practice/form_test.py --catalog --instrument "$instrument"
done
~~~

The browser recordings are pinned. Recheck their index and the band measurements without rerunning Chrome.

~~~sh
node dev/practice/handoff_browser.mjs 8855 bd7d67e0fbf3 --index
.venv/bin/python -IB dev/practice/handoff_mix.py
~~~

If the service is down, run `.venv/bin/python -IB dev/practice/preview.py --port 8855` after the exports above. No shared decoder, site file or saved take was changed.
