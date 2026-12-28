# ContinuoNet studies

[Back to ContinuoNet](README.md) · [Play a ground in Python](#play-a-ground) · [Sources and terms](#sources-and-terms)

These notes follow the research in reverse chronological order through R173. They preserve the original listening instructions. Addresses on `127.0.0.1` refer to local servers from those sessions, and files under `local/` require the corresponding research archive. The [reference example](#play-a-ground) runs with the files in this repository.

## R173 keyboard pre-release

The [R173 pre-release](pretrain/round173/README.md) packages [R172](pretrain/round172/PLAN.md) for keyboard and browser playback. The same Python reader drives the harpsichord and organ. The lab adds [39 credited choices](dev/practice/PORTABLE.md), written repeats, pickups and saved performances. Some inputs still raise `reader.NoReading`.

* [Reproduce the release](release/README.md) or open the local review player (`http://127.0.0.1:8862/labs/continuonet/`) while it is running.
* [Mark a performance locally](dev/training/README.md). Measure, transition and ending judgments stay separate and private.
* [Read the ablation](pretrain/release_reward/README.md), [post-training results](pretrain/posttraining/R165-HANDOFF.md), [precision comparison](pretrain/release_precision/DECISION.md) and [speed checks](pretrain/release_speed/README.md).

## Earlier studies

* Hear the pickup return in phase (`http://127.0.0.1:8832/listen/source-r115-eighth`). [R115](pretrain/round115/README.md) checks a pulse split across a repeat.
* Follow a line through six bass notes (`http://127.0.0.1:8831/listen/source-r114-moving`) or hear it give way in E minor (`local/round114/continuonet-r114-cadence-full.wav`). [R112](pretrain/round112/README.md) tests recent activity and [R114](pretrain/round114/README.md) checks both hands.
* Hear full-section arpeggiando (`local/round107/continuonet-r107-folia.wav`), [compare two returns after 16 identical chords](pretrain/round106/README.md) and [listen for the bass hand](pretrain/round104/README.md). [R110](pretrain/round110/README.md) brings the compact recurrent pulse model into measured divisions.


* Compare the D minor opening (`local/round095/continuonet-r095-opening.wav`) and play the new reading (`http://127.0.0.1:8825/listen/source-r095-hold-major`). The F in G–F–G gives the rolled B♭ time to sound. [R095](pretrain/round095/README.md) checks the bass pulse and [R096](pretrain/round096/README.md) checks releases.

* Listen to the D minor comparison (`local/round089/continuonet-r089-hold-major.wav`) or play the second reading (`http://127.0.0.1:8823/listen/source-r089-hold-major`). The right hand carries D over the bar and strikes it again before the A major chord. [R090](pretrain/round090/README.md) checks the same hand in four other keys.
* Compare V and v in C minor (`http://127.0.0.1:8823/listen/source-r089-trill-minor`) using the major arrival (`http://127.0.0.1:8823/listen/source-r089-trill-major`) on the same bass. [R075](pretrain/round075/README.md) covers memory and [R076](pretrain/round076/README.md) covers the score evidence.

* Hear the hand brush up, fall and return (`local/round069/continuonet-r069-up.wav`) or follow a brush across the barline (`http://127.0.0.1:8818/listen/source-r069-neighbor`). [R069](pretrain/round069/README.md) also brings the seventh in before the bass releases.
* Hear a turn beneath the held G (`local/round068/continuonet-r068-major.wav`) or play the complete example (`http://127.0.0.1:8817/listen/source-r068-major`). [Endings over a held key](pretrain/round068/README.md).
* Hear the closing shake on organ (`local/round067/continuonet-r067-flourish.wav`) or play the two-stage finish on harpsichord (`http://127.0.0.1:8816/listen/source-r067-major`). [Endings and the bass](pretrain/round067/README.md).
* Hear a rising roll build into a chord (`local/round066/continuonet-r066-accrue.wav`) or play the complete passage (`http://127.0.0.1:8815/listen/source-r066-ring`). [Contact study](pretrain/round066/release/README.md).
* Hear three keys enter together (`local/round065/continuonet-r065-block-entry.wav`) or follow the returning pairs (`http://127.0.0.1:8814/listen/source-r065-brush`). [Group size study](pretrain/round065/size/README.md).
* Hear the hand change direction (`local/round064/continuonet-r064-binding-path.wav`) or compare two and eight previous movements (`local/round064/continuonet-r064-repeat-memory.wav`). Play the full repeat (`http://127.0.0.1:8813/listen/source-r064-repeat`) · [Movement study](pretrain/round064/line/README.md).
* Compare the same 47 strokes at two different levels of timing variation (`local/round063/continuonet-through-time.wav`) or follow the right hand (`http://127.0.0.1:8811/listen/source-r063-through`). [Pace study](pretrain/round063/pace/README.md).
* Play three successive dyads (`http://127.0.0.1:8810/listen/source-r062-together`) or follow the upper hand over three bass notes (`http://127.0.0.1:8810/listen/source-r062-through`). Hear the changing grip (`local/round062/continuonet-together-group.wav`) · [Grouping study](pretrain/round062/written/README.md).

* Hear the return under a held top note (`local/round061/continuonet-held.wav`) or play it with the score (`http://127.0.0.1:8809/listen/return-r061-held`). Compare bass releases (`local/round061/continuonet-bass.wav`) and G major with G minor over G (`local/round061/continuonet-thirds.wav`). [What the recordings support](pretrain/round061/sound/README.md).
* Play the full wave with alternating strokes (`http://127.0.0.1:8808/listen/return-r060-wave`) or hear the automatic arpeggiando (`local/round060/continuonet-wave.wav`). [Recording references and timestamps](pretrain/round060/recordings/README.md) · [Compare range and timing memory](pretrain/round060/README.md).
* Play the free-running arpeggio (`http://127.0.0.1:8807/listen/source-r059-wave`) or compare the wave (`local/round059/continuonet-wave-comparison.wav`), a trill (`local/round059/continuonet-opening-comparison.wav`) and the final chord (`local/round059/continuonet-ending-comparison.wav`) before and after R059. [Timing and listening guide](pretrain/round059/README.md).
* Previous checkpoint · Hear the wave, alternating brushes and closing flourish (`local/round058/continuonet-wave.wav`) or play the automatic reading (`http://127.0.0.1:8806/listen/source-r058-wave`). [Listening guide](pretrain/round058/README.md) · [Second-generation assessment](pretrain/round058/STATUS.md).
* [Why the extra pulse choices stayed experimental](pretrain/round057/README.md) and [what the recordings say about repeated sweeps](pretrain/round057/brush/README.md).
* Hear the same ground in 3/4 and 6/8 (`local/round056/continuonet-meter.wav`) and isolate the new forecast in 6/8 (`local/round056/continuonet-compound.wav`). [The pulse study](pretrain/round056/README.md) separates correct grouping from audible emphasis. [Previous player](pretrain/round055/README.md).
* [Hear the inner voice cross the bar, then add the other parts](pretrain/round055/LISTEN.md). Compare five actual endings (`local/round055/continuonet-endings.wav`) and [see how recorded endings informed the player](pretrain/round054/close/README.md).
* Follow one automatic performance (`http://127.0.0.1:8804/listen/return-r054-auto-54349`) or compare the four rolling patterns (`local/round055/continuonet-rolling.wav`). [Read the hand and cadence tests](pretrain/round055/trials/README.md).
* [Hear the major and minor arrivals](pretrain/round053/README.md#listen) and [see what the extra request actually changed](pretrain/round053/answer/README.md). The [archive inventory](pretrain/round053/scale/README.md) separates fitted parameters, training evidence and keyboard samples.
* [Compare three ordinary rolls](pretrain/round052/README.md#listen). The middle and top keys can move independently in time. [Fresh held-out lines](pretrain/round052/transfer/README.md) show how seldom the change applies.
* [Listen to a performed roll change the order of notes nine or ten bass entries later](pretrain/round053/voices/README.md). [Full-statement recognition](pretrain/round051/README.md) and [earlier cue interventions](pretrain/round051/performed/README.md) answer different questions.

* [Compare two dance decisions](pretrain/round050/README.md#listen) at the same tempo. The reader now receives the dance name. [The broader test](pretrain/round050/contrast/README.md) found little audible separation.
* [Compare six rises](pretrain/round049/README.md#listen). The [timing study](pretrain/round048/roll/README.md) measures the two gaps independently. The [fresh exercises](pretrain/round049/transfer/README.md) show where both timings fit.
* [Hear seven upper gestures](pretrain/round048/README.md#listen), including a held spread, crushed note, passing step, hand redistribution and alternating sweeps. [The contact audit](pretrain/round048/contact/README.md) checks every other finger.
* [Compare four bass turns](pretrain/round047/README.md#listen) and listen for the following bass. The [new requests](pretrain/round047/transfer/README.md) check what happens to the other voices. The [timing model](pretrain/round047/predict/README.md) estimates how much sound remains.
* [Hear the preparation change](pretrain/round046/README.md#listen) before a major or minor arrival. The [targeted test](pretrain/round046/challenge/README.md) includes both successful repairs and a refusal.
* [Hear a turn above a held note](pretrain/round045/README.md#listen). The [hand model](pretrain/round045/learn/README.md) learns to assign three fingers around existing contacts. See the [precision](pretrain/round045/precision/README.md) and [scaling](pretrain/round045/scale/README.md) experiments.
* [Compare the endings](pretrain/round044/README.md#listen) on harpsichord and organ. Follow the change from the half cadence into the tonic. The [contact measurements](pretrain/round044/support/EXPOSURE.md) distinguish a sounding harmony from a single finger holding on.
* [Hear the seventh stay through the bass change](pretrain/round043/README.md#listen). The [first test on new lines](pretrain/round043/transfer/README.md) found six earlier motions lost in the process.
* [Compare returns eight and sixteen bass positions later](pretrain/round042/README.md#listen). These examples were rare. [The independent returns](pretrain/round042/transfer/README.md) kept the same pitches.
* [Compare five plain and ornamented arrivals](pretrain/round041/README.md#listen), including both qualities of G over a G bass in C minor. See [what the predictor heard](pretrain/round041/guard/README.md) and [how often the hand could keep the gesture](pretrain/round040/transfer/README.md).
* [Hear a held thumb through the bass change](pretrain/round039/README.md#listen). The [unseen bass lines](pretrain/round039/transfer/README.md) show both the gain in correct joins and the loss of activity later in the phrase.
* [Hear D–E♭–D in an inner voice or at the top](pretrain/round038/README.md#listen) over the G major and G minor arrivals in C minor. [Compare the learned and simple finger choices](pretrain/round038/transfer/README.md).
* [Listen to one arrival played plainly, with an isolated turn and with a longer line](pretrain/round037/README.md#listen). The listening server (`http://127.0.0.1:8786/labs/continuonet/`) uses the same R036 model.
* [Hear the third arrive earlier](pretrain/round036/README.md#listen) and [compare eight fresh bass lines](pretrain/round035/transfer/README.md).
* [Listen to two recovered endings and the dance pairs](pretrain/round034/README.md#listen). The [dance study](pretrain/round033/README.md) measures when a second upper key enters.
* [Follow a left-hand ornament into the next phrase](pretrain/round031/README.md#listen) or [hear how a stroke can change an ornament eight or sixteen events later](pretrain/round030/README.md#listen).
* [Compare major and minor half cadences](pretrain/round028/README.md#listen) and [inspect the remaining interrupted sevenths](pretrain/round036/controls/README.md).

## Play a ground

Use Python 3.14 and NumPy 2.4.2. Run the player from its own directory so it can find the weights.

~~~sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r player/requirements.txt
cd player
python check_chains.py
python check_reader.py
python check_reentry.py
python check_answers.py
python check_sustain.py
~~~

~~~python
from pathlib import Path
import assess10
import reader

piece = reader.chains(
    "A2*3 | C3*1.5 B2:6*1.5 | F3*3 | D3*1.5 F3:6*1.5 | E3:54-5#3*3",
    key="Am", meter=3, instrument="harpsichord", passes=6,
    finish="A2:53*3", bpm=95, seed=71102,
    rh_options={"school": "couperin"},
)
Path("ground.mid").write_bytes(assess10.encode(piece))

short = reader.chains(
    "6 6 6 6 6 53", bass="G3 F3 E3 D3 C3 G2",
    key="G", seed=419, bpm=70,
)
Path("sixths.mid").write_bytes(assess10.encode(short))
~~~

A colon attaches a figure to the bass, an asterisk sets duration in quarters, and a hyphen connects figures over the same bass. The player also accepts a separate bass string. Use `instrument="organ"` for the organ treatment. The project uses A4 at 415 Hz and quarter-comma meantone. To hear that tuning with a compatible external instrument, load the [Scala scale](player/instrument/meantone415.scl) and [keyboard mapping](player/instrument/meantone415.kbm). Standard MIDI key numbers alone leave tuning to the instrument.

## Optional studies

[The local lab](dev/README.md) runs the site interface with a fixed player. [R022](pretrain/round022/README.md) combines the experimental cadence, hand movement, meter and arpeggiation studies in a separate native checkpoint. Building that checkpoint requires the private R021 trial.

[Voice re-entry after two upper keys](pretrain/reentry/README.md) includes a separate inference path, fitted weights, training code, evaluations and tests. Use `reader.reentry` to try it. The reference entry point still plays the earlier readings.

[Key releases](pretrain/releases/README.md) includes extraction and fitting from the original ACoRD archive. The selected predictor failed the held check.

[Complete bars](pretrain/bars/README.md) and [answers in a second voice](pretrain/responses/README.md) share a separate experimental path. Use `reader.answers` for this player. Hearing the last two beats changed real answers, yet the full player lost too many scalar runs in its matched test.

[Holding a common note across a bass change](pretrain/carry/README.md) tests whether a previous choice to lift or carry affects another statement of the ground. Run the optional study with `reader.sustain`. Short detached notes and even groups of five increased on the second bank, so the reference stays unchanged.

## What runs in the reference

- `reader.chains` selects sounding support using actual previous contacts. `reader.local` preserves the prior local reader, and `reader.realize` includes the additional lead and historical line model.
- The learned parameters in [the weights manifest](player/checkpoint.json) run without source datasets. `check_chains.py` and `check_reader.py` verify whole performance hashes, held tones and the earlier checkpoints.
- [Hand assumptions](player/FINGERING.md), [line evidence](player/PERIOD-LINES.md) and [ornament timing](player/TIMING15.md) describe the provenance and limits of the component models. A successful hand search is a computational check.
- This checkout is for MIDI inference. It omits the original recordings, scores, sample bank and local listening sessions. Older research scripts refer to the original training workspace and require the corresponding data to refit.

## Sources and terms

See [credits and modifications](player/SOURCES.md), [the score ledger](player/PERIOD-CREDITS.json), [ACoRD terms](player/ACoRD-LICENSE.txt) and [TAVERN terms](player/studies/repeats/tavern/LICENSE). The continuo adaptations retain the stated noncommercial share-alike conditions. Individual datasets and models keep their own notices. The separate TAVERN selector was trained on later piano variations and carries its own CC BY-SA 4.0 terms.
