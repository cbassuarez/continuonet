# Continuo

A research player for figured bass. Give it a short sequence or a ground with repeats. It returns the realized notes, their attacks and releases, a tempo map and a possible fingering.

The project is in development. The reproducible reference here is the R008 study of two-note grips. The right hand can keep a complete harmony with just two keys above the bass, omit an implicit fifth or admit a third key. Some inputs can still raise `reader.NoReading`. The audible style of repeated material and the treatment of key releases remain open questions.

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

[Voice re-entry after two upper keys](pretrain/reentry/README.md) includes a separate inference path, fitted weights, training code, evaluations and tests. Use `reader.reentry` to try it. The reference entry point still plays the earlier readings.

[Key releases](pretrain/releases/README.md) includes extraction and fitting from the original ACoRD archive. The selected predictor failed the held check.

[Complete bars](pretrain/bars/README.md) and [answers in a second voice](pretrain/responses/README.md) share a separate experimental path. Use `reader.answers` for this player. Hearing the last two beats changed real answers, yet the full player lost too many scalar runs in its matched test.

[Holding a common note across a bass change](pretrain/carry/README.md) tests whether a previous choice to lift or carry affects another statement of the ground. Run the optional study with `reader.sustain`. Short detached notes and even groups of five increased on the second bank, so the reference stays unchanged.

## What runs here

- `reader.chains` selects sounding support using actual previous contacts. `reader.local` preserves the prior local reader, and `reader.realize` includes the additional lead and historical line model.
- The learned parameters in [the weights manifest](player/checkpoint.json) run without source datasets. `check_chains.py` and `check_reader.py` verify whole performance hashes, held tones and the earlier checkpoints.
- [Hand assumptions](player/FINGERING.md), [line evidence](player/PERIOD-LINES.md) and [ornament timing](player/TIMING15.md) describe the provenance and limits of the component models. A successful hand search is a computational check.
- This checkout is for MIDI inference. It omits the original recordings, scores, sample bank and local listening sessions. Older research scripts refer to the original training workspace and require the corresponding data to refit.

## Sources and terms

See [credits and modifications](player/SOURCES.md), [the score ledger](player/PERIOD-CREDITS.json), [ACoRD terms](player/ACoRD-LICENSE.txt) and [TAVERN terms](player/studies/repeats/tavern/LICENSE). The continuo adaptations retain the stated noncommercial share-alike conditions. Individual datasets and models keep their own notices. The separate TAVERN selector was trained on later piano variations and carries its own CC BY-SA 4.0 terms.
