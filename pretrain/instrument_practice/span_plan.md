# Does a longer note invite a turn, or simply allow time to finish one?

~~~
I want the player to choose an optional step away and back on an exposed
upper note, while keeping a held key, a written change and an untouched
short note available. A step must fit before the next voice entry. As a
player I can know the bar, written value, an earlier pulse estimate and
the attacked pitch. I cannot know the actual release. Learn from the
presence and absence of written trills, turns and mordents, then from
observed top-key returns over a steady harmony. Challenge the result on
other players' recorded upper lines and report every recording group.
If extra clock time merely allows two gaps to fit, the estimated chance
of choosing to play should still increase with written length at fixed
time. I would listen for the first confirmed change in catalogue order
and whether it leaves a moving voice free to resolve.
~~~

Two other choices remain open. A grace approaching the main note can sound like delayed chord entry. The first matching key is a poor guide to that choice. The number of shakes can depend on the planned end and ornament type. A fast trill may generate more detector peaks without any change of intent. The current question concerns an isolated departure and return after the note has sounded.

## Fixed check before fitting

Use the pinned MR05 edition, training only on Concerts 5–10, and the earlier ACoRD performance observations 001–003. Hold out 004–005 as before. Use the old V14/V15 onset estimates as external tests, with **no** adaptation, calibration, playback, new audio or fetching. For Couperin, compare Stith's first seven preludes, Schröter on the fifth and De Luca on Concerts 1–4. Omit the fifth prelude's duplicate performance from overall averages, the combined two-part Musette recording with ambiguous boundaries, all records of the eighth prelude, Concerts 11–14 and Parnasse. These are independent groups for this fit only. Some sources were used or inspected elsewhere.

* Learn from fresh top-line single notes in voice 1 with an adjacent attack, clear tie status and no intervening upper attack within a minor third. A printed grace on its own is outside the target. Adapt on ACoRD single-figure spans after an upper attack in the first 120 ms. Use the highest pitch in the first 40 ms of that arrival. Keep negatives. A turn in this screen is the next two nearby attacks, one or two semitones away and back, 50–240 ms per gap with mean at most 185 ms, leaving at least 40 ms before the following anchor. A new upper contact in another voice can fool this screen. At inference use an earlier four-interval median pace, clipped to 0.25–2.6 s per quarter with 0.75 s as cold prior. No terminal duration in inputs.
* For acoustic checks reuse the existing monotone pitch aligner twice, requiring agreement within 15 ms under the stronger filter at both ends. Match the host and following written onset only. Use the existing peak prominence screen for intervening contacts. Discard intervals with implausible tempo outside 0.25–2.6 s per quarter or over a factor of 2.5 from the prior tempo. Count exclusions. Also report a fake-neighbor comparison at three or four semitones and whether detected returns cluster at written marks. Neither one validates a performance annotation.
* Test a separate execution probability for fitting two 125 ms average waiting times under an exponential model, times the fitted chance of choosing a turn. This is a hypothesis, without a hard cutoff or target-derived tempo. Use 32 damped Fisher steps, ridge .001 on pretraining and scratch, .002 for adaptation around pretrained weights, near-zero penalty on the intercept and equal source mass. Use seed 42017. Compare cross entropy against constant choice, context, notation only, elapsed only, joint logistic, clock exposure alone, scratch and shuffled training labels. Condition on pulse, compound grouping and title type where known. Test removing that context. Report decisions on a fixed grid of note lengths and clocks.
* The split model must predict an increase at fixed time and beat all rivals on each held ACoRD work and each primary recording group. Report cross-title reversals. If a source has fewer than five positive cases or the aggregate recorded return rate at marked attacks does not exceed the rate at plain ones, withhold a positive transfer conclusion. No threshold adjustment. Stop on failure and keep the study outside the player. Blind reviews in other lanes remain pending.
