# Keyboard catalogue for the shared reader

[Local R167 preview](http://127.0.0.1:64846/labs/continuonet/) · checkpoint `d1a9a0eaa674` · session `497ca4ceeb5e`. The numbered reader is supplied unchanged. The earlier [R165 comparison](http://127.0.0.1:60452/labs/continuonet/) and [R161 comparison](http://127.0.0.1:58825/labs/continuonet/) have the older credit layout and summary-only history. These local builds do not alter the site or the coordinator's listening player.

## Install

Call [portable.install](portable.py) once on the builder's dictionary of path to bytes. It returns the names of the changed resources. Run it after the standard pickup notation, signed continuation transport, style and single-pass finish handling. The two supported shapes are the local dictionary from `dev.serve.snapshot(..., whole=True)` and the site dictionary after the equivalent public adaptations. The site version retains the original settings, Share endpoint and service worker. Only the local harness uses the checkpoint seed and local long links.

~~~python
from dev.practice import portable
changed = portable.install(files, edit, recall=True)
~~~

Use `recall=True` on the reader with the R167 named-attack extension. Omit that keyword for R161 or R165. The historical default supplies summaries alone. Changing the bridge requires building a fresh worker session. The v1 saved-take format is unchanged.

The edit callback is `dev.serve.edit(files, name, before, after)`. If running with `dev` on the import path, use `from practice import portable`. Use the shared reader selected by the builder. No reference to a numbered model is necessary in the adapter. Assemble before final hashing or caching. Recompute the bridge and catalogue hashes and the final session over the completed bytes. Avoid layering the R120 preview on top.

Keep precisely the following **build inputs** under `dev/practice/`. The same list is available as `portable.SOURCES`.

* `portable.py`, `form_patch.py`, `upbeat_bridge.py`, `source_patch.py`
* `form.js`, `form_bridge.py`, `organ_return.py`
* `source.js`, `source.css`, `presets.js`, `pickup_dances.js`, `courante.js`

Ship the assembled **nine site resources** with the ordinary site and the one player archive. These are `index.html`, `script.js`, `presets.js`, `worker.js`, `bridge.py`, `form.js`, `source.js`, `source.css` and `organ_return.py`. The last four are additional public paths. The site offline parts list includes them, in particular the worker-only Python module, which the page cannot see in its resource timing. The local snapshot also updates its existing checkpoint and plain mirrors. Do not ship these local mirrors or use the test runner's loopback worker configuration in the public build.

The patch checks the expected base code and constructs a new delta before installing. It does not change audio, score drawing, the take format or the archive. There is no extra model. [Source notes](SOURCES.md) distinguish historical reductions, supplied site material and new exercises. Retain the printed credits, links and editorial notes. The port excludes all new audio, calibration and training data, trial fits, reference material, recorded user takes and separate practice instruments. The [viol dependency note](portable_viol.md) is for a later review only.

## What is heard

A preset address contains the entire played bass. The 16 binary dances carry AABB and the gavotte rondeau carries ABACA. A hand edit that no longer matches the full written score removes its repeat plan and link. Returning to the exact score recovers both. Each strain receives the last verified hand, the real pulse of a pickup and the history of that named strain. A two-note preview supports the join and stays out of the played notes. The outer whole-score loop remains independent. The scheduled digest covers the joined performance, with separate native MIDI digests for each strain. Organ registration is available only on a verified phrase with a physical lift.

## Evidence

### R167 verification

* [Fresh and saved Chrome playback](../../local/instrument_practice/portable/d1a9a0eaa674/497ca4ceeb5e/forms.json) checked all 17 dances on both keyboards. [Three composed reductions](../../local/instrument_practice/portable/d1a9a0eaa674/497ca4ceeb5e/play.json) also reached the recorded-key calls. The muted browser advanced the lookahead clock after the first live contacts. It used local links and the 5 ms saved-take grid. No external shortening or publication was tested.
* [The two-round audit](../../local/instrument_practice/portable/stream167/) matched split and complete schedules across 68 keyboard, form and seed combinations. All 38,604 contacts yielded byte-identical packed takes. All 412 named returns matched their recorded contacts, 152 after an intervening strain. Each altered digest, wrong focus and incomplete set of named keys was rejected in all 68 cases. Eight automatic seed retries recovered. Two organ labels differed by a microsecond with identical schedules. The largest outer pause was 74 ms.
* The [four catalogue runs](../../local/instrument_practice/portable/d1a9a0eaa674/) cover 39 presets × two keyboards × two seeds. All 156 issued and restored, with 27,846 contacts. Each scheduled digest matched the corresponding R165 result. The R167 player ZIP SHA-256 was `bafd476796cacc2271b9540b4e5d3b2cd185413ad2664d59e2ea288ba94f56d3`.
* [Named returns](../../local/instrument_practice/portable/named/497ca4ceeb5e/named.json) check the actual track 2 attacks of all 68 full form readings against each later packet. The archive covers only the last performance of each label, including a silent strain with no attacks. It uses the verified cut, excludes preview keys, keeps the preceding physical hand intact and binds both records to the continuation digest. The reader validates register agreement with the summary.
* The [matched intervention](../../local/instrument_practice/recall_probe167/README.md) checked 346 harpsichord lookups. In Rondeau at 71107, the second A now sees three A1 attacks where the old reader used four B attacks. Its third A has the shorter A2 performance even while approaching from C. Neither Rondeau performance changed. Removing the named contact lookup changed two of 68 harpsichord returns, both second As in Gaillarde. Sixteen organ returns kept their fundamental notes. Three had a separate registration response. Do not credit seed-driven differences to memory.
* [Menu and credit checks](../../local/instrument_practice/portable/ui/64846-497ca4ceeb5e-1798420770529/report.json) covered all 39 choices at each of 22 widths, all 39 computed accessible descriptions, four edits with undo, Tab order and the folded single-pass ending. The status line prefers the full credit and shortens it only on measured overflow. The complete attribution remains on the Source or Model link. About includes the linked Mutopia edition notices. [Provenance review](portable_credits.md) records remaining uncertainties about editions in the older site. No blanket licence is asserted for the catalogue.

### Earlier comparisons

The [R161 two-round checks](../../local/instrument_practice/portable/stream/) cover 68 independent keyboard/seed/form cases. All 38,603 scheduled contacts were matched, with 2,898 preview contacts excluded. All packed takes were identical across the single and split calls. Eight refused seed attempts recovered under the normal retry allowance. Two organ timing labels differed by 1 µs with unchanged notes and rank flags.

* [Harpsichord 71102](../../local/instrument_practice/portable/b1cf39b7f205/harpsichord-71102.json), [organ 71102](../../local/instrument_practice/portable/b1cf39b7f205/organ-71102.json), [harpsichord 71107](../../local/instrument_practice/portable/b1cf39b7f205/harpsichord-71107.json), [organ 71107](../../local/instrument_practice/portable/b1cf39b7f205/organ-71107.json). All 156 issued. The actual site scheduler and v1 take codec restored all 27,846 contacts on the saved 5 ms grid in Node. The default open grounds use one complete round in this test.
* [Editor and responsive checks](../../local/instrument_practice/portable/ui/58825-b39e76d34d6b-1798419764784/report.json) include 39 choices on each keyboard, 32 Source and seven Model links, representative credit layouts at 17 widths, four edits with undo and a folded finish. The test checks the configured destinations without opening external sites.
* [Local Chrome Play and saved replay](../../local/instrument_practice/portable/b1cf39b7f205/b39e76d34d6b/play.json) cover Rondeau, Courante, Gavotta and the Caccini, Strozzi and Leonarda reductions. Six fresh outputs matched native digests. Each reopened take issued the corresponding recorded-key calls. Chrome was muted. The test advanced the lookahead clock after observing live calls. The external shortener was never called.
* [Matched repeat checks](../../local/instrument_practice/portable/b1cf39b7f205/returns.json) confirm that all 22 unplanned readings use the original bridge byte for byte. Outer joins were accepted and corrupted prior histories rejected for Courante, Gavotta, Menuet and Rondeau. At 71102 suppressing the named memory changed only one of the 34 returned strains, the second A of Gaillarde. A different seed for each strain can itself make successive passes sound different. **Do not credit all variation to recall.**

## Recheck

Use one thread per run. The catalog and repeat harnesses use the shared pinned player and the original sibling checkout. The development checks require `portable_check.mjs` and `reprise_catalog.mjs`. Keep those harnesses outside the assembled site. Browser checks use the loopback snapshot only.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for seed in 71102 71107
do
  .venv/bin/python -IB dev/practice/portable_check.py --round 167 --seed "$seed"
  .venv/bin/python -IB dev/practice/portable_check.py --round 167 --seed "$seed" --instrument organ
done
.venv/bin/python -IB dev/practice/portable_returns.py 167
.venv/bin/python -IB dev/practice/named_returns.py 167 --full
node dev/practice/portable_ui.mjs http://127.0.0.1:64846/labs/continuonet/ 497ca4ceeb5e
node dev/practice/portable_play.mjs http://127.0.0.1:64846/labs/continuonet/ 497ca4ceeb5e
node dev/practice/portable_play.mjs http://127.0.0.1:64846/labs/continuonet/ 497ca4ceeb5e --forms
~~~

For a new build, run `.venv/bin/python -IBu dev/practice/portable_check.py --round 167 --port 0` and use its printed address and session prefix. The scripts recheck the checkpoint identity. Historical receipts retain their own site revision and byte hashes.
