# Keeping a bass viol stroke in motion

I want to hear one bow use the available motion in its own recording before I hear a section again. I will compare the fixed loop on practice bd7d67e0fbf3 to the original recorded body and to one extension where the note outlasts that body. I can know the selected stroke, the entry point, the duration the hand can play and its rate. I will preserve every contact, dynamic, string choice, bow change and tuning. I will leave the hand and the keyboard untouched.

I have three possible decisions. A longer recorded body can retain real changes of pressure, yet playing past the existing splice would join unrelated waveform phases. I will recover the exact source first. A single overlap can preserve the shape of a longer stroke, yet its join could throb or produce a new accent. I will measure the phase and amplitude at each join. Timing the next reversal differently might avoid the splice altogether, but would change the gesture under review. I defer that decision.

I use the verified installed ordinary and sul tasto recordings by Kristina Wolfe, one stroke at a time. No performance or user recording enters the calibration. I will scan a fixed grid of seams in the settled portion of each take. I compare against the installed loop, against a literal play-through when there is enough audio, and against returning through a fixed portion without matching phase. A failure to preserve short strokes, real attacks, releases or finger timing disqualifies the trial. Decline an extension that would repeat as much recorded material as the original loop or that lacks a stable join. No oscillator, synthetic vibrato, direction label or borrowed player.

Check the complete catalogue at seed 71102 and compare an exposed long Romanesca note, the opening of Leonarda and an original D2 exercise at 73400. Check through actual playback, saved contacts and a fully rendered room. A smaller repeated fraction alone cannot establish an improvement. Listen for a false accent, cycling bow noise and a change of color when the player lifts. Keep practice comparisons apart from the open blind reviews and reserve the original sampler.

## Listening

[Open Romanesca](<http://127.0.0.1:61483/labs/continuonet/?seed=71102#k=Gm&m=3%2F2&n=1&s=71102&b=Bb3*6+%7C+F3*6+%7C+G3*6+%7C+D3%3A%23*6+%7C+Bb3*6+%7C+F3*6+%7C+G3*4+D3%3A%23*2+%7C+G3%3An*6&i=viol&g=air&r=italian&q=100&c=italian&t=micro&e=0.5>) and listen from about 11 seconds to the change of bow. The old sample wrapped at 13.46 seconds. I hear a softer approach to the end of this stroke now. The [player addresses and saved takes](../../local/instrument_practice/sustain/listen/61483/urls.md) include the controls. Each excerpt plays the earlier 8855 recording first and the new one second at the same gain, with 600 ms of silence between. The last column compares the 400 ms before the 55 ms release blend. It includes the room.

| Excerpt | Second starts | Old cycle correlation, before → after | Late level change |
| --- | ---: | ---: | ---: |
| [Isabella Leonarda, Sonata duodecima](../../local/instrument_practice/sustain/listen/61483/leonarda-8855-then-61483.wav) | 6.009 s | .9998 → .5642 | −1.31 dB |
| [Romanesca](../../local/instrument_practice/sustain/listen/61483/romanesca-8855-then-61483.wav) | 6.366 s | .9999 → .6102 | −1.08 dB |
| [Four open Ds](../../local/instrument_practice/sustain/listen/61483/d2-8855-then-61483.wav) | 6.305 s | .9992 → .8707 | −0.39 dB |
| [Passamezzo antico](../../local/instrument_practice/sustain/listen/61483/passamezzo-8855-then-61483.wav) | 5.658 s | .9996 → .5859 | −3.28 dB |

The first three use Play and a reopened address. I used the [archived printed opening for Leonarda](../../dev/practice/leonarda_source.md), including its written changes over D. The user's five repeated unfigured Ds are a separate keyboard diagnostic. The open D2 exercise ended up as four whole notes at 62 with ornaments off. A first attempt with a following seventh failed to issue. Passamezzo is an offline comparison of two strokes from the native schedule. These are labelled diagnostic comparisons on the practice reader.

The new bow can still contain **one shorter repeat**. Measuring only the old period would miss it. In the [new period check](../../local/instrument_practice/sustain/listen/61483/extension.json), the room signals correlate at .99989 over the unblended part of a 440 ms extension in Leonarda and at .99976 for 641 ms in Romanesca. The short D2 extension recurs on three of the four strokes. I hear a smaller change on low D. A single extension can still be audible, particularly on repeated notes.

## Where the extra sound comes from

[Kristina Wolfe's Orchidea viola da gamba recordings](viol_bank.md) supply the entire sound. The [source archive](https://www.orch-idea.org/data/db/Orchidea_VdG_0.1.zip) credits Wolfe under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This experiment uses the installed isolated strokes, restores recorded waveform segments, extends a subset with a matched overlap and attenuates a brief high-frequency noise on one sample. No private recordings, performances or training labels enter it. The original recordings and banks are unchanged.

The installed loop replaces 105 ms of the original before the wrap. Playing straight through this edit produced a jump larger than every nearby first difference in 56 of 144 strokes. Yet the median ordinary recording had 600 ms left between the wrap and release. The [calibration](sustain.py) verifies the source and FLACs, locates the same trim, and recovers 160 ms around that edit from the original. It checks the whole interior against the source. The audio adds 2,032,172 bytes and the index adds 190,603 when the viol loads. Only 12 constructed buffers stay cached per instrument, plus those still playing.

The [sampler](../../dev/practice/sustain.js) uses each contact's entry into its assigned recording, tuning ratio and time to lift. If the original bow covers the note with a margin, use it. Otherwise use the shortest acceptable single extension within the settled bow. Its 100 ms join must reach .91 correlation and differ by at most 1.8 dB in each of five 20 ms windows. Calibration found 1,862 options in 143 recordings. Median correlation was .988 versus −.092 for the unaligned positions. Decline the option if repeated source time would increase, the bow has too little settled sound or there is no suitable join. Search the actual extended waveform for the release. A following change of finger hears this same result.

## Two runs of all 39 presets

| Requested seed | Contacts | Former loops | Restored without repeating | One extension | Original loop retained | Repeated recorded seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [71102](../../local/instrument_practice/sustain/inventory/README.md) | 2,279 | 43 | 28 | 14 | 1 | 25.427 → 6.549 |
| [71107](../../local/instrument_practice/sustain/inventory/seed-71107/README.md) | 2,156 | 49 | 28 | 21 | 0 | 33.561 → 9.415 |

This removes about 73% of repeated sample time across these contacts. The sum counts simultaneous courses separately. It covers the repeated part of the sound only. All ten complete traversals of the old loop before release disappear. One Sarabanda contact retained its shorter existing 225 ms repeat. The other 4,343 contacts never wrapped. The native reader retried Armide and Durezze on the first run and Armide on the second. The player also chose different tempos in 35 cases. This comparison holds each schedule fixed across samplers. It cannot isolate a seed effect between runs.

The original [join audits at 71102](../../local/instrument_practice/sustain/margin/quality-71102.json) and [71107](../../local/instrument_practice/sustain/margin/quality-71107.json) test the restored source at 44.1 kHz before local noise reduction. The 35 selected joins had correlation at least .968, with up to 4.87 cents and 0.80 dB between the endpoints. The largest 20 ms blend excursion beyond both source levels was below .008 dB. These comparisons concern the joins. A recorded G3 on the E string falls about 5.4 dB and brightens late in the stroke. This is especially clear in Passamezzo. The dip can recur on consecutive appearances, including 3.41 and 11.44 seconds in the 71107 Passamezzo moderno. I left the recorded dynamics alone. This remains a reason to listen critically.

## Corrections after playback

* The first trial on 60140 selected a different extension on one saved Gaillarde note. Rounding the two endpoints on the take's 5 ms grid changed 337 ms to 236 ms. The [scheduler](../../dev/practice/sustain_patch.py) now uses the relative saved span for this choice and a safety margin for the worst rounding. The actual onsets and releases retain full precision. A [clock test](../../dev/practice/sustain_clock.mjs) uses the mounted performance, keyboard, strings and address codec with a simulated audio device. All 4,435 sample and extension choices agree after a device clock shift and a save and reopen. Both 39-preset runs matched all the original native schedules and hand decisions.
* At 48 kHz the decoded restoration could be fractionally displaced at its edges. Two 12 ms cosine ramps in the identical margins reduced peak local second differences relative to nearby samples from 6.12 to .93 in the buffer and 3.32 to .95 in the dry render. This is the 60930 control. Six short strokes through the final player differed from 8855 by at most one 16-bit step in the rendered room.
* A faint tick in the longer D3 matched an [isolated burst in the source](../../local/instrument_practice/sustain/tick/README.md) at 3.238 seconds. The strongest high-band interval lasts about 9 ms. Its physical cause is unknown. On 61483 the [repair](../../dev/practice/sustain_soften.js) tapers the upper band above 4 kHz over 44 ms on that one file only. In the [stereo comparison](../../local/instrument_practice/sustain/tick/repair.json) the 4.8–12.5 kHz peak window fell by 11.54 dB in both pieces. The change below 3 kHz was under .004 dB in the 44 ms window. Only those two restored buffers changed among the 55 played contacts. I still hear the small taper before the next bow.
* [Real player and room checks](../../local/instrument_practice/sustain/listen/61483/comparison.json) covered 36 Leonarda, 15 Romanesca and four D2 contacts on Play, reopened takes and a 44.1 kHz stereo room render. Five old loops used the continuous recording, nine used one extension, and 41 bypassed the change. The [dry 48 kHz check](../../local/instrument_practice/sustain/rates/61483.json) used the same 55 contacts and independently checked decoded samples, release curves and joins. The browser clock advanced for long requests. These checks do not measure real-time device dropout or listener preference.
* The [harpsichord check](../../dev/practice/sustain_keys.py) reproduced the seven earlier readings, including 71111 at all five settings and two B-flat requests. It matched all 1,164 sample calls against the previous browser receipts, including pitch rate, gain and release timing. No new keyboard gesture was trained in this sound experiment.

The 17 expanded dance forms scheduled and reopened successfully on each of the harpsichord, organ and viol at 71102. Each instrument traversed 69 sections with 34 returns and 1,297 written bass events. The R120 practice reader and all preset sources remain as on 8855. There is no change to a numbered round, production code, model weights or saved format.

## Reproduce

Use the [practice setup](../../dev/practice/README.md) with both local recording banks and their isolated originals. Run from the repository root. The calibration reads the local archive and bank. The prior comparison on 8855 is bd7d67e0fbf3. The final session was e9af31f26f64bf97eaf7e4e8ac92e38037dacef15f3907fba872faaf4ddc684d on 61483. Session IDs include the checkout. The inventory checks the file digests apart from that metadata.

~~~sh
export CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2 CONTINUONET_ENTRANCE=2
export CONTINUONET_BOW_RHYTHM=1 CONTINUONET_SLUR=1 CONTINUONET_FIGURE=1
export CONTINUONET_INSIDE=1 CONTINUONET_SECOND=1 CONTINUONET_UNISSON=1 CONTINUONET_HANDOFF=1
export CONTINUONET_SUSTAIN=2
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
.venv/bin/python -IB pretrain/instrument_practice/sustain.py
.venv/bin/python -IB pretrain/instrument_practice/sustain.py --check
.venv/bin/python -IB dev/practice/sustain_margin.py
for seed in 71102 71107
do
    .venv/bin/python -IB dev/practice/sustain_inventory.py "$seed"
    node dev/practice/sustain_inventory.mjs "$seed"
    .venv/bin/python -IB dev/practice/sustain_inventory.py "$seed" --verify-trial
done
.venv/bin/python -IB dev/practice/sustain_test.py
.venv/bin/python -IB dev/practice/sustain_quality.py 71102
.venv/bin/python -IB dev/practice/sustain_quality.py 71107
for instrument in harpsichord organ viol
do
    .venv/bin/python -IB dev/practice/form_test.py --catalog --instrument "$instrument"
done
~~~

To restart the player use `.venv/bin/python -IB dev/practice/preview.py --port 61483` when free, or `--port 0` for an unused local port. Setting `CONTINUONET_SUSTAIN=1` reproduces the longer bow without the high-band correction. Zero disables both changes. The calibrated WAV SHA-256 is `1cfbc8a082c483a441f3e6037104bb78ea04fc1deb1242f4a9bae3c6efa36624`. The index SHA-256 is `7cca7574d03a0e57b37fb467055ca121ec8263e796e9b9685309b45c70885dd5`.

The following checks use existing local receipts and WAVs. The keyboard check reads the prior 8855 pedal captures. The noise checks compare 60930 and 61483. Browser capture uses [sustain_browser.mjs](../../dev/practice/sustain_browser.mjs) and [sustain_rate.mjs](../../dev/practice/sustain_rate.mjs) with the local port and session ID. Existing captures are preserved. The two analysis scripts below use those pinned recordings.

~~~sh
.venv/bin/python -IB dev/practice/sustain_keys.py
.venv/bin/python -IB dev/practice/sustain_room.py 61483
.venv/bin/python -IB dev/practice/sustain_tick.py
.venv/bin/python -IB dev/practice/sustain_repair.py
~~~

## Two separate clicks on the fifth course

The [bow transition study](viol_transition.md) exposed a discontinuity in a second recording. In the [Allemanda comparison](../../local/instrument_practice/viol_transitions/click/Allemanda-71107-pair.wav) it sounds twice, first at 1.942 and 4.217 seconds and then cleanly in the second half. The [decoder](../../dev/practice/allemanda_click.js) checks the recording's digest, format and waveform before blending two neighbouring cycles of the same stroke into a separate buffer. At 44.1 kHz only 78 frames change. Both clicks drop about 31 dB at 4.8–12.5 kHz and the surrounding 100 ms changes by under 0.05 dB. [Room measurements and saved replay](../../local/instrument_practice/viol_transitions/click/README.md) verify all 111 contacts. The recording and the existing D3 treatment stay intact. This is an opt-in repair on top of the bow rest study. The shared keyboard build carries neither recordings nor repairs.

At higher rates the same recorded FLAC and full 111-stroke sequence ran in Chrome's stereo offline context. The two transients fell by 31.09 and 31.13 dB at [48 kHz](../../local/instrument_practice/viol_transitions/click/48000/room.json), 30.35 and 30.35 dB at [88.2 kHz](../../local/instrument_practice/viol_transitions/click/88200/room.json), 29.98 and 30.05 dB at [96 kHz](../../local/instrument_practice/viol_transitions/click/96000/room.json). At most 0.055 dB changed over 100 ms. The changed buffers differ over 137, 253 and 275 frames respectively. The [rate audit](../../dev/practice/allemanda_rates.py) checks actual decoded samples, untouched prefix and suffix, and timing. Live calls and saved replay ran at 44.1 kHz. No high-rate playback hardware was tested.
