# R009 • Learning what happens after a two-key grip

The [inference code](../../player/return24.py) predicts a distribution over five events for a proposed pitch. It may stay absent, join a pair or a three-key group at the start, or join either later. A separate conditional model estimates which of the two preceding parts could have arrived there or whether it might be a different part. It does not observe performer intent. The [placement code](../../player/parts24.py) compares viable alternatives inside a single proposed hand and consults the physical keybed. Only accepted notes enter the next observation.

## Use or test the model

From the repository root, after installing [requirements](../../player/requirements.txt), use the following commands.

~~~sh
cd player
python check_reentry.py
~~~

In Python in the same directory, use the optional entry point with any supported short sequence or ground.

~~~python
import reader

p = reader.reentry(
    "6 6 6 6 6 6 7*1.5 53*0.5",
    bass="E3 F3 G3 A3 B3 C4 G2 C3",
    key="C", meter=4, seed=91266, bpm=74,
    rh_options={"school": "couperin"},
)
for i, v in enumerate(p["voicelines"]):
    if "choice24" in v:
        r = v["choice24"]
        print(i, r["target"], r["accepted"])
~~~

`reader.chains` remains the reference. `rh_options={"return24":"trace"}` scores alternatives without choosing any. `rh_options={"mobile24":True}` is an independent recovery for an exact pitch that changes its rank before a prepared fourth. The recovery preserves the actual promised pitch and was disabled in the 70-prompt study.

## Refit from prepared data

`fit9.py` is the study optimizer. A small `lab9.py` adapter verifies the [five exact inputs](inputs.json) and writes the fits to a separate directory. The prepared feature records and original performance and score files are excluded. Inference and tests do not require them. To reproduce the complete fit with the study copies, supply a directory containing those five files.

~~~sh
CONTINUO_REENTRY_DATA=/path/to/features python pretrain/reentry/fit9.py
cmp pretrain/reentry/fits/return24.json player/models/return24.json
~~~

`CONTINUO_REENTRY_RESULTS` overrides the destination. NumPy and platform math libraries can affect floating point formatting. The adapter refuses a changed input or a fit that would overwrite player weights.

The files are gzip-compressed JSON arrays. In each row `hist` contains up to five completed frames as defined in [open24.py](../../player/open24.py), with times relative to each bass duration. The target bass is `b`. Every row is a site and `labels` contains every eligible query at that site.

* `played-{train,dev}` uses the piece, performer, actual contacts, current and next written material. A label records MIDI key `m`, absence, early or late using `y` equal to 0, 1 or 2, the normalized arrival `at` and the simultaneous pitch `group`. One site has one vote across its available queries. Material from each player and work is balanced.
* `score-{train,dev}` carries work group and family. A label uses `m`, `phase`, the arriving keys `cur`, the part index `y` and `state`. Identified lower and upper continuations have indices 0 and 1. Index 2 requires an independently written part entering after a real rest. One edition cannot multiply its vote by contributing multiple candidate pitches. Family and work contributions are capped.
* `aux-train` contains supervised absence or presence pairs by edition. The written prior was compared on development data. No auxiliary prior was selected for deployed timing terms.

## Evidence

The [evaluation record](../../player/REENTRY-CHECKS.json) covers every matched prompt. The separate [credit ledger](../../player/REENTRY-CREDITS.json) gives editions, revisions, score credits and adaptations. The ACoRD-based and written models used log loss with regularization and a separate development split.

The selected model reduced player-balanced log loss from 0.834 to 0.743 on the fifth work with the performer also omitted. The 1,799 pitch queries represent 748 played positions at 92 distinct written sites. Absolute timing, source identity and human judgments were excluded from the predictor. Reversing earlier observations barely changed the result. The written assignment predictor improved average weighted accuracy, yet recognized just 164 of 294 independent returns. Nearest motion recognized 186. Long-range memory and reliable identification of returning voices are unresolved.

Across the 70 matched prompts, 33 changed right-hand attacks. Two of 87 proposals no longer had the predicted stable hand after corrections. Observation replay used the actual keys on all 2,438 figures. Assignment weighting alone changed one performance. The reference retained 584 scalar lines, 281 inner gestures and 22 long alternations. The optional model gave 582, 280 and 22. Both had 31 possible parallel landings under an inferred voice linkage and one isolated even five. The study remains optional.

See [credits and terms](../../player/SOURCES.md) and [ACoRD terms](../../player/ACoRD-LICENSE.txt). Fitting, aggregate evaluation and inference are research uses. The model has no human preference reward.
