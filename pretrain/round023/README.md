# One musician across the keyboard

**Research checkpoint 50e43788b5e3.** [The plan](PLAN.md) · [player](reader23.py) · [play locally](http://127.0.0.1:8769/labs/continuonet/) · [local setup](../../dev/README.md)

An instrument, an ornament practice or an empty upper staff used to decide which reader answered the local lab. Every score now enters the same function. The Python names `reader.chains`, `reader.continuo` and `reader.round023` are aliases. One set of weights, physical solver, cadence logic and verification serves both instruments, four practices, explicit directions and all degrees of ornament. A rejected seed stays rejected. A client can submit another seed. There is no dispatch to an older model.

The self-contained package loads in either Python or the site's existing Pyodide worker. It does not import UI code. Registered stops and permitted touches still depend on the instrument. The public production site, deployed model and reference player remain unchanged. The older [R022 experiments](../round022/README.md) have controlled comparisons that intentionally isolate a single choice at a time. They all run through the same guarded graph here.

## Play the landing

From inside the unpacked archive, with the repository Python environment and assertions enabled

~~~python
import reader
p = reader.round023("C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2", key="Cm", meter=4,
    seed=71102, bpm=76, timing="micro", instrument="harpsichord",
    school="continuo", florid=1, passes=1)
midi = reader.verified23(p)
trace = p["round023"]
~~~

[Major](http://127.0.0.1:8769/labs/continuonet/?seed=71102#k=Cm&m=4%2F4&n=1&q=76&i=harpsichord&r=mixed&e=1&t=micro&c=key&b=C3*2+F2%3A6*2+%7C+Ab2%3A763*2+G2%3A85n3*2) and [minor](http://127.0.0.1:8769/labs/continuonet/?seed=71102#k=Cm&m=4%2F4&n=1&q=76&i=harpsichord&r=mixed&e=1&t=micro&c=key&b=C3*2+F2%3A6*2+%7C+Ab2%3A763*2+G2%3A853*2) keep C minor as the home key. G stays down as the bass falls from A♭ to G. C arrives on the written B♮ or B♭. Movement on F leaves the C line free. Both examples matched their native MIDI hashes in the site worker. These observations concern the choice of voice. They do not justify automatically making half cadences more florid, or inferring an unwritten minor third.

A [phrase predictor](phrases/README.md) learned a separate estimate for interior arrivals. Seventeen of 26 proposals coincided with an editorial half-cadence mark. This missed the two-thirds requirement. Six of the nine misses came from keyboard transfer. It issues no automatic requests.

## Ornament and release

* A written light slot or explicit omission forbids a new decorative line, division or optional flourish. Ordinary chord placement and the resolution of prepared notes remain possible. This is enforced before physical projection and checked again on final contacts. The first trial played stray ornaments in 60 readings. The final one played none on 662 omitted slots.
* [Learned placement](practice/README.md) improved recall of observed upper movement from 50.4% to 55.3% on the reused held work. Keep the seeded lottery as the default. Use `distribution="ranked"` for the experiment. The [mask tests](ranking.json) preserved opportunity counts, nested levels and mandatory omissions on 2,560 checks. Thirty of 92 matched scores changed slots. All thirty changed the right hand, 25 changed the left and 28 changed the clock.
* [Freezing the last tempo map](controlled_initial.json) failed four of 46 identical-input controls. Physical repairs can revisit the whole performance. [Replaying each attempt's clock](matched.py) restored all 46. [The corrected comparison](controlled.json) retained 36 pairs with identical left contacts, earlier music, tempo, registration and structural voicing. Eight changed the prefix, one changed structure and one ended on a different clock. Thirty-four of the 36 changed a real ornament attack by key or onset. The first was an organ Romanesca.
* In the repeated A-minor practice score an earlier upper change led to a different later bass gesture. The first light F3 went from 1,217 ticks to 319 out of 1,440. It released 797 ms earlier. The second light F3 kept the same 1,430 ticks in both readings. [Re-solving just the first release](check_signal.py) on a common clock isolated 761 ms. In the [sampled output](signal.json) the longer version measured 12.75 dB stronger at 165.75 Hz. The stereo peak difference was below 1e−7 before the intervention. The organ ornament showed the same null before the change and a distinct rendered attack. Neither test establishes a listener preference.
* [Four completed bass releases](bass/README.md) improved duration prediction on two works but overestimated the short tail. Just one written position in training had the light F's duration. None matched its phase. The [emitted comparison](bass_replay.json) has 411 nonterminal bass pairs per instrument. Eight harpsichord events changed by at least a quarter of the interval, four with ornament omitted in both readings. Short releases rose from eight to thirteen. No organ event moved that far. These are repeated observations on deliberately changed masks. Only 199 pairs per instrument had a matching written duration, pulse and interval in training. The bass predictor and [quantization trials](precision/README.md) are offline diagnostics, excluded from the package.

## Acceptance and reproduction

[175 model requests](validation/RESULTS.md) all passed. Eight needed the next seed. [Four simultaneous clients](validation/reuse.json) reproduced the same results in one process, even after an interrupted proposal. [All 36 figure examples and nine hand/rest instructions](validation/PALETTE.md) passed on the first seed. The unchanged site bridge performs final silence, solo and octave edits after realization. The digest describes the underlying playing, so the tests check the edited note schedule separately. The [prior control replay](parity.json) matched all 26 archived R022 performances. These panels overlap.

Use the private R021 parent and local training inputs. The 276-member ZIP is standalone once built. The full suite also uses saved R022 request ledgers, the site checkout and an archived bridge. Omit `--saved` for just the fresh controls and modes. The model itself needs none of those ledgers.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=pretrain/round023
.venv/bin/python -B pretrain/round022/build.py
p=$(.venv/bin/python -B "$D/build.py")
.venv/bin/python -B "$D/check_model.py" "$p"
.venv/bin/python -IB "$D/validation/audit.py" "$p.zip" --saved --modes --jobs 3
.venv/bin/python -IB "$D/validation/reuse.py" "$p"
.venv/bin/python -IB "$D/validation/palette.py" "$p"
.venv/bin/python -IB "$D/check_rank.py" "$p"
.venv/bin/python -B "$D/practice/check.py" "$p"
.venv/bin/python -B "$D/controlled.py" "$p"
.venv/bin/python -B "$D/check_bass.py" "$p" --collect
.venv/bin/python -B "$D/check_bass.py" "$p"
.venv/bin/python -B "$D/check_signal.py" "$p"
# With the local checkpoint on 8769
node "$D/check_signal.mjs" 8769
~~~

Keep the [credits](../../player/SOURCES.md), [ACoRD license](../../player/ACoRD-LICENSE.txt) and all source notices. Model tests use authorized local material. The study includes no new listener votes and makes no release decision.
