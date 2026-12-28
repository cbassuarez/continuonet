# Where does an upper string return?

[Hear Strozzi's opening twice](../../local/instrument_practice/inside/strozzi/strozzi-short.wav). The revised take begins at 7 seconds. At 9.04 seconds, listen for B leaving the open E exposed. B comes back on the same bow at 9.38. [Open the same reduction in the player](http://127.0.0.1:8852/labs/continuonet/?seed=71102#k=Em&m=4%2F4&n=1&s=71102&b=E3*4+%7C+E3*4+%7C+E3*2+F%233%3A6*2+%7C+E3*2+D3%3A6*1+E3*1+%7C+D3%3A6*2+C3%3A7*2+%7C+C3%3A7-6*4+%7C+B2%3A%23*4+%7C+B2%3A6*1+A2*1+G2*2+%7C+G2*2+G3*2&i=viol&q=48&g=air&r=italian&e=0.75&c=italian&t=micro).

## Before fitting

I want the bass viol to keep its low course sounding and let the upper one leave and come back somewhere inside a long bow. I should hear the harmony thin and regain its weight. Preserve the lower contacts, earlier written resolutions, the bow changes and the next hand. Leave most little gestures alone. A new high tune, a displaced bass and another attack exactly at the end would all miss the point.

There are three decisions. How often to move might follow from the available bow alone. Which note to move might simply follow register. Where to touch the upper course again could follow half of the written value, or it could follow a metrical position that may fall elsewhere. Test that last decision here. A preliminary training inventory found few unambiguous long same-key returns, and the [earlier performed-key study](retouch_fit.md) found no qualifying long holds in one diagnostic work. A returning pitch on a keyboard cannot identify the bowing of a viol.

Use the locally pinned [DCMLab sources and split](pedal_data.py). Pretrain on the allowed clavecin titles. Fine-tune on Concerts 5–10. Hold Concerts 11–14 and Parnasse as five diagnostics. They have been used for other questions. An attack on the lowest staff that is never undercut defines a host. Require an initial upper pitch, no tie into the bass, one through eight quarters and an exact sixteenth grid within one written measure. Treat a new articulation of the bass before the end as a different problem. Count every fresh upper onset once even if it is a chord. Exclude hosts with an off-grid upper onset from this discrete choice. Tied continuations are not attacks. Include empty grid positions and entirely quiet spans as negative examples. Save aggregated counts and weights only.

At each interior sixteenth of the host predict a fresh upper entry from the written span and position. Fit separately from quiet examples and from the realized placement distribution by using one binary loss on every candidate then comparing the conditional scores within occupied spans. The narrower diagnostic asks whether the same predictions also locate an exact opening pitch striking again. Score per-window log loss for binary activity, and conditional log loss on the chosen positions, divided equally over attacks, hosts, titles and finally collections. Report a separate long-host slice at three quarters and above. The task measures a written onset, with no claim that the bass player personally struck it.

Compare a constant, a midpoint, relative subdivision alone, then the same with metrical pulse, half pulse, compound subdivision, downbeat and written grid position. Include scratch and pretraining alone. Shuffle phase by an independently sampled cyclic offset per host for a negative control. Use seed 71111 and 24 Newton steps, equal title mass and fixed ridge 0.01 on slopes toward zero or the pretrained values. Keep the metrical placement fit only if the adapted model beats both the relative and phase-shuffled fits on average and the relative fit in at least four diagnostic collections on occupied hosts. Require a lower conditional mean than relative alone for repeated pitches and for the long subset as well. No transfer of the binary rate. No further model selection on these diagnostics. Keep unsupported contexts or a failed fit out of inference.

For a passing fit compare actual offered and sounded positions on long doubles in the pinned practice player. Use the first playable seeded example in each of the 4/4 and 6/8 windows, plus a single-course and disabled reading. Keep existing contacts unless the new lift and return fit within a stroke, with sufficient time for both sounding courses and a useful gap. On a longer host the one-bar model can rank local opportunities only within the length it saw in training. Test the same nominal value at different tempos and similar elapsed durations with different written values. The timing of the release is a separate physical and listening decision.

## Fit and limits

[The fixed fit](fit_inside.py) used 203 eligible spans in seven clavecin titles and 1,564 in 39 adaptation titles. The initial full Newton step could overshoot. Step halving until the penalized objective stops increasing restored convergence. A separate BFGS fit and independent extraction reproduced all counts, the seven sets of coefficients within 7.6 × 10⁻⁹ and reported losses within 1.2 × 10⁻⁹. The original split, budget and comparison criteria stayed fixed.

[The diagnostic split](inside_fit.json) has 749 spans across 26 titles. On the 410 occupied spans, the conditional loss was 1.080 with meter, 1.114 with relative position only and 1.116 with shuffled phase. Meter won in four of five collections. The 112 spans with a returning pitch gave 1.229 against 1.293. On 26 long spans in three collections it gave 2.067 against 2.436. Only 17 long spans had an exact return.

The fit passed the placement check. [The export](inside_weights.json) includes counts by exact meter, starting sixteenth and length in the adaptation material. The first and second half of 4/4 have 57 and 14 examples. The two dotted beats of 6/8 have 18 and 7. An entire 6/8 bar and an interior downbeat lack support. When comparing possible returns, normalize the sigmoid probabilities among the eligible positions of one supported window. A softmax of logits would change the tested ranking probabilities. The local preview uses this fit only to place an already permitted upper-course return. Neither the frequency of a viol lift nor its physical suitability follows from this evidence.

## From two courses to one and back

A bow can leave the upper course of a double stop while the lower one keeps sounding. The [trial](inside_return.py) splits an existing upper contact before the string player commits the gesture. The finger stays at its fret. An open upper string can ring into the gap. Both courses have to be in contact for at least 200 ms on each side of the gap, on one stroke and without a change of direction. The harmonic proposal must still have that pitch class when the bow returns, with at least 30 ms left. The model does not estimate actual bow angle, individual string deflection or player comfort.

The first fifth of the host allows the double stop to speak. A delayed entrance gets the same protection from the actual onset. The last quarter note remains available to the existing division and exit. The interval off the string follows one sixteenth, limited to 205–360 ms. An earlier attempt excluded a sixteenth longer than 480 ms, so a slower performance could lose **all** its opportunities. Separating the time off the string from the score position of the return corrected that failure. A numerical tolerance also protects contact and eligibility checks across a clock reset.

The player uses only complete local windows with a matching meter, phase, length and at least one observed returning pitch. It chooses one feasible window and samples the normalized sigmoid scores inside it. It can add at most one contact per host. It leaves single courses, echoes, strain endings, multipart figures, explicit masks and unsupported meters alone. The fit has no 3/2 examples. Its occasional use on a double stop does not establish that a similar treatment belongs on an unfigured keyboard pedal.

### Rate and timing are separate questions

The **offer rate** is a hand-set hypothesis. It begins at three quarters and 2.4 seconds, with independent ramps reaching full weight at six quarters and five seconds. It scales with the playing amount. The sicilienne retains a tentative quarter-rate prior. Nothing here establishes a historical rate or regional exception.

[Matched tests](../../dev/practice/inside_timing.py) held a double stop and complete harmonic support constant over the same 512 draws at each level. Counts are accepted interior returns, with all physical checks active.

| Written quarters | Seconds | Sparse | Moderate | Rich | Florid |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 4 | 0 | 0 | 0 | 0 |
| 4 | 2 | 0 | 0 | 0 | 0 |
| 4 | 4 | 66 | 131 | 199 | 273 |
| 4 | 8 | 83 | 165 | 263 | 326 |
| 8 | 4 | 100 | 199 | 300 | 400 |
| 8 | 8 | 125 | 263 | 374 | 512 |

The [full reader](../../local/instrument_practice/inside/timing-9af505def9f2.json) picked a double stop in just three of the sixteen seeds in each duration test. With four quarters at 120, 60 and 30 BPM it made 0, 2 and 2 new returns. With eight quarters at 120 and 60 BPM it made 3 and 3. In 6/8, three quarters at 128, 64 and 32 BPM gave 0, 0 and 1. Six quarters at 128 and 64 BPM gave 2 and 3. This is much weaker evidence for duration effects in normal use than the fixed-shape test. At high amounts the current opening frequently has only one course available.

For **where to return**, the [230 comparisons](../../local/instrument_practice/inside/catalog/report.json) changed 21 readings. Only 17 offered the timing model a choice of multiple positions. Holding every earlier decision fixed, relative position alone gave a different performance in two of the 230, both the same 6/8 exercise at 0.75 and 1. Its E returned at 1.951 seconds against 1.734 with meter. Shuffling phase changed the same two readings. Uniform positions changed three, and matched the metrical result on the showcased 6/8 take. The audible before and after recordings compare allowing a return to leaving the bow alone. They do not demonstrate a listener preference for the metrical fit.

### What reached the player

* [Strozzi, Lagrime mie](../../dev/practice/SOURCES.md) uses the reduction from the Venice print of 1659, page 76. [Previous](../../local/instrument_practice/inside/strozzi/8854/strozzi.wav) and [revised](../../local/instrument_practice/inside/strozzi/8852/strozzi.wav) both last 47.28 seconds including the room. B3 on the second course, second fret, leaves at 2.042 seconds and returns at 2.382. E3 on the open third course continues. The first bow reverses at 2.705 seconds. The earlier division on the next stroke stays intact. The 36 original contacts become 37.
* The first playable seed at full intensity was 96136 in both meters. The trial starts at 14.80 seconds in [4/4](../../local/instrument_practice/inside/first/8852/whole-pair.wav) and 11.34 seconds in [6/8](../../local/instrument_practice/inside/first/8852/compound-pair.wav). Both already had a later lift and return. The new E3 returns 2.088 and 1.544 seconds into the respective takes, with the original returns still at 6.960 and 4.853.
* The first two clean double-stop examples at full intensity use seed 96144. In [4/4](../../local/instrument_practice/inside/whole-short.wav) the trial begins at 5 seconds. In [6/8](../../local/instrument_practice/inside/compound-short.wav) it begins at 4 seconds. Both use open C3 and E3. E re-enters at 2.279 and 1.734 seconds into the trial respectively. The [full 4/4 pair](../../local/instrument_practice/inside/8852/whole-pair.wav) and [full 6/8 pair](../../local/instrument_practice/inside/8852/compound-pair.wav) include the approach to G and the return to C. The excerpts share the original gain and fade only their last 120 ms.
* [The browser check](../../dev/practice/inside_browser.mjs) verified the ordinary Play action, each selected lossless sample, and saved playback to the take format's 5 ms precision. After the first live calls, it advanced only the lookahead clock. The renders used the full original schedules in the Web Audio sampler and room. The [balance diagnostic](../../local/instrument_practice/inside/balance.py) estimates E relative to C from separate partials of each in the stereo files. In the final 60 ms off the string E dropped by roughly 5.6 and 6.2 dB relative to the controls. Some open E remained audible. The recordings are adapted from the [credited Kristina Wolfe bank](../../dev/practice/README.md#recorded-sound).
* [The catalogue audit](../../dev/practice/inside_catalog.py) verified 23 extra upper contacts across 230 paired readings. Every earlier division, lower contact, physical hand, stroke and repeat order survived. Five of 39 catalogue takes changed, including Strozzi and Leonarda. None of the 17 additional dance-form readings changed. A separate ABACA exercise demonstrated an accepted re-entry on a later refrain. Twelve protected controls were unchanged. The [stream check](../../dev/practice/inside_stream.py) verified identical continuation records across twelve issued stages in four chains, including six with a new contact.
* [Physical probes](../../dev/practice/inside_physics.py) accepted 512 of 768 controlled combinations. All 48 negative cases and 26 boundary checks passed. [The harmony audit](../../dev/practice/bow_harmony_test.py) covered another 17 forms and 32 long exercises, including 30 double-stop reversals, without an unsupported moving third. The five [archived harpsichord readings](OUTLINE.md) also retained their exact notes, tempo clocks and MIDI hashes.

## Local reproduction

Use the [practice setup](../../dev/practice/README.md) with the verified viol bank. The R120 pin is 4f134d4cd3f6. The earlier live control on 8854 is 26f33c979868. The flag-off rebuild 81a641cb9cb1 matched all 228 previous cases before the two additional repeat exercises. The trial on 8852 is 9af505def9f2. Session names can change with checkout metadata. The timing fit and exported support are already present.

~~~sh
export CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2 CONTINUONET_BOW_RHYTHM=1 CONTINUONET_SLUR=1
export CONTINUONET_ENTRANCE=2 CONTINUONET_FIGURE=1 CONTINUONET_INSIDE=1
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -IB dev/practice/interior_contact_test.py
.venv/bin/python -IB dev/practice/inside_physics.py
.venv/bin/python -IB dev/practice/inside_catalog.py plain
.venv/bin/python -IB dev/practice/inside_catalog.py trial
.venv/bin/python -IB dev/practice/inside_catalog.py check
.venv/bin/python -IB dev/practice/inside_timing.py --verify
.venv/bin/python -IB dev/practice/inside_stream.py
.venv/bin/python -IB dev/practice/bow_harmony_test.py
.venv/bin/python -IB dev/practice/preview.py --port 8852
~~~

The browser test uses the earlier 8854 server as control. For a new control, use the same exports with CONTINUONET_INSIDE=0 and serve 8854. Supply the actual pins. The script requires fresh output paths and will not overwrite earlier recordings.

~~~sh
node dev/practice/inside_browser.mjs 8854 26f33c979868
node dev/practice/inside_browser.mjs 8852 9af505def9f2
node dev/practice/inside_browser.mjs 8854 26f33c979868 strozzi
node dev/practice/inside_browser.mjs 8852 9af505def9f2 strozzi
node dev/practice/inside_browser.mjs 8854 26f33c979868 first
node dev/practice/inside_browser.mjs 8852 9af505def9f2 first
.venv/bin/python -IB dev/practice/inside_listen.py
~~~
