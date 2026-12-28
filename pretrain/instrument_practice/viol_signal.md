# A bow that gets louder as it leaves

[Listen to the Siciliana pair](../../local/instrument_practice/adecad9a9889/Siciliana-release-pair.wav). The phrase starts again at 8.79 s. Listen for the short E3 after the two-note stop, especially at 3.10 and 11.89 s. The first version joins a slow attack to a considerably louder end of the same recording. The second reduces the level of that ending. The phrase and surrounding notes are identical in the two readings.

The eight contacts come from the [existing catalogue control](COURSE_FIDELITY.md), seed 71102, with the earlier R106 schedule frozen. The recording is Kristina Wolfe’s [Orchidea viola da gamba](https://www.orch-idea.org/datasets/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), prepared as described in the [bank notes](viol_bank.md). We replayed trimmed and tuned strokes with their own release, room, gain and compression. The pair contains the two WebAudio renders separated by 650 ms of silence. The 115 preview supplies the sound modules. This controlled replay does not measure any changes to 115's score or fingering decisions.

## Why the handoff matters

The sampler calibrates each loop by its sustained RMS. Some bow strokes spend hundreds of milliseconds getting there. The first 260 ms of the E3 on course 3 end well before the later, louder part of its source. The old playback switched to a recording of the ending at full calibrated gain. A good phase match cannot by itself stop that jump.

[The new release calculation](../../dev/practice/release.js) keeps the phase choice and the actual recorded decay. During the overlap it also measures the energy in the still-moving bow and the matching segment of the recorded ending. When the latter is too loud, multiply the ending by the smaller of one and 1.19 times their RMS ratio, subject to a floor of 0.25. This allows about 1.5 dB of natural rise in the matched segment and trims at most 12.04 dB. Recompute the crossfade compensation for the adjusted level at the same phase. No gain change is applied before the overlap, and a soft ending is never boosted. Those thresholds are engineering decisions in the local preview. No performance labels were fitted.

## Evidence

Compare the mean square of the last half of the crossfade with the mean square of the preceding unblended bow over a full crossfade width. The width is 55 ms or 38% of the scheduled note, whichever is shorter. We flag a rise above 4 dB as a diagnostic, including natural rises. The control for natural energy change continues the bow through the same interval without introducing the recorded release. Both measures include pitch and intensity changes inherent in the sampled note.

| Check | Contacts | Rises above 4 dB before | After | Continuing bow alone |
| --- | ---: | ---: | ---: | ---: |
| All 144 strokes individually, six durations | 864 | 211 | 23 | 16 |
| All 162 usable key, string, dynamic and bow-position choices, six durations | 972 | 229 | 27 | 19 |
| Frozen 16-dance catalogue | 1,620 | 82 | 2 | 0 |
| Of those, shorter than half a second | 597 | 68 | 1 | 0 |
| Of those, at least a second | 460 | 1 | 0 | 0 |

The catalogue covers only 53 distinct files. The sampler used 122 distinct files in the complete set of selectable positions. The individually forced strokes include alternatives the selector would ordinarily skip. The six durations were 125, 245, 500, 1,000, 4,000 and 9,000 ms. At 125 ms, 19 of 162 contacts still exceeded the threshold and 12 unblended attacks were themselves rising that fast. This experiment leaves their attacks alone. Very short bows can still speak late.

The [dry simulation](viol_signal.mjs) calls the actual sample selector and source scheduler using the locally decoded mono FLACs. It reconstructs the two scheduled WebAudio curves at 44.1 kHz, before the action of a later contact on the same string or the room. The [browser check](../../dev/practice/viol_release_test.mjs) renders all 162 selectable combinations at 245 ms through the two mounted voices. The maximum discrepancy between the simulation and browser rise was 0.016 dB. The browser found 74 rises over 4 dB before treatment and eight after. Two long sustains and two slurred controls had no difference above 1e−6 in the dry sample amplitudes.

In the chosen catalogue example, the browser found 6.844 dB of rise on the E3 before correction and 2.658 dB afterward. Continuing that bow without a release gives 1.888 dB of natural rise in the simulation. The same pitch and course held for nine seconds needed no correction. In the stereo phrase through the room and compressor, the RMS difference across 300 ms from the first changed overlap was −12.49 dB relative to the control in that interval. Neither this number nor the handoff count establishes listener preference.

## Reproduce

Use the existing [frozen schedule](course_fidelity.json) and both local recording banks. The control sample schedule is in the ignored file `local/instrument_practice/course-fidelity-71102.json`. The Node script reads it and the FLAC files locally. The optional browser check requires the 115 practice preview on the given port.

~~~sh
.venv/bin/python -IB pretrain/instrument_practice/viol_signal.py
node dev/practice/viol_release_test.mjs 8852
.venv/bin/python -IB pretrain/instrument_practice/viol_signal.py --session adecad9a9889
~~~

Replace the session prefix with the one printed for the current preview. The last command checks both module hashes, the note list digest, the WAV and all 162 matched observations. [Aggregate values](viol_signal.json) and [browser results](../../local/instrument_practice/adecad9a9889/viol-release.json) include the exact input digests.
