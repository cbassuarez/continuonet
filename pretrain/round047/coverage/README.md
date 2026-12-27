# One short F on the organ

R046 challenge 30, D minor in 6/8, seed 462220. The installed reader reproduced the full historical refusal. Each of three native drafts passed literal figures (54 hits), key and fingering checks. Each failed one explicit member at the 20% sounding-duration threshold.

| Attempt | Contacts | Failure |
|---|---:|---|
| Original | 176 | Slot 20, final F5 in an upper strand over B♭2, 240/1440 ticks |
| Suppress activity at 20 | 170 | Slot 23, F5 over D3, 132/960 ticks |
| Reserve and suppress the three written 763 approaches | 159 | Slot 20 again, 240/1440 ticks |

The third pass has a moving D–C–D inside a sustained B♭ and an upper strand. That last strand reaches the explicitly required fifth late. On one replay before the keyboard checks, advance only that compulsory F5 from tick 27120 to 27072. Keep its release at 27360. The 48-tick change is 39.6156 ms here and gives exactly 288/1440. One tick less would still fail. This is a coverage threshold, with no stylistic inference about optimum placement.

[The free-clock replay](evidence.json) corrected the first draft with exactly the one changed onset among its 176 assignments. Seven later tempo entries changed through feedback. The native solver still had two retained sevenths to repair. Keeping the original clock instead preserved the written joins but changed one left octave onset from 34585 to 34586. The ordinary line did not respond to the separate line33 octave option.

[The additional support control](support.json) used the same original clock and pinned the already requested octave before committing keys, as in the existing repeated-ground solver. The final player passed all three written retained sevenths, all three physical C♯–D motions at original rank and seven ornament bindings. The lower hand, registration, written structure, clock and original assignments before tick 19200 matched. No activity was suppressed. The ordinary planner had to start one chord earlier to repair the second and third holds. Among 168 final assignments, 144 exactly match the rejected draft. The intervention is a single new musical proposal followed by a complete native solve. It cannot preserve every earlier right-hand contact and belongs only on an uncommitted score.

The other three paired readings (28, 29, 31) stayed identical to frozen MIDI, assignments and tempo. This is a diagnostic on one exposed failure. Consider a single retry only for one measured weak pitch with a sole compulsory final strand, no cadential obligation at that slot, and an onset advance of at most 60 ms. Preserve the clock, lower contacts and original directed marks. Verify the new performed ranks and all written joins. A wider trial needs other independent failures and a check on whether the moving line remains clear.

The following runs from the repository root read the original installed R046 player. Each experiment scopes changes to a single process and restores the reader and keybed hooks.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
mkdir -p local/round047/coverage
D=pretrain/round047/coverage
.venv/bin/python -IB "$D/base.py"
.venv/bin/python -IB "$D/probe.py"
.venv/bin/python -IB "$D/support.py"
```
