# Can the last refrain recall the first?

The paired practice reader restored both earlier statements to the final A of the catalogue Rondeau. In 20 default harpsichord readings the first observation had no detectable effect on the final schedule. An optional trial let the player recall one specific gesture from that first appearance. **One of 20** performances changed. This is a narrow demonstration of causality, with no evidence of listener preference or a general solution to variation.

## Catalogue evidence

The [mounted catalogue check](reprise_catalog.mjs) ran in Node on the practice modules without a browser. All 39 default addresses recovered the correct piece and a labelled HTTPS link. Deleting a note defeated both the exact credit match and the repeat lookup. All 17 dance addresses also retained their plans and credits with two passes. The check covered both ends of each status range.

| Group | Entries | What is represented |
| --- | ---: | --- |
| Grounds and stock basses | 8 | Recurrent bass patterns with their own closing notes |
| Dances | 17 | Sixteen AABB and one ABACA, with 69 sections and 1,297 bass positions across one pass each |
| Airs and sonatas | 3 | Caccini, Strozzi and Leonarda, all using the Italian air setting |
| Chaconnes and passacailles | 8 | Repeating basses, including reductions from instrumental works |
| Toccatas | 3 | Two credited reductions and an original exercise |

The [local edition notes](SOURCES.md) describe the three attributed additions as reductions with editorial work. They do not establish composer-specific continuo behavior. Jacquet de La Guerre is a comparison for an original [French courante](courante.md), so she is not counted as another transcribed composer. Seven links are labelled **Model** and 32 **Source**. The [inventory](../../local/instrument_practice/reprise/credits.json) preserves the labels and destinations. This is a check of attribution and address handling. No link was fetched or print collated. One original gavotte in rondeau form cannot stand for every kind of rondeau.

## Matched observations

The existing [form control](form_test.py) removes the only prior A before the first return in a synthetic air. The new [test](reprise_test.py) asks a different question at the **second** return in the actual mounted gavotte. Each paired reading uses one full ABACA at the preset's normal 100 bpm, 2/2 and 0.5 intensity. The 20 seeds are 73880 through 73899.

For every final call the test keeps the seed, written pickup, complete immediately preceding C hand, pulse, history and A₂ observation. It replays the unchanged request, removes A₁ alone, then copies A₂ over A₁ with the number of observations held at two. It updates both mirrors of the edited observation and recomputes the continuation fingerprint. Removal changed the reported age from two to one. The replacement actually changed the observation in 18 of 20, with two identical pairs as controls.

None of the three arms altered any final MIDI digest, scheduled note, finger row, clock, bass time or entrance pause. This is a finding about this sample. The native sectional reader can consult older rolled figures. Neither prior A had a recorded roll in any of these 20. The compact summary also cannot say where an ornament fell. At seeds 73890 and 73895 the first A carried eight right-hand contacts on the last quarter before the downbeat while its whole-strain divided-span field was zero. [Baseline observations](../../local/instrument_practice/reprise/survey.json)

## Optional response

[The proposal](reprise.py) records one category per verified A pickup within the current form. It reads physical right-hand rows of the committed statement at 960 ticks per quarter. A compact attack has two or three presses entirely in the first third of the last pickup quarter. A divided attack has at least four presses with movement reaching the second third or later. Ambiguous combinations give no cue. These are editorial criteria, not a historical prescription or a trained classifier.

Suppose A₁ was compact, A₂ divided that same quarter and A₃ proposes to divide it again. The trial asks the existing reader for one plain choice on that quarter. It uses the same seed, incoming hand, clock and gesture choices. The request is made through the native light option before projecting a fresh hand. The old reading remains available for withdrawal. No contacts are spliced into the MIDI.

The check requires the same score, grips, pulse, bass hand, pause and resolved obligations. The preceding pickup quarter stays exact. On the first downbeat the same finger may adapt its attack or release of the same key by at most 30 ms. After the first half-bar all physical contacts must again be exact. The trial bypasses other forms, outer continuation or extra passes, other instruments, off, and explicit masks. It introduces no saved-history fields.

Six readings had the initial contrast. Two already returned plainly. Of the four remaining offers, three changed the later hand and were withdrawn at 73882, 73892 and 73894. At 73892 the unguarded rewrite would have reduced the final refrain from 50 notes to 34, including the loss of later motion. The delivered result in each declined case was the original reading.

At **73881** the issued right-hand attack counts on the last pickup quarter were 3, 9 and 6. The trial gave 3, 9 and 3. The final strain retained seed 105557, a 48 ms pause, the same bass, tempo, grip path and all later pitches and fingers. The largest timing change at the first downbeat was 14.78 ms. The final 31 notes were exact. The emitted count for this refrain fell from 46 to 43. Replacing only the A₁ pickup category by A₂'s restored the original result with the complete signed request, including both native observations, unchanged. Replacing the final call with the ordinary schedule recovered the original whole-form digest. The altered form passed the existing JavaScript scheduler and saved-take round trip. [Trial report](../../local/instrument_practice/reprise/trial.json)

## Reproduction and proposed integration

Use the [paired environment](../../pretrain/instrument_practice/BALANCE.md) through BALANCE and PAIRED with no later experiment flags. Run in separate processes from the checkout.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -IB dev/practice/reprise_test.py
.venv/bin/python -IB dev/practice/reprise_test.py --trial
~~~

The two runs pin R120 and the content digest of the paired resources excluding checkpoint metadata, `87fa40fc3c2efcc706b55182e6f33698279e3058cad8118235fd4f5e22c97147`. The baseline session began `cb08837e124b`. Later repository metadata changed the session identifier. The trial session field identifies the unmodified parent, and the separate bridge digest identifies the in-memory intervention.

The [optional installer](reprise_patch.py) can run after the pickup and last-resort adapters have prepared the practice bridge, before final hashing. It uses the same reader, including verification and native fallback. No preview or release was changed. Keep this local until there is evidence on more than one accepted case. The exercise informed the proposal, so the measured rate gives no estimate of generalization. The checks measure schedules and saved-take integrity, without audio or a listening judgment.
