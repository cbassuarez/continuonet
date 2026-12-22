# R010 · Key releases inside a moving line

This study asks when a right-hand key should lift relative to the next sounded step. A predicted gap is a signed time. Negative values mean overlap. There are seven outcomes bounded by −65, −15, 0, 15, 45 and 90 ms. The learned model failed its independent check. No reference player imports this directory.

## Reproduce the fit

Use the repository's Python 3.14 environment with NumPy 2.4.2 and the unmodified [ACoRD archive](https://hdl.handle.net/11234/1-5963). Its [credits and hash](../../player/SOURCES.md) and [CC BY-NC-SA 4.0 terms](../../player/ACoRD-LICENSE.txt) apply. New work here includes the alignment, extraction of steps and gap classes, supervised fits and ablations.

From this directory, replace the first argument with the path to the original archive.

~~~sh
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -EB extract.py /path/to/acord.zip
python -EB fit10.py fit
python -EB fit10.py test
~~~

Extraction runs the same alignment code in a temporary directory. It writes private data to `data/`, the study writes to `results/`. Set `CONTINUO_RELEASE_DATA` and `CONTINUO_RELEASE_RESULTS` to change these paths. The [manifest](inputs.json) checks input files, the frozen fit and its controls. These are exact checks from the original Python environment. Different numeric libraries and compression implementations can change file hashes.

The study uses plays of pieces 1–3 to fit (105 performances), 4 to choose the representation (35) and 5 to assess it (35). Group near-simultaneous attacks, then use stepwise motion to avoid equating a rolled chord with a single voice. Detect the connections independently of the lengths of the keys. These are inferred connections, with occasional ambiguity. The 1,183 fitting links include 526 inside a figure. The held piece contributes 444 internal links. Only five of the seven musicians had these internal links in the test, including one with just four.

## Held results

| Features | Mean ranked probability loss by performer |
|---|---:|
| Constant | 0.188532 |
| Inter-onset interval and boundary | 0.156673 |
| Local movement | 0.146810 |
| Local movement and history, chosen on development | 0.157789 |
| Shuffled labels for the selected representation | 0.152987 |

The local alternative happened to score best here. Choosing again on this test would overstate its reliability. In four of five leave-one-player-out comparisons the chosen fit beat the interval model. The mean loss difference went the other way (+0.006397).

[The independent release rule](release25.py) is retained as a record of the mechanical comparison. It adjusts a candidate lift if an intermediate subdivision disappears or an internal contact collapses, before physical feasibility testing. This helper needs the corresponding study's instrumentation. It does not load the fitted coefficients. In 54 matched readings the rule reduced counts of short contacts followed by space in an inferred part from 160 to 70. It left the phrase rhythm unresolved. No recordings or raw performer data are in this repository.
